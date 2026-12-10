"""plugin_decision: out-of-tree GCC plugins (condinc, bform, divctx, invariant-div, p6 unroll hook) and their per-site
decision files. Decision files are canonical TSV, content-hash named, and referenced via placeholders until the composite
resolves the final path (so the compiler id and the flags are deterministic)."""
from __future__ import annotations

import json
import os

from ..cfg import Arch
from ..util import PKG, sha_bytes
from .base import Plan, PlanBackend
from .knobs import KnobTable


def registry(arch: Arch) -> dict:
    raw = json.load(open(PKG / "data" / "plugins.json"))
    paths = dict(arch.get("paths", {}))
    out = {}
    for k, v in raw.items():
        if k.startswith("_"):
            continue
        v = dict(v)
        for pk, pv in paths.items():
            for fld in ("so", "compiler_prefix"):
                if v.get(fld):
                    v[fld] = v[fld].replace("${%s}" % pk, pv)
        out[k] = v
    return out


def decision_text(mapping: dict) -> str:
    return "".join(f"{k}\t{mapping[k]}\n" for k in sorted(mapping))


class PluginDecisionBackend(PlanBackend):
    name = "plugin_decision"

    def validate(self, arch: Arch, assignment: dict) -> list[str]:
        t = KnobTable(arch)
        errs = t.validate(assignment, only_backend=self.name)
        reg = registry(arch)
        for kid, v in assignment.items():
            k = t.by_id.get(kid)
            if not k or k["edit_backend"] != self.name:
                continue
            pl = k["edit_args"].get("plugin")
            if pl not in reg:
                errs.append(f"{kid}: plugin {pl!r} not in registry")
            if k["type"] == "map" and isinstance(v, dict):
                ds = k.get("decision_schema", {})
                for dk, dv in v.items():
                    if not isinstance(dk, str) or not dk or "\t" in dk or "\n" in dk:
                        errs.append(f"{kid}: bad decision key {dk!r}")
                    if "value" in ds and isinstance(ds["value"], list) and dv not in ds["value"]:
                        errs.append(f"{kid}: decision value {dv!r} for {dk} not in {ds['value']}")
                    if "value_range" in ds and not (type(dv) is int and ds["value_range"][0] <= dv <= ds["value_range"][1]):
                        errs.append(f"{kid}: decision {dv!r} for {dk} outside {ds['value_range']}")
        return errs

    def plan(self, arch: Arch, assignment: dict, table: KnobTable) -> Plan:
        p = Plan()
        reg = registry(arch)
        for kid, v in table.changed({k: v for k, v in assignment.items() if table.by_id[k]["edit_backend"] == self.name}).items():
            k = table.by_id[kid]
            pl = reg[k["edit_args"]["plugin"]]
            enabled = bool(v) and v != "off"
            if not enabled:
                continue
            flags = []
            if pl.get("so"):
                flags = [f"-fplugin={pl['so']}"] + [f"-fplugin-arg-{pl['name']}-{a}={b}" for a, b in pl["args"].items()]
            if pl.get("compiler_prefix"):
                p.compiler_prefix = pl["compiler_prefix"]
            if pl.get("tune_override"):
                p.tune_override = pl["tune_override"]
            p.env.update(pl.get("env", {}))
            if k["type"] == "map":
                text = decision_text(v)
                tag = f"@DEC:{kid}@"
                p.decision_files[kid] = text
                dec = pl.get("decision")
                if dec and "arg" in dec:
                    flags.append(f"-fplugin-arg-{pl['name']}-{dec['arg']}={tag}")
                elif dec and "env" in dec:
                    p.env[dec["env"]] = tag
                p.notes.append(f"{kid}: {len(v)} decisions sha256={sha_bytes(text.encode())[:12]}")
            for f in flags:
                if f not in p.flags:
                    p.flags.append(f)
            p.changed[kid] = v
            if k.get("novelty_ref"):
                p.novelty.append({"knob": kid, **k["novelty_ref"]})
            if pl.get("loadable_with_baseline") is False:
                p.notes.append(f"{kid}: plugin does not initialize on the baseline compiler; the options gate will refuse it")
            if pl.get("requires"):
                p.notes.append(f"{kid}: requires {pl['requires']}")
        return p

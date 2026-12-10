"""param_flag: knobs that reach GCC as --param / -f / -m command-line options (no compiler build).
Every knob here has an existing-GCC equivalent by construction (novelty_ref), including Anish's 159 policy presets,
which his GCC 13 build baked into target defaults but GCC 15.1 accepts on the command line."""
from __future__ import annotations

import json

from ..cfg import Arch
from ..util import PKG
from .base import Plan, PlanBackend
from .knobs import KnobTable

_PRESETS = None


def presets() -> dict:
    global _PRESETS
    if _PRESETS is None:
        _PRESETS = json.load(open(PKG / "data" / "policy_presets.json"))
    return _PRESETS


class ParamFlagBackend(PlanBackend):
    name = "param_flag"

    def validate(self, arch: Arch, assignment: dict) -> list[str]:
        t = KnobTable(arch)
        errs = t.validate(assignment, only_backend=self.name)
        stack = {p["name"] for p in arch.gcc["patch_stack"]}
        for kid, v in assignment.items():
            k = t.by_id.get(kid)
            if k and k["edit_backend"] == self.name:
                req = k.get("edit_args", {}).get("requires_patch")
                if req and v != k["default"] and req not in stack:
                    errs.append(f"{kid}: needs patch {req} which is not in this arch's patch stack")
        return errs

    def plan(self, arch: Arch, assignment: dict, table: KnobTable) -> Plan:
        p = Plan()
        d = table.changed({k: v for k, v in assignment.items() if table.by_id[k]["edit_backend"] == self.name})
        for kid, v in d.items():
            k = table.by_id[kid]
            ea = k.get("edit_args", {})
            fl: list[str] = []
            if "table" in ea:                                       # Anish policy preset axes
                tab = presets()
                if ea["axis"] == "growth":
                    fl = list(tab["growth"][v])
                elif ea["axis"] == "pressure":
                    fl = list(tab["pressure"][str(v)])
                elif ea["axis"] == "ira_loop_pressure":
                    fl = list(tab["ira_loop_pressure"]["true" if v else "false"])
            elif "param" in ea:
                if k["type"] == "enum" and v == "unset":
                    continue
                fl = [f"--param={ea['param']}={v}"]
            elif "on" in ea:
                if v:
                    fl = [ea["on"]]
                elif ea.get("off"):
                    fl = [ea["off"]]
                else:
                    raise ValueError(f"{kid}: no off-form for default-True flag")
            elif "flag" in ea:
                if v in (ea.get("unset_value"), "unset"):
                    continue
                fl = [f"{ea['flag']}{v}"]
            for f in fl:
                if f not in p.flags:
                    p.flags.append(f)
            p.changed[kid] = v
            if k.get("novelty_ref"):
                p.novelty.append({"knob": kid, **k["novelty_ref"]})
            if ea.get("requires_patch") and ea["requires_patch"] not in {x["name"] for x in arch.gcc["patch_stack"]}:
                p.patches.append(ea["requires_patch"])
        return p


def conflicts(flags: list[str]) -> list[str]:
    """X and -fno-X (or --param repeated with different values) in one command line: silent last-wins, so refuse."""
    errs = []
    seen = set(flags)
    for f in flags:
        if f.startswith("-f") and not f.startswith("-fno-") and "=" not in f:
            if "-fno-" + f[2:] in seen:
                errs.append(f"conflicting flags {f} and -fno-{f[2:]}")
    params: dict[str, str] = {}
    for f in flags:
        if f.startswith("--param="):
            name, _, val = f[8:].partition("=")
            if name in params and params[name] != val:
                errs.append(f"--param={name} set to {params[name]} and {val}")
            params[name] = val
    return errs

"""CompositeEditBackend: S1 dispatcher. One assignment -> (at most one compiler build) + flags + decision files + gates -> CompilerSpec."""
from __future__ import annotations

import difflib
from pathlib import Path

from .._compat import CompilerSpec
from ..cfg import Arch
from ..util import atomic_write, ensure_dir, sha_bytes, sha_obj
from . import gates
from .base import EditContext, Plan
from .builder import BuildUnavailable, GccBuilder, baseline_identity, compiler_id
from .knobs import KnobTable
from .param_flag import ParamFlagBackend, conflicts
from .plugin_decision import PluginDecisionBackend
from .source import base_sources
from .tu_flags import TuFlagsBackend
from .tune_regex import TuneRegexBackend
from .tune_struct import TuneStructBackend


class EditError(ValueError):
    pass


class PatchHookBackend:
    """patch_stack knobs (Corey's reviewed structural patches): validated here, built only when a builder is attached."""
    name = "patch_stack"

    def validate(self, arch, assignment):
        return KnobTable(arch).validate(assignment, only_backend=self.name)

    def plan(self, arch, assignment, table):
        p = Plan()
        for kid, v in table.changed({k: v for k, v in assignment.items() if table.by_id[k]["edit_backend"] == self.name}).items():
            if v != "none":
                p.patches.append(v)
                p.notes.append(f"{kid}: extra patch {v} requires a full rebuild (params.opt change) and a hash-bound review")
                p.changed[kid] = v
        return p


BACKENDS = [TuneRegexBackend, TuneStructBackend, ParamFlagBackend, PluginDecisionBackend, TuFlagsBackend, PatchHookBackend]


class CompositeEditBackend:
    name = "composite"

    def __init__(self, ctx: EditContext | None = None):
        self.ctx = ctx
        self.backends = [b() for b in BACKENDS]

    # ---- validation ----
    def validate(self, arch: Arch, assignment: dict) -> list[str]:
        errs = KnobTable(arch).validate(assignment)
        by = {b.name: b for b in self.backends}
        t = KnobTable(arch)
        for b in self.backends:
            part = {k: v for k, v in assignment.items() if k in t.by_id and t.by_id[k]["edit_backend"] == b.name}
            if part:
                errs += [e for e in b.validate(arch, part) if e not in errs]
        plan = self._plan(arch, assignment, t) if not errs else None
        if plan:
            errs += conflicts(plan.flags)
        return errs

    def _plan(self, arch, assignment, t) -> Plan:
        plan = Plan()
        for b in self.backends:
            part = {k: v for k, v in assignment.items() if t.by_id[k]["edit_backend"] == b.name}
            if part:
                plan.merge(b.plan(arch, part, t))
        return plan

    # ---- rendering without building (dry-run, S1 explain) ----
    def render(self, arch: Arch, assignment: dict, store: str | Path) -> dict[str, str]:
        t = KnobTable(arch)
        plan = self._plan(arch, assignment, t)
        files = base_sources(arch, store)
        for rel, fn, _tag in plan.transforms:
            files[rel] = fn(files[rel])
        return files

    def diff(self, arch: Arch, assignment: dict, store: str | Path) -> str:
        base = base_sources(arch, store)
        new = self.render(arch, assignment, store)
        return "".join("".join(difflib.unified_diff(base[r].splitlines(1), new[r].splitlines(1), r + ".base", r + ".cand", n=0))
                       for r in new if new[r] != base[r])

    # ---- apply ----
    def apply(self, arch: Arch, assignment: dict) -> CompilerSpec:
        ctx = self.ctx
        if ctx is None:
            raise EditError("EditContext required")
        errs = self.validate(arch, assignment)
        if errs:
            raise EditError("; ".join(errs))
        t = KnobTable(arch)
        plan = self._plan(arch, assignment, t)
        pb = arch.gcc.get("prebuilt", {})
        baseline_prefix = pb.get("baseline_prefix")
        triple = arch.toolchain["triple"]
        store = ensure_dir(ctx.store)
        edited: dict[str, str] = {}
        if plan.transforms or plan.patches:
            base = base_sources(arch, store)
            edited = dict(base)
            for rel, fn, _ in plan.transforms:
                edited[rel] = fn(edited[rel])
            edited = {r: x for r, x in edited.items() if x != base[r]}
            if plan.patches:
                edited["__extra_patches__"] = ",".join(plan.patches)
        cid = compiler_id(arch, edited)
        prefix = None
        if edited:
            if ctx.builder is None:
                raise BuildUnavailable(f"candidate {cid} edits the compiler ({sorted(edited)}) but no builder is attached")
            prefix = str(ctx.builder.build(cid, {r: x for r, x in edited.items() if r != "__extra_patches__"}))
        driver_prefix = prefix or plan.compiler_prefix or baseline_prefix
        # decision files -> content-hashed paths; resolve placeholders
        decfiles = {}
        for kid, text in plan.decision_files.items():
            h = sha_bytes(text.encode())
            path = Path(store) / "decisions" / f"{kid}.{h[:16]}.tsv"
            if not path.exists():
                atomic_write(path, text)
            decfiles[kid] = {"path": str(path), "sha256": h}

        def res(s: str) -> str:
            for kid, d in decfiles.items():
                s = s.replace(f"@DEC:{kid}@", d["path"])
            return s
        flags = [res(f) for f in plan.flags]
        env = {k: res(v) for k, v in plan.env.items()}
        # gates
        base_flags = self._gate_flags(arch, flags, ctx)
        if plan.tune_override:
            base_flags['flags'] = [f'-mtune={plan.tune_override}' if f == f"-mtune={arch.gcc['tune_name']}" else f for f in base_flags['flags']]
            base_flags['tune_override'] = plan.tune_override
        drv = gates.driver(driver_prefix, triple)
        substitute = ctx.allow_substitute or not pb.get("available", False)
        expected = plan.tune_override or arch.gcc["tune_name"]
        for f in flags:
            if f.startswith("-mtune="):
                expected = f.split("=", 1)[1]
        tune = gates.active_tune(drv, base_flags["flags"], expected, allow_substitute=substitute)
        flag_gate = {"flags_accepted": None}
        if ctx.check_flags:
            unverifiable = [f for f in flags if any(k in f for k in ("riscv-saturn", "-fplugin"))] if substitute else []
            ok = [f for f in flags if f not in unverifiable]
            if ok:
                flag_gate = gates.options_accepted(drv, base_flags["flags"] + ok)
            flag_gate["unverified_flags"] = unverifiable
        receipt = {
            "arch": arch.id, "arch_hash": arch.hash, "baseline": baseline_identity(arch), "driver_prefix": driver_prefix,
            "driver": drv, "edited_files": {r: sha_bytes(x.encode()) for r, x in edited.items() if r != "__extra_patches__"},
            "changed_knobs": plan.changed, "flags": flags, "env": env, "decision_files": decfiles, "tu_flags": plan.tu_flags,
            "gate_flags": base_flags, "gate_active_tune": tune, "gate_flags_accepted": flag_gate,
            "novelty_refs": plan.novelty, "notes": plan.notes, "builds_compiler": bool(edited),
            "patch_stack": [(p["name"], p.get("sha256")) for p in arch.gcc["patch_stack"]],
            "label_note": "per-TU flags are a non-compliant research estimate" if plan.tu_flags else "",
        }
        if tune["substitute"] or base_flags.get("substitute"):
            receipt["substitute_compiler"] = True
        return CompilerSpec(compiler_id=cid, prefix=prefix, extra_flags=tuple(flags),
                            tune_name_verified=tune["tune_name_verified"], receipt=receipt)

    def _gate_flags(self, arch, extra, ctx) -> dict:
        """Flags used for the gates: arch ISA + base flags (+ extra). If the arch tune is unknown to the available driver and a
        substitute is declared, the stock control tune stands in (recorded)."""
        pb = arch.gcc.get("prebuilt", {})
        triple = arch.toolchain["triple"]
        drv = gates.driver(pb.get("baseline_prefix"), triple)
        flags = [f"-march={arch.isa['march']}", f"-mabi={arch.isa['mabi']}"] + list(arch.isa["base_flags"])
        rec = {"flags": flags, "substitute": False}
        tune = arch.gcc["tune_name"]
        substitute = ctx.allow_substitute or not pb.get("available", False)
        if substitute and not gates.tune_known(drv, tune):
            alt = arch.gcc.get("stock_control_tune", "rocket")
            flags = [f"-mtune={alt}" if f == f"-mtune={tune}" else f for f in flags]
            rec = {"flags": flags, "substitute": True, "requested_tune": tune, "used_tune": alt}
        rec["flags"] = rec["flags"] + [f for f in extra if f.startswith("-m") or f.startswith("-O")]
        return rec

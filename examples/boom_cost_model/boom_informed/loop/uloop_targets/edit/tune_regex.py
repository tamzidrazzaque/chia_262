"""tune_regex: edit the arch tune table (riscv_tune_param initializer) by comment-anchored text replacement.
GCC 15.1 path = our renderer (tune_text). Legacy GCC 13.2 path = adapter over Anish's chia.chipyard.cost_model.build_compiler."""
from __future__ import annotations

import sys

from ..cfg import Arch
from .base import Plan, PlanBackend
from .knobs import KnobTable
from .tune_text import set_fields


def _kind(k: dict) -> str:
    if k.get("shape") == "pair":
        return "pair"
    return "bool" if k["type"] == "bool" else "int"


class TuneRegexBackend(PlanBackend):
    name = "tune_regex"

    def plan(self, arch: Arch, assignment: dict, table: KnobTable) -> Plan:
        p = Plan()
        by_table: dict[str, dict] = {}
        changed = table.changed({k: v for k, v in assignment.items() if table.by_id[k]["edit_backend"] == self.name})
        for kid, val in changed.items():
            k = table.by_id[kid]
            ea = k.get("edit_args", {})
            if "move_profile" in ea:
                p.changed[kid] = val
                p.notes.append(f"{kid}: legacy move profile is applied by anish_legacy_build (GCC 13), not rendered here")
                continue
            by_table.setdefault(ea["table"], {})[ea["field"]] = (val, _kind(k))
            p.changed[kid] = val
            if k.get("novelty_ref"):
                p.novelty.append({"knob": kid, **k["novelty_ref"]})
        rel = arch.gcc["tune_table"]["file"]
        for tbl, edits in by_table.items():
            p.transforms.append((rel, (lambda text, tbl=tbl, edits=edits: set_fields(text, tbl, edits)), f"tune_regex:{tbl}"))
        return p


def anish_legacy_build(arch: Arch, assignment: dict, *, chia_root: str, work_root: str, jobs: int = 2):
    """GCC 13.2 legacy arch: delegate to chia.chipyard.cost_model.build_compiler (unchanged Anish code).
    Needs a prepared root (source/, source.json, configured build/). Not executed by this package's tests (stub only)."""
    if chia_root not in sys.path:
        sys.path.insert(0, chia_root)
    from chia.chipyard import cost_model  # type: ignore
    t = KnobTable(arch)
    full = {**t.defaults(), **assignment}
    costs = {f: full[f] for f in cost_model.BASE_COSTS}
    sched = {"issue_rate": full["issue_rate"]}
    move = {f[len("move_"):]: full[f] for f in full if f.startswith("move_")} or None
    pol = {"pressure_algorithm": full.get("pressure_algorithm", 0), "ira_loop_pressure": full.get("ira_loop_pressure", False),
           "growth_budget": full.get("growth_budget", "default")}
    return cost_model.build_compiler(work_root, arch.gcc["prebuilt"].get("baseline_prefix", ""), costs, jobs=jobs,
                                     scheduling=sched, tuning="boom", move_profile=move, policy=pol)

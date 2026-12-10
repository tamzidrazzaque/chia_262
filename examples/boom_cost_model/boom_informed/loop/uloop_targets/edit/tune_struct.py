"""tune_struct: Corey's Saturn vector cost tables (28 integer fields in 4 initializers) via his own
vector_cost_model._replace_block (wrapped, not forked). Edits the SHARED tables (rvv_vls/vla, regmove, generic_vector_cost):
other tunes that point at generic_vector_cost change too (Corey recorded the same caveat), so the isolated tune must be active."""
from __future__ import annotations

from ..cfg import Arch
from .base import Plan, PlanBackend
from .knobs import KnobTable
from . import refs

_BLOCKS = {
    "common_vls": ("static const common_vector_cost rvv_vls_vector_cost", "COMMON_COMMENTS"),
    "common_vla": ("static const scalable_vector_cost rvv_vla_vector_cost", "COMMON_COMMENTS"),
    "regmove": ("static const regmove_vector_cost rvv_regmove_vector_cost", "REGMOVE_COMMENTS"),
    "cpu": ("static const struct cpu_vector_cost generic_vector_cost", "CPU_COMMENTS"),
}


class TuneStructBackend(PlanBackend):
    name = "tune_struct"

    def plan(self, arch: Arch, assignment: dict, table: KnobTable) -> Plan:
        p = Plan()
        changed = table.changed({k: v for k, v in assignment.items() if table.by_id[k]["edit_backend"] == self.name})
        if not changed:
            return p
        vcm = refs.corey_vector_cost_model()
        changes = {table.by_id[k]["edit_args"]["field"]: v for k, v in changed.items()}
        vcm.validate_changes(changes)                       # Corey's own bound check (1..64 ints)
        values = {**vcm.BASE_COSTS, **changes}
        rel = arch.gcc["tune_table"]["file"]

        def transform(text: str) -> str:
            for blk, (decl, cname) in _BLOCKS.items():
                comments = getattr(vcm, cname)
                text = vcm._replace_block(text, decl, comments, values)
            return text
        p.transforms.append((rel, transform, "tune_struct:vector_costs"))
        p.changed.update(changed)
        p.notes.append("shared vector tables edited (generic_vector_cost also feeds sifive-p400/p600, generic-ooo, ascalon)")
        for kid in changed:
            if table.by_id[kid].get("novelty_ref"):
                p.novelty.append({"knob": kid, **table.by_id[kid]["novelty_ref"]})
        return p

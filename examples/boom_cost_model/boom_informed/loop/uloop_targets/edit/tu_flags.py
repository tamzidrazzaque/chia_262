"""tu_flags: per-translation-unit flag overrides (SPEC per-object flags). Always marked non-compliant research estimate."""
from __future__ import annotations

import re

from ..cfg import Arch
from .base import Plan, PlanBackend
from .knobs import KnobTable

_OK = re.compile(r"^-[A-Za-z0-9][A-Za-z0-9_=+,.:/-]*$")


class TuFlagsBackend(PlanBackend):
    name = "tu_flags"

    def validate(self, arch: Arch, assignment: dict) -> list[str]:
        errs = KnobTable(arch).validate(assignment, only_backend=self.name)
        for kid, v in assignment.items():
            if KnobTable(arch).by_id.get(kid, {}).get("edit_backend") == self.name and isinstance(v, dict):
                for tu, fl in v.items():
                    if not isinstance(fl, list) or any((not isinstance(f, str)) or not _OK.match(f) for f in fl):
                        errs.append(f"{kid}[{tu}]: flags must be a list of plain -option strings")
        return errs

    def plan(self, arch: Arch, assignment: dict, table: KnobTable) -> Plan:
        p = Plan()
        for kid, v in table.changed({k: v for k, v in assignment.items() if table.by_id[k]["edit_backend"] == self.name}).items():
            p.tu_flags.update({tu: list(fl) for tu, fl in v.items()})
            p.changed[kid] = v
            p.notes.append("per-TU flags: non-compliant research estimate (not SPEC base-rule compliant)")
        return p

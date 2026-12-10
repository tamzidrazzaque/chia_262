"""Knob table helpers shared by the edit backends: defaults, per-value validation, constraints."""
from __future__ import annotations

import re
from typing import Any

from ..cfg import Arch


class KnobError(ValueError):
    pass


class KnobTable:
    def __init__(self, arch: Arch):
        self.arch = arch
        self.by_id = {k["id"]: k for k in arch.knobs_list}

    def defaults(self) -> dict[str, Any]:
        return {i: k["default"] for i, k in self.by_id.items()}

    def group(self, backend: str) -> list[dict]:
        return [k for k in self.by_id.values() if k["edit_backend"] == backend]

    def validate_value(self, k: dict, v: Any) -> list[str]:
        e = []
        if k.get("enabled") is False:
            return [f"{k['id']}: knob disabled in this arch"]
        t = k["type"]
        if t == "int":
            vals = v if k.get("shape") == "pair" else [v]
            if k.get("shape") == "pair" and (not isinstance(v, (list, tuple)) or len(v) != 2):
                return [f"{k['id']}: needs a pair [a, b]"]
            lo, hi = k["range"]
            for x in vals:
                if type(x) is not int or not lo <= x <= hi:
                    e.append(f"{k['id']}: {x!r} not an int in [{lo}, {hi}]")
        elif t == "bool":
            if type(v) is not bool:
                e.append(f"{k['id']}: must be bool")
        elif t == "enum":
            if not any(type(v) is type(c) and v == c for c in k["choices"]):
                e.append(f"{k['id']}: {v!r} not in choices")
        elif t == "float":
            lo, hi = k.get("range", (float("-inf"), float("inf")))
            if not isinstance(v, (int, float)) or not lo <= v <= hi:
                e.append(f"{k['id']}: bad float {v!r}")
        elif t == "map":
            if not isinstance(v, dict):
                e.append(f"{k['id']}: must be a mapping")
        return e

    def validate(self, assignment: dict[str, Any], only_backend: str | None = None) -> list[str]:
        errs: list[str] = []
        for kid, v in assignment.items():
            k = self.by_id.get(kid)
            if k is None:
                errs.append(f"unknown knob {kid!r}")
                continue
            if only_backend and k["edit_backend"] != only_backend:
                continue
            errs += self.validate_value(k, v)
        errs += self.check_constraints({**self.defaults(), **assignment})
        return errs

    def check_constraints(self, full: dict[str, Any]) -> list[str]:
        errs = []
        for c in self.arch.knobs.get("constraints", ()):
            m = re.fullmatch(r"(\w+)\.(single|double)\s*>=\s*(\w+)\.(single|double)", c)
            if m and m[1] in full and m[3] in full:
                a = full[m[1]][0 if m[2] == "single" else 1]
                b = full[m[3]][0 if m[4] == "single" else 1]
                if a < b:
                    errs.append(f"constraint violated: {c}")
                continue
            m = re.fullmatch(r"(\w+)\s*>=\s*(\w+)", c)
            if m and m[1] in full and m[2] in full:
                a, b = full[m[1]], full[m[2]]
                a = a[0] if isinstance(a, (list, tuple)) else a
                b = b[0] if isinstance(b, (list, tuple)) else b
                if a < b:
                    errs.append(f"constraint violated: {c}")
                continue
            m = re.fullmatch(r"(\w+)\s*<=\s*(\w+)\s*\+\s*(\d+)", c)
            if m and m[1] in full and m[2] in full and full[m[1]] > full[m[2]] + int(m[3]):
                errs.append(f"constraint violated: {c}")
        return errs

    def changed(self, assignment: dict[str, Any]) -> dict[str, Any]:
        d = self.defaults()
        return {k: v for k, v in assignment.items() if k in d and v != d[k]}

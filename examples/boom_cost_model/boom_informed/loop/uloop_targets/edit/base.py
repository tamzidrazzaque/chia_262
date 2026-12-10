"""Plan = what one backend wants changed. The composite merges plans and builds at most ONE compiler per candidate."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from ..cfg import Arch
from ..util import sha_obj
from .knobs import KnobTable


@dataclass
class Plan:
    transforms: list[tuple[str, Callable[[str], str], str]] = field(default_factory=list)  # (rel file, text->text, tag)
    flags: list[str] = field(default_factory=list)
    env: dict[str, str] = field(default_factory=dict)
    decision_files: dict[str, str] = field(default_factory=dict)          # name -> canonical content (hash-addressed on write)
    tu_flags: dict[str, list[str]] = field(default_factory=dict)
    patches: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    novelty: list[dict] = field(default_factory=list)                     # novelty_ref records for S10
    changed: dict = field(default_factory=dict)
    compiler_prefix: str | None = None
    tune_override: str | None = None

    def merge(self, o: "Plan") -> "Plan":
        self.transforms += o.transforms
        self.flags += [f for f in o.flags if f not in self.flags]
        self.env.update(o.env)
        self.decision_files.update(o.decision_files)
        self.tu_flags.update(o.tu_flags)
        self.patches += o.patches
        self.notes += o.notes
        self.novelty += o.novelty
        self.changed.update(o.changed)
        if o.tune_override:
            self.tune_override = o.tune_override
        if o.compiler_prefix:
            if self.compiler_prefix and self.compiler_prefix != o.compiler_prefix:
                raise ValueError('two plugins need different compilers: ' + self.compiler_prefix + ' vs ' + o.compiler_prefix)
            self.compiler_prefix = o.compiler_prefix
        self.env.update(o.env)
        return self


class PlanBackend:
    """EditBackend implemented through plans; apply() is delegated to the composite restricted to this backend."""
    name = "base"

    def __init__(self, ctx: "EditContext | None" = None):
        self.ctx = ctx

    def plan(self, arch: Arch, assignment: dict, table: KnobTable) -> Plan:  # pragma: no cover
        raise NotImplementedError

    def validate(self, arch: Arch, assignment: dict) -> list[str]:
        t = KnobTable(arch)
        errs = t.validate(assignment, only_backend=self.name)
        return errs

    def apply(self, arch: Arch, assignment: dict):
        from .composite import CompositeEditBackend
        sub = {k: v for k, v in assignment.items() if KnobTable(arch).by_id[k]["edit_backend"] == self.name}
        return CompositeEditBackend(self.ctx).apply(arch, sub)


@dataclass
class EditContext:
    """Where things live for a run. store: immutable prefixes, decision files; builder: GccBuilder or None (flag-only/dry)."""
    store: Path
    builder: object | None = None
    allow_substitute: bool = False        # Saturn dry-run: stock driver stands in for the unbuilt patched compiler
    languages: tuple[str, ...] = ("c",)
    check_flags: bool = True

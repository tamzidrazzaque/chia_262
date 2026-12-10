"""Fake target plugins (offline, no toolchain): fake base preparer, edit backends, builder, validator, analyzer.
Together with evaluators/fake.py this is the target used by the CORE tests."""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

from .. import registry
from ..config import thaw
from ..interfaces import BinaryArtifact, CompilerSpec
from ..provenance.hashing import sha_bytes, sha_obj


class FakeBase:
    name = "fake"

    def prepare(self, arch, run_dir):
        spec = CompilerSpec("stock-fake", None, (), arch.gcc.get("tune_name", ""), {"fake": True})
        return {"gcc_id": "fakegcc-" + arch.id, "stock": spec.to_json(), "gate": "fake"}


class FakeFlagsEdit:
    """No-build backend (flags only): each knob becomes -D<id>=<value>."""
    name = "fake_flags"

    def validate(self, arch, assignment):
        return []

    def apply(self, arch, assignment):
        flags = tuple(f"-D{k}={json.dumps(thaw(v))}" for k, v in sorted(assignment.items()))
        return CompilerSpec(sha_obj({"f": flags})[:16], None, flags, arch.gcc.get("tune_name", ""), {"backend": self.name})


class FakeTuneEdit:
    """Pretends to rebuild the compiler (prefix != None); counts builds so tests can check the shared cache."""
    name = "fake_tune"
    builds = 0

    def validate(self, arch, assignment):
        return []

    def apply(self, arch, assignment):
        FakeTuneEdit.builds += 1
        cid = sha_obj({"t": thaw(assignment)})[:16]
        return CompilerSpec(cid, f"/fake/prefix/{cid}", (), arch.gcc.get("tune_name", ""), {"backend": self.name})


class FakeBuilder:
    name = "fake"
    supports_layout_seed = True

    def build(self, arch, bench, spec, layout_seed, out_dir):
        fails = any(f == "-Dbad_flag=true" for f in spec.extra_flags)
        doc = {"bench": bench, "compiler_id": spec.compiler_id, "flags": list(spec.extra_flags), "seed": layout_seed,
               "prefix": spec.prefix, "bad": fails}
        p = Path(out_dir) / f"{bench}.s{layout_seed}.bin"
        p.write_bytes(json.dumps(doc, sort_keys=True).encode())
        return BinaryArtifact(str(p), sha_bytes(p.read_bytes()), bench, spec.compiler_id, tuple(spec.extra_flags), layout_seed)


class FakeValidator:
    name = "fake"

    def validate(self, arch, binary, oracle):
        doc = json.loads(Path(binary.path).read_text())
        return {"ok": not doc["bad"], "label": "qemu-functional", "checks": {"fake_oracle": not doc["bad"]}}


class FakeAnalyzer:
    name = "fake"

    def analyze(self, arch, bench, binary, control, results):
        b = json.loads(Path(binary.path).read_text())
        return {"features": {"generated_instructions": f"fake binary with {len(b['flags'])} flags"}, "label": "static-asm"}


def register():
    registry.BASE_PREPARERS.register("fake", FakeBase)
    registry.EDIT_BACKENDS.register("fake_flags", FakeFlagsEdit)
    registry.EDIT_BACKENDS.register("fake_tune", FakeTuneEdit)
    registry.BUILDERS.register("fake", FakeBuilder)
    registry.VALIDATORS.register("fake", FakeValidator)
    registry.ANALYZERS.register("fake", FakeAnalyzer)

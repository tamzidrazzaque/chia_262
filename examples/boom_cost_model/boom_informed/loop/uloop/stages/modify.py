"""S1 apply_candidate [riscv_build]: dispatch knob edits to EditBackends; compose to one CompilerSpec; gates."""
from __future__ import annotations

from collections import defaultdict

from .. import registry
from ..chia_compat import ChiaFunction
from ..config import thaw
from ..gates import check_compiler_spec
from ..interfaces import CompilerSpec
from ..provenance.hashing import sha_obj
from .common import STOCK_ID, env, load_proposal


def partition_by_backend(arch, assignment: dict) -> dict[str, dict]:
    ids = arch.knobs.by_id()
    out: dict[str, dict] = defaultdict(dict)
    for k, v in assignment.items():
        out[ids[k].edit_backend][k] = v
    return dict(out)


def compose(specs: list[CompilerSpec], base: CompilerSpec) -> CompilerSpec:
    """Merge per-backend specs: at most one may own a prefix (compiler build); flags concatenate in backend order."""
    prefixed = [s for s in specs if s.prefix is not None]
    if len({s.prefix for s in prefixed}) > 1:
        raise ValueError("two edit backends each produced a compiler prefix; compose them in one backend (patch_stack)")
    flags: list[str] = []
    for s in specs:
        for f in s.extra_flags:
            if f not in flags:
                flags.append(f)
    top = prefixed[0] if prefixed else base
    cid = sha_obj({"parts": [s.compiler_id for s in specs], "base": base.compiler_id, "flags": flags})[:16] if len(specs) > 1 else \
        (specs[0].compiler_id if specs else base.compiler_id)
    return CompilerSpec(compiler_id=cid, prefix=top.prefix, extra_flags=tuple(flags),
                        tune_name_verified=top.tune_name_verified,
                        receipt={"parts": [s.receipt for s in specs], "composed": len(specs) > 1})


@ChiaFunction(resources={"riscv_build": 1}, max_retries=0)
def apply_candidate(run_dir: str, arch_path: str, cand_id: str) -> dict:
    e = env(run_dir, arch_path)
    if cand_id == STOCK_ID:
        return e.store.get(f"cands/{STOCK_ID}/compiler.json")
    rel = f"cands/{cand_id}/compiler.json"
    if e.store.exists(rel):
        return e.store.get(rel)
    prop = load_proposal(e, cand_id)
    assignment = prop["knob_assignment"]
    errs = e.arch.knobs.validate_assignment(assignment, prop.get("mode"))
    if errs:
        raise ValueError(f"{cand_id}: invalid assignment: {errs}")
    base = CompilerSpec.from_json(e.store.get(f"cands/{STOCK_ID}/compiler.json"))
    whole = e.arch.plugins.get("edit")           # one backend that owns the WHOLE assignment (e.g. targets' composite: one compiler per candidate)
    parts = {whole: assignment} if whole else partition_by_backend(e.arch, assignment)
    specs = []
    for name in sorted(parts):
        be = registry.EDIT_BACKENDS.create(name)
        be_errs = be.validate(e.arch, parts[name])
        if be_errs:
            raise ValueError(f"{cand_id}: backend {name}: {be_errs}")
        key = "compilers/" + sha_obj({"b": name, "a": parts[name], "arch": e.arch.hash})[:20] + ".json"
        with e.shared.lock(f"locks/{key.split('/')[-1]}.lock", block=True):   # one build per distinct vector, even across benchmarks
            if e.shared.exists(key):      # shared build cache: identical tune vectors share one compiler across benchmarks
                spec = CompilerSpec.from_json(e.shared.get(key))
            else:
                spec = be.apply(e.arch, thaw(parts[name]))
                e.shared.put(key, spec.to_json())
        specs.append(spec)
    spec = compose(specs, base) if specs else base
    check_compiler_spec(e.arch, spec)
    e.store.put(rel, spec.to_json())
    return spec.to_json()

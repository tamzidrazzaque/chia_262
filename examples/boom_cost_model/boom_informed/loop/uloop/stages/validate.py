"""S3 validate_functional: Validator plugin (QEMU compare, forbidden insns, ELF attrs); label qemu-functional."""
from __future__ import annotations

from .. import registry
from ..chia_compat import ChiaFunction
from ..interfaces import BinaryArtifact
from .common import bin_rel, env


@ChiaFunction(resources={"riscv_build": 1}, max_retries=0)
def validate_functional(run_dir: str, arch_path: str, cand_id: str, bench: str, layout_seed: int = 0) -> dict:
    e = env(run_dir, arch_path)
    rel = f"cands/{cand_id}/validation.{bench}.s{layout_seed}.json"
    if e.store.exists(rel):
        return e.store.get(rel)
    b = BinaryArtifact.from_json(e.store.get(bin_rel(cand_id, bench, layout_seed)))
    if b.dedup_of:      # identical binary already validated; inherit
        prior = e.store.get(f"cands/{b.dedup_of}/validation.{bench}.s{b.meta.get('seed_of_dedup', layout_seed)}.json", None) \
            or e.store.get(f"cands/{b.dedup_of}/validation.{bench}.s0.json", None)
        if prior is not None:
            out = dict(prior, inherited_from=b.dedup_of)
            e.store.put(rel, out)
            return out
    name = e.arch.plugins.get("validator")
    if not name:
        raise ValueError("arch.plugins.validator not set")
    oracle = dict((e.arch.benchmarks.get("per_bench_contract") or {}).get(bench, {}) or {})
    res = dict(registry.VALIDATORS.create(name).validate(e.arch, b, oracle))
    if "ok" not in res:
        raise ValueError("Validator must return {'ok': bool, ...}")
    res.setdefault("label", "qemu-functional")
    res["binary_sha256"] = b.sha256
    e.store.put(rel, res)
    return res

"""S2 build_binary [riscv_build]: Builder plugin; dedup by sha256; prediction MUST predate the build."""
from __future__ import annotations

import os
import time

from .. import registry
from ..chia_compat import ChiaFunction
from ..interfaces import BinaryArtifact
from ..provenance.store import PreregistrationError
from .common import STOCK_ID, bin_rel, disk_guard, env, load_compiler


@ChiaFunction(resources={"riscv_build": 1}, max_retries=0)
def build_binary(run_dir: str, arch_path: str, cand_id: str, bench: str, layout_seed: int = 0) -> dict:
    e = env(run_dir, arch_path)
    rel = bin_rel(cand_id, bench, layout_seed)
    if e.store.exists(rel):
        return e.store.get(rel)
    disk_guard(e.arch)
    t0 = time.time()
    if cand_id != STOCK_ID:
        e.store.require_prediction_before(cand_id, t0)          # pre-registration gate (hard fail)
    spec = load_compiler(e, cand_id)
    name = e.arch.plugins.get("builder")
    if not name:
        raise ValueError("arch.plugins.builder not set")
    out_dir = str(e.store.path(f"cands/{cand_id}/bin"))
    os.makedirs(out_dir, exist_ok=True)
    b: BinaryArtifact = registry.BUILDERS.create(name).build(e.arch, bench, spec, layout_seed, out_dir)
    # dedup: identical sha256 (identical code AND layout) means identical measurement; reuse prior result
    idx = f"bin_index/{b.bench}.{b.sha256}.json"
    first = e.shared.get(idx, None)
    dedup_of = None
    if first is not None and first["cand_id"] != cand_id:
        dedup_of = first["cand_id"]
    elif first is None:
        e.shared.put(idx, {"cand_id": cand_id, "seed": layout_seed, "path": b.path})
    built_at = time.time()
    meta = dict(b.meta)
    meta["cand_id"] = cand_id
    b = BinaryArtifact(b.path, b.sha256, b.bench, b.compiler_id or spec.compiler_id, tuple(b.flags), layout_seed,
                       b.decision_files, dedup_of, built_at, meta)
    fb = f"cands/{cand_id}/first_build.json"
    if not e.store.exists(fb):
        e.store.put(fb, {"built_at": built_at})
    e.store.put(rel, b.to_json())
    return b.to_json()

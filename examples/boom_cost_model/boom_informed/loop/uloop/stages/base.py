"""S0 prepare_base [riscv_build]: build or reuse pristine+patched compiler for the arch (via a BasePreparer plugin)."""
from __future__ import annotations

import time

from .. import registry
from ..chia_compat import ChiaFunction
from ..interfaces import CompilerSpec
from ..provenance.hashing import sha_obj
from .common import STOCK_ID, env


@ChiaFunction(resources={"riscv_build": 1}, max_retries=0)
def prepare_base(run_dir: str, arch_path: str) -> dict:
    e = env(run_dir, arch_path)
    if e.store.exists("base.json"):
        return e.store.get("base.json")
    name = e.arch.plugins.get("base", "null")
    prep = registry.BASE_PREPARERS.create(name)
    rec = dict(prep.prepare(e.arch, run_dir))
    for k in ("gcc_id", "stock"):
        if k not in rec:
            raise ValueError(f"BasePreparer {name} receipt lacks {k!r}")
    spec = CompilerSpec.from_json(rec["stock"])
    want = e.arch.gcc.get("tune_name", "")
    if want and spec.tune_name_verified != want and not rec.get("allow_untuned_stock"):
        # the stock control may legitimately run a different tune than the candidate arch (e.g. rocket vs megaboom);
        # preparers must then say so explicitly with allow_untuned_stock=True and record why.
        raise ValueError(f"stock compiler active tune {spec.tune_name_verified!r} != arch tune {want!r}")
    rec["arch_hash"] = e.arch.hash
    rec["prepared_at"] = time.time()
    rec["base_sha256"] = sha_obj({k: v for k, v in rec.items() if k != "prepared_at"})
    e.store.put("base.json", rec)
    e.store.put(f"cands/{STOCK_ID}/compiler.json", spec.to_json())
    return rec

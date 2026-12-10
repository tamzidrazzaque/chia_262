"""Executor: run a stage locally (direct call) or as a CHIA step on Ray (`stage.chia_remote(..., _chia_tag=...)`).
`_chia_tag = <run_id>/<cand_id>/<stage>` lets chia cache/bypass YAML replay or stub any stage."""
from __future__ import annotations

import concurrent.futures as cf
from typing import Any, Callable

from .chia_compat import HAVE_CHIA, chia_get


class LocalExecutor:
    """Direct call. Used by unit tests and by `--local` runs (still the same stage functions)."""
    kind = "local"

    def __init__(self, workers: int = 4):
        self._pool = cf.ThreadPoolExecutor(max_workers=workers)

    def call(self, stage: Callable, *args, tag: str = "", resources: dict | None = None, **kw) -> Any:
        return stage(*args, **kw)

    def submit(self, stage: Callable, *args, tag: str = "", resources: dict | None = None, **kw) -> cf.Future:
        return self._pool.submit(stage, *args, **kw)

    def shutdown(self):
        self._pool.shutdown(wait=True)


class ChiaExecutor:
    """Dispatch every stage through CHIA (Ray resource labels come from each @ChiaFunction decorator)."""
    kind = "chia"

    def __init__(self, workers: int = 4):
        if not HAVE_CHIA:
            raise RuntimeError("chia/ray not importable; use LocalExecutor")
        self._pool = cf.ThreadPoolExecutor(max_workers=workers)

    def call(self, stage: Callable, *args, tag: str = "", resources: dict | None = None, **kw) -> Any:
        h = stage.options(resources=resources) if resources else stage
        ref = h.chia_remote(*args, _chia_tag=tag, **kw)
        return chia_get(ref)

    def submit(self, stage: Callable, *args, tag: str = "", resources: dict | None = None, **kw) -> cf.Future:
        return self._pool.submit(self.call, stage, *args, tag=tag, resources=resources, **kw)

    def shutdown(self):
        self._pool.shutdown(wait=True)


def make_executor(kind: str = "auto", workers: int = 4):
    if kind == "local":
        return LocalExecutor(workers)
    if kind in ("chia", "auto"):
        if HAVE_CHIA:
            try:
                import ray
                if ray.is_initialized():
                    return ChiaExecutor(workers)
            except Exception:
                pass
        if kind == "chia":
            raise RuntimeError("chia executor requested but ray is not initialised (init_local_ray())")
    return LocalExecutor(workers)

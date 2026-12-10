"""CHIA binding. Stages are real @ChiaFunction steps when `chia` (+ray) is importable; otherwise a minimal
local shim with the same surface (callable, .chia_remote, .options) keeps unit tests runnable on a bare
python. The shim is test-only: production runs use CHIA (Ray) so resource labels/caching/bypass apply."""
from __future__ import annotations

import concurrent.futures as cf
import os
from typing import Any, Callable

try:  # pragma: no cover - environment dependent
    from chia.base.ChiaFunction import ChiaFunction, get as chia_get   # type: ignore
    import ray                                                          # type: ignore
    HAVE_CHIA = True
except Exception:                                                       # noqa: BLE001
    HAVE_CHIA = False
    ray = None  # type: ignore
    _POOL = cf.ThreadPoolExecutor(max_workers=8)

    class _Ref:
        def __init__(self, fut): self.fut = fut

    def chia_get(ref):                                                  # type: ignore
        if isinstance(ref, (list, tuple)):
            return [chia_get(r) for r in ref]
        return ref.fut.result()

    class ChiaFunction:                                                 # type: ignore
        def __init__(self, **kw): self.options = kw

        def __call__(self, f: Callable):
            def wrapper(*a, **k):
                k.pop("_chia_tag", None)
                return f(*a, **k)
            wrapper._chia_original = f
            wrapper._chia_options = self.options

            def chia_remote(*a, **k):
                k.pop("_chia_tag", None)
                return _Ref(_POOL.submit(f, *a, **k))
            wrapper.chia_remote = chia_remote
            wrapper.chia_remote_blocking = lambda *a, **k: f(*a, **{x: y for x, y in k.items() if x != "_chia_tag"})
            wrapper.__name__ = f.__name__
            wrapper.__wrapped__ = f
            return wrapper


LOCAL_RESOURCES = {"riscv_build": 4, "llm_cpu": 2, "firemarshal": 2, "cpu": 8}


def init_local_ray(num_cpus: int = 8, resources: dict | None = None, **kw) -> bool:
    """Start a local Ray (single host) advertising the logical resource labels the stages request.
    Returns False when ray/chia are unavailable (callers then use LocalExecutor)."""
    if not HAVE_CHIA:
        return False
    if ray.is_initialized():
        return True
    res = dict(LOCAL_RESOURCES)
    res.update(resources or {})
    bind = os.environ.get("CHIA_LOOPBACK_BIND_IP")
    extra = {"_node_ip_address": bind} if bind else {}
    import sys
    # workers must import uloop (+ chia, + target plugins) exactly like the driver: ship the driver's sys.path
    env_vars = {"PYTHONPATH": os.pathsep.join(p for p in sys.path if p and os.path.isdir(p)), "PYTHONDONTWRITEBYTECODE": "1"}
    ray.init(num_cpus=num_cpus, resources=res, include_dashboard=False, logging_level="ERROR",
             ignore_reinit_error=True, runtime_env={"env_vars": env_vars}, **extra, **kw)
    return True

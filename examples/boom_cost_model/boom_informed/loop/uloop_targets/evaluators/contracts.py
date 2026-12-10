"""Per-benchmark run contracts. SPEC contracts are PRIVATE files (path + sha pinned in the arch); kernels are inline."""
from __future__ import annotations

from pathlib import Path

import yaml

from ..util import PKG, sha_file


def load_contract(arch, bench: str) -> dict:
    """argv (list), stdin (path|None), rundir (path|None), env (dict), timeout. Kernel benches come from arch.benchmarks.kernels."""
    kernels = arch.benchmarks.get("kernels") or {}
    if bench in kernels:
        k = kernels[bench]
        return {"kind": "kernel", "src": str(PKG / k["src"]), "argv": [], "stdin": None, "rundir": None, "env": {}, "timeout": 120,
                "expect_stdout_sha256": k.get("expect_stdout_sha256", "auto")}
    path = arch.benchmarks.get("per_bench_contract")
    if not path or not Path(path).is_file():
        raise FileNotFoundError(f"no run contract for {bench}: {path} (private SPEC contract file must exist)")
    d = yaml.safe_load(open(path))
    if bench not in d:
        raise KeyError(f"{bench} not in {path}")
    c = dict(d[bench])
    c.setdefault("kind", "spec")
    c["contract_file_sha256"] = sha_file(path)
    return c

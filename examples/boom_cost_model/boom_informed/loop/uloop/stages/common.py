"""Shared stage plumbing. Stages receive only JSON-able arguments (run_dir, arch snapshot path, ids) and
rebuild their environment on the worker, so they run identically locally and on any Ray node."""
from __future__ import annotations

import os
import shutil
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .. import registry
from ..config import ArchConfig, arch_from_snapshot
from ..interfaces import BinaryArtifact, CompilerSpec
from ..provenance.store import RunStore

STOCK_ID = "stock"


class DiskLow(RuntimeError):
    pass


@dataclass
class Env:
    arch: ArchConfig
    store: RunStore
    shared: RunStore
    run_dir: str
    arch_path: str


def env(run_dir: str, arch_path: str) -> Env:
    registry.load_builtin()
    arch = arch_from_snapshot(arch_path)
    registry.load_plugins(arch.plugins.get("modules", ()))
    store = RunStore(run_dir)
    shared = RunStore(Path(run_dir).parent / "shared")
    return Env(arch, store, shared, run_dir, arch_path)


def disk_guard(arch: ArchConfig, path: str | None = None, need_gb: float = 0.0) -> float:
    d = arch.budgets.get("disk") or {}
    stop = float(d.get("stop_free_gb", 40))
    p = path or d.get("path") or "/scratch"
    p = p if os.path.exists(p) else "/"
    free = shutil.disk_usage(p).free / 2**30
    if free - need_gb < stop:
        raise DiskLow(f"free {free:.1f} GB on {p} < stop_free_gb {stop} (+{need_gb} needed): refusing new work")
    return free


def dir_size_gb(path: str) -> float:
    tot = 0
    for r, _, fs in os.walk(path):
        for f in fs:
            try:
                tot += os.lstat(os.path.join(r, f)).st_size
            except OSError:
                pass
    return tot / 2**30


def footprint_guard(arch: ArchConfig, run_root: str) -> float:
    cap = float((arch.budgets.get("disk") or {}).get("footprint_gb", 12))
    sz = dir_size_gb(run_root)
    if sz > cap:
        raise DiskLow(f"run footprint {sz:.1f} GB exceeds footprint_gb {cap}")
    return sz


def load_proposal(e: Env, cand_id: str) -> dict:
    if cand_id == STOCK_ID:
        return {"cand_id": STOCK_ID, "knob_assignment": {}, "source_id": "control", "conventional": True}
    return e.store.get(f"cands/{cand_id}/proposal.json")


def load_compiler(e: Env, cand_id: str) -> CompilerSpec:
    return CompilerSpec.from_json(e.store.get(f"cands/{cand_id}/compiler.json"))


def bin_rel(cand_id: str, bench: str, seed: int) -> str:
    return f"cands/{cand_id}/binary.{bench}.s{seed}.json"


def load_binary(e: Env, cand_id: str, bench: str, seed: int = 0) -> BinaryArtifact:
    return BinaryArtifact.from_json(e.store.get(bin_rel(cand_id, bench, seed)))


def tune_flags(arch: ArchConfig) -> list[str]:
    return list(arch.isa.get("base_flags", []))


def final_rel(bench: str, step: str, cid: str) -> str:
    return f"final/{bench}/{step}.{cid}.json"

"""Content-addressed compiler prefixes from edited sources.

A candidate = {arch gcc identity, patch-stack hashes, per-file edited source hashes}. Prefixes are immutable and live under
<store>/<compiler_id>/{bin,frontends}. A prefix contains only the language frontends the caller needs (cc1 / cc1plus / f951 are
~500 MB each), wrapped exactly like p5-packaging build_megaboom.sh around the stock driver (-B <prefix>/frontends/).

The real build runs in a PRIVATE configured work tree (never in the read-only p5 tree: its Makefiles embed the original srcdir).
`runner` is injectable so tests and dry runs never execute make."""
from __future__ import annotations

import fcntl
import json
import os
import shutil
import stat
import time
from pathlib import Path
from typing import Callable

from ..util import atomic_json, disk_guard, ensure_dir, free_gb, run, sha_bytes, sha_file, sha_obj

LANG_FRONTENDS = {"c": "cc1", "c++": "cc1plus", "fortran": "f951"}
COMMON = ("collect2", "lto-wrapper", "xgcc")


class BuildUnavailable(RuntimeError):
    pass


def baseline_identity(arch) -> dict:
    g = arch.gcc
    return {"revision": g["revision"], "tune": g["tune_name"],
            "patches": [(p["name"], p.get("sha256", "")) for p in g["patch_stack"]]}


def compiler_id(arch, edited_files: dict[str, str]) -> str:
    """sha256-prefix over (gcc identity, patch stack, sha of every edited source file)."""
    return sha_obj({"base": baseline_identity(arch),
                    "edited": {k: sha_bytes(v.encode()) for k, v in sorted(edited_files.items())}}, 16)


def write_wrappers(prefix: Path, arch, frontends_dir: Path) -> None:
    bin_dir = ensure_dir(prefix / "bin")
    drv_dir = arch.toolchain["bin_dir"]
    triple = arch.toolchain["triple"]
    for lang in ("gcc", "g++", "gfortran"):
        p = bin_dir / f"{triple}-{lang}"
        p.write_text(f'#!/bin/sh\nexec {drv_dir}/{triple}-{lang} -B{frontends_dir}/ "$@"\n')
        p.chmod(p.stat().st_mode | stat.S_IXUSR)


class GccBuilder:
    """Incremental builder over a private work tree.

    work_tree layout:  <root>/src (GCC source, patched, writable copy)   <root>/build (configured out-of-tree build)
    prepare_work_tree() is NOT executed implicitly: it needs ~1.2 GB + a 47-80 min first build and is a deliberate S0 step."""

    def __init__(self, arch, store: str | Path, work_root: str | Path | None = None, *, jobs: int = 2,
                 runner: Callable = run, languages=("c",), stop_free_gb: float = 40.0, nice: int = 15):
        self.arch, self.store, self.jobs, self.runner = arch, ensure_dir(store), jobs, runner
        self.work_root = Path(work_root) if work_root else None
        self.languages, self.stop_free_gb, self.nice = tuple(languages), stop_free_gb, nice

    # ---- prefix layout ----
    def prefix_for(self, cid: str) -> Path:
        return self.store / cid

    def have(self, cid: str) -> bool:
        p = self.prefix_for(cid)
        return (p / "COMPLETE.json").exists()

    # ---- build ----
    def build(self, cid: str, edited: dict[str, str]) -> Path:
        """Return the immutable prefix for compiler id `cid`, building it if absent. edited: rel path -> full text."""
        pre = self.prefix_for(cid)
        if self.have(cid):
            return pre
        pb = self.arch.gcc.get("prebuilt", {})
        if not pb.get("available") or not self.work_root:
            raise BuildUnavailable(f"{self.arch.id}: no buildable tree configured (prebuilt.available={pb.get('available')}, work_root={self.work_root})")
        disk_guard(self.work_root, self.stop_free_gb)
        src, bld = self.work_root / "src", self.work_root / "build"
        if not (bld / "Makefile").exists():
            raise BuildUnavailable(f"work tree not prepared: {bld}/Makefile missing (run prepare_work_tree first)")
        ensure_dir(self.work_root)
        lock = open(self.work_root / "build.lock", "w")
        fcntl.flock(lock, fcntl.LOCK_EX)           # shared incremental tree: serialize (Anish convention)
        try:
            if self.have(cid):
                return pre
            for rel, text in edited.items():
                (src / rel).write_text(text)
            t0 = time.time()
            cp = self.runner(["make", f"-j{self.jobs}", "all-gcc"], cwd=bld, nice=self.nice, timeout=None)
            if cp.returncode != 0:
                raise RuntimeError("make all-gcc failed:\n" + (cp.stderr or "")[-2000:])
            tmp = ensure_dir(self.store / f".tmp-{cid}-{os.getpid()}")
            fe = ensure_dir(tmp / "frontends")
            need = [LANG_FRONTENDS[l] for l in self.languages] + list(COMMON)
            shas = {}
            for n in need:
                shutil.copy2(bld / "gcc" / n, fe / n)
                shas[n] = sha_file(fe / n)
            final_fe = pre / "frontends"
            write_wrappers(tmp, self.arch, final_fe)
            atomic_json(tmp / "COMPLETE.json", {"compiler_id": cid, "frontend_sha256": shas, "build_seconds": round(time.time() - t0),
                                                "edited_sha256": {k: sha_bytes(v.encode()) for k, v in edited.items()},
                                                "languages": list(self.languages), "jobs": self.jobs})
            if pre.exists():
                shutil.rmtree(pre)
            os.rename(tmp, pre)
            return pre
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)
            lock.close()

    def prepare_work_tree(self, *, dry: bool = True) -> dict:
        """Describe (dry=True) or perform the first-time work-tree preparation: copy source (1.2 GB), configure out-of-tree, full build.
        Returns the plan; the full build is launched by the caller as a detached job (see README in log.md)."""
        pb = self.arch.gcc["prebuilt"]
        plan = {"copy_src": f"cp -a {pb['source']} {self.work_root}/src", "configure_script": pb.get("build_script"),
                "est_disk_gb": 6.0, "est_minutes_first_build": 80, "free_gb": round(free_gb(), 1)}
        if not dry:
            raise NotImplementedError("launch via tools/build_work_tree.sh (detached)")
        return plan

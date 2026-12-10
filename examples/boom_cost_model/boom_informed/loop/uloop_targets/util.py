"""Small shared helpers: canonical JSON, hashing, atomic writes, subprocess with nice, disk guard."""
from __future__ import annotations
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Sequence

PKG = Path(__file__).resolve().parent


def canon(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=_default)


def _default(o):
    if isinstance(o, (set, frozenset, tuple)):
        return sorted(o) if isinstance(o, (set, frozenset)) else list(o)
    if isinstance(o, Path):
        return str(o)
    raise TypeError(f"not canonicalizable: {type(o)}")


def sha_obj(obj: Any, n: int = 64) -> str:
    return hashlib.sha256(canon(obj).encode()).hexdigest()[:n]


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def atomic_write(path: str | Path, data: str | bytes, mode: int = 0o600) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(p.parent), prefix=".tmp.")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data if isinstance(data, bytes) else data.encode())
        os.chmod(tmp, mode)
        os.replace(tmp, p)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def atomic_json(path: str | Path, obj: Any) -> None:
    atomic_write(path, json.dumps(obj, indent=1, sort_keys=True, default=_default) + "\n")


def free_gb(path: str | Path = "/scratch") -> float:
    st = os.statvfs(path)
    return st.f_bavail * st.f_frsize / 2**30


class DiskGuardError(RuntimeError):
    pass


def disk_guard(path: str | Path = "/scratch", stop_free_gb: float = 40.0) -> float:
    """Refuse new heavy work when free space drops under the stop threshold (task rule: 40 GB)."""
    f = free_gb(path)
    if f < stop_free_gb:
        raise DiskGuardError(f"only {f:.1f} GB free on {path} (< {stop_free_gb})")
    return f


def run(cmd: Sequence[str], *, cwd=None, env=None, timeout: float | None = 600, nice: int | None = None,
        input: str | None = None, check: bool = False) -> subprocess.CompletedProcess:
    cmd = [str(c) for c in cmd]
    if nice is not None:
        cmd = ["nice", "-n", str(nice)] + cmd
    cp = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout, input=input)
    if check and cp.returncode != 0:
        raise RuntimeError(f"command failed rc={cp.returncode}: {' '.join(cmd)}\n{cp.stderr[-2000:]}")
    return cp


def ensure_dir(p: str | Path, mode: int = 0o700) -> Path:
    p = Path(p)
    p.mkdir(parents=True, exist_ok=True, mode=mode)
    return p


def copy_tree_hardlink(src: str | Path, dst: str | Path) -> None:
    shutil.copytree(src, dst, copy_function=os.link)

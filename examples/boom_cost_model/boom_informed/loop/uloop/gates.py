"""Core gates that any edit backend/BasePreparer can call (targets may add their own in edit/gates.py)."""
from __future__ import annotations

import re
import subprocess


class GateError(RuntimeError):
    pass


def active_tune(driver: str, flags: list[str], expected: str, timeout: int = 60) -> str:
    """Corey's trap: prove the -mtune that is ACTIVE for these flags equals the arch's tune_name.
    Uses `gcc -Q --help=target`, whose output prints the effective -mtune=."""
    p = subprocess.run([driver, *flags, "-Q", "--help=target"], capture_output=True, text=True, timeout=timeout)
    if p.returncode != 0:
        raise GateError(f"{driver} -Q --help=target failed: {p.stderr[:200]}")
    m = re.search(r"^\s*-mtune=\S*\s+(\S+)\s*$", p.stdout, re.M)
    if not m:
        raise GateError("no -mtune= line in -Q --help=target output")
    got = m.group(1)
    if expected and got != expected:
        raise GateError(f"active -mtune is {got!r}, arch expects {expected!r}")
    return got


def check_compiler_spec(arch, spec) -> None:
    """Generic post-apply gate: tune verified, id present."""
    want = arch.gcc.get("tune_name", "")
    if want and spec.tune_name_verified != want:
        raise GateError(f"compiler {spec.compiler_id[:10]} tune_name_verified={spec.tune_name_verified!r} != {want!r}")
    if not spec.compiler_id:
        raise GateError("empty compiler_id")

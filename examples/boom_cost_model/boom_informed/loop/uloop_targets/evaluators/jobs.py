"""Detached job entry points (python -m uloop_targets.evaluators.jobs qemu SPEC.json): result.json is written atomically so
a killed controller can resume by polling. Contains no SPEC material."""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from ..util import atomic_json


def qemu_run(spec: dict) -> dict:
    """Run one binary under QEMU user with the rvckpt plugin (exact instruction count) and hash stdout."""
    out = tempfile.mkdtemp(prefix="icount-", dir=spec.get("scratch"))
    cmd = [spec["qemu"], "-plugin", f"{spec['plugin']},out={out},interval=0"]
    if spec.get("cpu"):
        cmd += ["-cpu", spec["cpu"]]
    cmd += list(spec.get("extra", [])) + [spec["binary"]] + list(spec.get("argv", []))
    stdin = open(spec["stdin"], "rb") if spec.get("stdin") else subprocess.DEVNULL
    t0 = time.time()
    try:
        cp = subprocess.run(["nice", "-n", "15"] + cmd, stdin=stdin, capture_output=True, timeout=spec.get("timeout", 600),
                            cwd=spec.get("rundir"), env={**os.environ, **spec.get("env", {})})
        rc, so, se = cp.returncode, cp.stdout, cp.stderr
    except subprocess.TimeoutExpired:
        rc, so, se = -9, b"", b"timeout"
    sys_txt = Path(out, "syscalls.txt")
    ic = None
    if sys_txt.exists():
        m = re.search(r"# exit icount=(\d+)", sys_txt.read_text())
        ic = int(m.group(1)) if m else None
    for f in Path(out).glob("*"):
        f.unlink()
    os.rmdir(out)
    return {"rc": rc, "icount": ic, "stdout_sha256": hashlib.sha256(so).hexdigest(), "stdout_len": len(so),
            "stderr_tail": se[-300:].decode(errors="replace"), "seconds": round(time.time() - t0, 3)}


def main(argv):
    kind, spec_path = argv[1], argv[2]
    spec = json.load(open(spec_path))
    res_path = Path(spec["result"])
    try:
        if kind == "qemu":
            res = {"ok": True, "runs": {name: qemu_run({**spec, "binary": b}) for name, b in spec["binaries"].items()}}
        else:
            res = {"ok": False, "error": f"unknown job kind {kind}"}
    except Exception as e:  # noqa
        res = {"ok": False, "error": f"{type(e).__name__}: {e}"}
    atomic_json(res_path, res)


if __name__ == "__main__":
    main(sys.argv)

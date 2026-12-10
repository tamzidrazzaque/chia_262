#!/usr/bin/env python3
"""qval.py LABEL BENCH : QEMU-user validation of one binary on the TRAIN input, before it may be staged.
Runs exactly the guest run script (run_LABEL.sh lines, same commands/redirects) in a scratch copy of the
p7stock train run dir, each command under qemu-user with OMP_NUM_THREADS=1, then SPEC's compare.cmd (specdiff).
For p7stock it also counts dynamic instructions (QEMU 9.2 + bpstat plugin, inline) [qemu-icount] to size runs.
Writes state/val/LABEL/BENCH.json {status PASS|FAIL, sha256 of every exe, compare lines, wall s, icount}.
Idempotent: skips if a result exists for the same sha256s. Contains no SPEC material."""
import os, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p7lib import *

QPLUG = "/scratch/trazzaque/SLICE/boom-research/p3-anish-ablation/qemu-build"
label, bench = sys.argv[1], sys.argv[2]
out = f"{P}/state/val/{label}/{bench}.json"
try:
    exes = label_exes(label, bench)
except (FileNotFoundError, ValueError) as e:
    save_json(out, {"status": "NOEXE", "error": str(e), "t": time.strftime("%F %T")})
    print("NOEXE", label, bench, e); sys.exit(2)
shas = {n: s for n, (p, s) in exes.items()}
old = load_json(out, {})
if old.get("sha256") == shas and old.get("status") in ("PASS", "FAIL"):
    print("cached", old["status"], label, bench); sys.exit(0)
icount = label == BASE
tmp, w = fresh_workdir(bench)
try:
    for n, (p, s) in exes.items():
        shutil.copy2(p, os.path.join(w, n))
    t0 = time.time(); rcs = []; ins = 0
    for i, c in enumerate(guest_commands(bench, label)):
        q = f"{QPLUG}/qemu-riscv64 -plugin {QPLUG}/libbpstat.so,outfile={tmp}/bp{i},mode=inline" if icount else QEMU
        r = subprocess.run(["bash", "-c", f"cd {w} && ulimit -s 8192 && exec timeout 36000 {q} {c}"],
                           env={"HOME": os.environ.get("HOME", "/tmp"), "PATH": "/usr/bin:/bin", "OMP_NUM_THREADS": "1"})
        rcs.append(r.returncode)
        if icount and os.path.exists(f"{tmp}/bp{i}"):
            for l in open(f"{tmp}/bp{i}"):
                if l.startswith("I "):
                    ins += int(l.split()[1])
    wall = time.time() - t0
    ok, lines = compare(w)
    ok &= all(rc == 0 for rc in rcs)
    res = {"status": "PASS" if ok else "FAIL", "sha256": shas, "rcs": rcs, "compare": lines,
           "wall_s": round(wall, 1), "t": time.strftime("%F %T"), "ncmd": len(rcs)}
    if icount:
        res["icount"] = ins
    save_json(out, res)
    print(res["status"], label, bench, f"wall={wall:.0f}s", f"icount={ins}" if icount else "")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

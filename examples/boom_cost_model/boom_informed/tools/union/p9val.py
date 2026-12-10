#!/usr/bin/env python3
"""p9val.py LABEL BENCH [--icount]: QEMU-user validation of private/exe/LABEL/BENCH on the TRAIN input (SPEC compare/specdiff on the exact
guest commands of the p7stock train run dir, read-only), optional exact dynamic instruction count (QEMU 9.2 + bpstat inline) [qemu-icount].
Writes state/val/LABEL/BENCH.json {status, sha256, icount, compare...}. Contains no SPEC material."""
import os, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p9lib import *
QPLUG = "/scratch/trazzaque/SLICE/boom-research/p3-anish-ablation/qemu-build"
label, bench = sys.argv[1], sys.argv[2]
want_ic = "--icount" in sys.argv
out = f"{P}/state/val/{label}/{bench}.json"
exes = label_exes(label, bench)
shas = {n: s for n, (p, s) in exes.items()}
old = load_json(out, {})
if old.get("sha256") == shas and old.get("status") in ("PASS", "FAIL") and (old.get("icount") or not want_ic):
    print("cached", old["status"], label, bench, old.get("icount")); sys.exit(0)
tmp, w = fresh_workdir(bench)
try:
    for n, (p, s) in exes.items():
        shutil.copy2(p, os.path.join(w, n))
    t0 = time.time(); rcs = []; ins = 0
    for i, c in enumerate(guest_commands(bench, label)):
        q = f"{QPLUG}/qemu-riscv64 -plugin {QPLUG}/libbpstat.so,outfile={tmp}/bp{i},mode=inline" if want_ic else QEMU
        r = subprocess.run(["bash", "-c", f"cd {w} && ulimit -s 8192 && exec timeout 36000 {q} {c}"],
                           env={"HOME": os.environ.get("HOME", "/tmp"), "PATH": "/usr/bin:/bin", "OMP_NUM_THREADS": "1"})
        rcs.append(r.returncode)
        if want_ic and os.path.exists(f"{tmp}/bp{i}"):
            for l in open(f"{tmp}/bp{i}"):
                if l.startswith("I "):
                    ins += int(l.split()[1])
    wall = time.time() - t0
    ok, lines = compare(w)
    ok &= all(rc == 0 for rc in rcs)
    res = {"status": "PASS" if ok else "FAIL", "sha256": shas, "rcs": rcs, "compare": lines, "wall_s": round(wall, 1),
           "t": time.strftime("%F %T"), "ncmd": len(rcs)}
    if want_ic: res["icount"] = ins
    save_json(out, res)
    print(res["status"], label, bench, f"wall={wall:.0f}s", f"icount={ins}" if want_ic else "")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

#!/usr/bin/env python3
"""negtest.py BOOT JOB : negative control of the host-side SPEC verification. Re-runs the compare of a collected job
(a) unchanged (must PASS), (b) with one byte of the largest output file flipped (must FAIL), (c) with that output
emptied (must FAIL). Prints the three verdicts. Touches only a scratch copy. Contains no SPEC material."""
import os, shutil, sys, tarfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p7lib import *
boot, job = sys.argv[1:3]
b = load_json(f"{P}/state/boots/{boot}.json")
j = [x for x in b["jobs"] if x["job"] == job][0]
jd = f"{P}/private/results/{boot}/p7out/{job}"
for mode in ("unchanged", "flip1byte", "empty"):
    tmp, w = fresh_workdir(j["bench"])
    try:
        with tarfile.open(f"{jd}/outputs.tar") as t:
            names = [m.name for m in t.getmembers() if m.isfile()]
            t.extractall(w)
        # corrupt a file the compare actually reads: an output named in compare.cmd (the arg before the redirect)
        import re
        cmpd = open(os.path.join(w, "compare.cmd")).read()
        cand = [n for n in names if re.search(r"(^|\s|/)" + re.escape(n) + r"(\s|$)", cmpd) and os.path.getsize(os.path.join(w, n)) > 0]
        big = max(cand, key=lambda n: os.path.getsize(os.path.join(w, n)))
        p = os.path.join(w, big)
        if mode == "flip1byte":
            d = bytearray(open(p, "rb").read()); i = len(d) // 2
            d[i] = ord("7") if d[i] != ord("7") else ord("3"); open(p, "wb").write(d)
        elif mode == "empty":
            open(p, "wb").close()
        ok, lines = compare(w)
        print(f"{mode:10s} {'PASS' if ok else 'FAIL'} ({big})")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

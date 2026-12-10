#!/usr/bin/env python3
"""req_pseudo.py REQFILE LABEL... : for each requested label (format with "binaries": {bench: {exe, sha256, helpers}}),
build pseudo run dirs via pseudo_rundir.sh and check helper sha256 against the p4stock helpers. Prints one line per exe."""
import json, subprocess, sys, hashlib
P = "/scratch/trazzaque/SLICE/boom-research/p4-fpga-spec"
req = {r["label"]: r for r in json.load(open(sys.argv[1]))}
for lab in sys.argv[2:]:
    r = req[lab]
    bins = r.get("binaries") or {r["benchmarks"][0]: {"exe": r["binary"], "sha256": r["sha256"]}}
    for bench, b in bins.items():
        for hp, hs in (b.get("helpers") or {}).items():
            got = hashlib.sha256(open(hp, "rb").read()).hexdigest()
            assert got == hs, (lab, hp, got, hs)
            print(f"{lab} helper {hp.rsplit('/',1)[1]} sha256 OK")
        subprocess.run([f"{P}/code/pseudo_rundir.sh", lab, bench, b["exe"], b["sha256"]], check=True)

#!/usr/bin/env python3
"""mkp7drop.py : write the wave-2 'exes' config for p7-sweep/configs/incoming (final-evaluation config U2, single-main-exe benchmarks only; x264 has 2 main exes -> lane request only)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p9lib import P, INT, load_json
bins = {}
for b in INT:
    if b == "525.x264_r": continue
    v = load_json(f"{P}/state/val/p9U2/{b}.json", {})
    if v.get("status") != "PASS": continue
    n, s = list(v["sha256"].items())[0]
    bins[b] = {"exe": f"{P}/private/exe/p9U2/{b}/{n}", "sha256": s}
c = {"label": "p9U2", "tier": 1.5, "order": 1, "desc": "p9-union U2 = F**ru + TU-gated lop0/condinc + C3 placement (TEST profile) (mcf: -flto); QEMU train PASS in p9-union/state/val; predictions in p9-union/log.md", "measure": list(bins), "source": {"kind": "exes", "binaries": bins}}
json.dump(c, open(sys.argv[1], "w"), indent=1); print(len(bins), "benchmarks ->", sys.argv[1])

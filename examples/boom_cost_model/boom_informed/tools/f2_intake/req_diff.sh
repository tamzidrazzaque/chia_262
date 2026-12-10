#!/bin/bash
# req_diff.sh : re-normalize all p5/p6/p8/p9 request files and print entries whose (label,sha) differ from state/norm.json
P=/scratch/trazzaque/SLICE/boom-research
python3 $P/p4-fpga-spec/code/req_norm.py $(ls $P/p8-generalization/fpga_requests.json $P/p8-bench/*/fpga_requests.json $P/p9-*/fpga_requests.json 2>/dev/null) > $P/p4-fpga-spec/state/norm_new.json
python3 - <<'P'
import json
P="/scratch/trazzaque/SLICE/boom-research/p4-fpga-spec/state/"
a={e["label"]:e for e in json.load(open(P+"norm.json"))}; b={e["label"]:e for e in json.load(open(P+"norm_new.json"))}
for l,e in b.items():
    if l not in a: print("NEW    ",e["prio"],e["size"],l,e["sha"][:8],"SHA_OK" if e["sha_ok"] else "SHA_BAD")
    elif a[l]["sha"]!=e["sha"] or a[l]["prio"]!=e["prio"]: print("CHANGED",l,a[l]["sha"][:8],"->",e["sha"][:8],"prio",a[l]["prio"],"->",e["prio"])
for l in a:
    if l not in b: print("GONE   ",l)
P

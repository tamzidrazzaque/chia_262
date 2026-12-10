#!/usr/bin/env python3
"""range_census.py SITES_TSV : does the compile-time ranger range of the operands bound the divider latency?
For runtime-divisor sites: k_max = msb(max|a|) - msb(min|d|) (min|d| >= 1). Reports, weighted by executed model
cycles, the share of sites whose ranges (i) bound k_max <= 8 (hardware divide <= 15-17 cycles: fast regime proven),
(ii) prove a < d, (iii) bound nothing useful."""
import csv, sys, collections, re
def rng(s):
    m = re.match(r"\[(-?\d+),(-?\d+)\]", s or "")
    return (int(m[1]), int(m[2])) if m else None
def msb(x): return max(0, int(x).bit_length() - 1)
t = collections.defaultdict(collections.Counter)
for x in csv.DictReader(open(sys.argv[1]), delimiter="\t"):
    if x["kind"].endswith("c"): continue
    p, lat = x["prog"], int(x["lat_sum"])
    t[p]["all"] += lat
    ra, rd = rng(x["range_a"]), rng(x["range_d"])
    if ra and rd:
        amax = max(abs(ra[0]), abs(ra[1])); dmin = 0 if rd[0] <= 0 <= rd[1] else min(abs(rd[0]), abs(rd[1]))
        if dmin >= 1:
            if amax < dmin: t[p]["proven_a<d"] += lat
            elif msb(amax) - msb(dmin) <= 8: t[p]["kmax<=8"] += lat
            else: t[p]["bounded_k>8"] += lat
            continue
    t[p]["d_range_has_0_or_unknown" if ra else "a_unknown"] += lat
for p, c in sorted(t.items()):
    print(p, c["all"], {k: round(v / c["all"], 4) for k, v in c.items() if k != "all"})

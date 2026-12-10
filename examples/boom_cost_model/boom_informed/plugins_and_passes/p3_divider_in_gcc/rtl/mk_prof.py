#!/usr/bin/env python3
"""mk_prof.py DETAIL_JSON SPECS_FILE CENSUS_FILE PFX > prof : boom_divfast profile for mirror kernels, carrying each
kernel's measured SPEC site statistics (n, q0, lat_q0, lat) so the plugin's gate decides as it would at the site."""
import json, sys
det = json.load(open(sys.argv[1]))
specs = open(sys.argv[2]).read().split()
pfx = sys.argv[4]
m = {}
for sp in specs:
    name, rest = sp.split("=", 1)
    if rest.rsplit(":", 1)[-1] in ("ind", "chain"):
        rest = rest.rsplit(":", 1)[0]
    m[pfx + name] = det[rest]
for line in open(sys.argv[3]):
    p = line.rstrip("\n").split("\t")
    if len(p) < 2 or p[0] != "boom_divfast":
        continue
    fn = p[1].split("|")[1]
    if fn in m:
        d = m[fn]
        print(f"{p[1]}\t{d['n']}\t{d['q0']}\t{d['lat_q0']}\t{d['lat']}")

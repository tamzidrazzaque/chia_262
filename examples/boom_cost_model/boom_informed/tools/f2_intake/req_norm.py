#!/usr/bin/env python3
"""req_norm.py REQFILE... : normalize the different fpga_requests.json schemas into one table.
Emits JSON list of {req, label, variant, prio, size, bench, exe, sha, helpers, val, sha_ok}. Handles
'binaries' as dict keyed by bench (single exe) or by variant name (multi-exe request, label = req-label__variant),
'binaries' given as a JSON string, and bare binary/sha256."""
import json, sys, hashlib, os
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()
out = []
for rf in sys.argv[1:]:
    for r in json.load(open(rf)):
        bins = r.get("binaries")
        if isinstance(bins, str): bins = json.loads(bins)
        bench0 = r["benchmarks"][0]
        ents = []
        if bins is None and "exes" in r:
            for en, x in r["exes"].items():
                ents.append((r["label"], None, bench0, x["path"], x["sha256"], {}, r.get("validation", "")))
        elif bins is None:
            ents.append((r["label"], None, bench0, r["binary"], r["sha256"], {}, r.get("validated", "")))
        else:
            for k, b in bins.items():
                multi = k not in r["benchmarks"] or len(bins) > 1
                lab = r["label"] + ("__" + k if multi else "")
                val = b.get("validated") or json.dumps({x: b[x] for x in b if "valid" in x})
                ents.append((lab, k if multi else None, k if k in r["benchmarks"] else bench0, b["exe"], b["sha256"], b.get("helpers") or {}, val))
        for lab, var, bench, exe, s, hp, val in ents:
            ok = os.path.exists(exe) and sha(exe) == s
            hok = all(os.path.exists(p) and sha(p) == hs for p, hs in hp.items())
            out.append(dict(req=rf, label=lab, variant=var, prio=r.get("priority"), size=r.get("size"), bench=bench,
                            exe=exe, sha=s, helpers=hp, val=val, sha_ok=ok, helpers_ok=hok))
json.dump(out, sys.stdout, indent=1)

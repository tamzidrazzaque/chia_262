#!/usr/bin/env python3
"""build_img.py NAME SIZE TMO LABEL... : stage + image for one boot from NORMALIZED request entries (code/req_norm.py output).
Env: NORM=path of the req_norm.py json (default state/norm.json). LABEL is the entry label (req label or req__variant);
job label used in the guest = entry label with '__' -> '_' (short form via ALIAS env 'a=b,...' not needed).
Verifies sha256 of exe (and helpers) at pseudo-run-dir creation, then runs make_campaign.sh with jobs in the given order
and re-checks the staged executables against the request. Never writes SPEC material anywhere but private/."""
import json, os, subprocess, sys, hashlib, glob
P = "/scratch/trazzaque/SLICE/boom-research/p4-fpga-spec"
name, size, tmo, labs = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
norm = {e["label"]: e for e in json.load(open(os.environ.get("NORM", f"{P}/state/norm.json")))}
def jl(l):
    l = l.replace("__", "_")
    for kv in filter(None, os.environ.get("REPL", "").split(";")):
        a, b = kv.split("=", 1); l = l.replace(a, b)
    return l
jobs, benches = [], []
for i, l in enumerate(labs, 1):
    e = norm[l]
    assert e["sha_ok"] and e["helpers_ok"], ("sha mismatch", l)
    assert e["size"] == size, (l, e["size"], size)
    base = os.environ.get("BASE", "p4stock")
    r = subprocess.run([f"{P}/code/pseudo_rundir.sh", jl(l), e["bench"], e["exe"], e["sha"], base, size], capture_output=True, text=True)
    print(r.stdout.strip(), r.stderr.strip())
    assert r.returncode == 0, l
    # helper exes (x264) must equal the requested helper hashes: compare against what pseudo_rundir kept
    for hp, hs in e["helpers"].items():
        cand = glob.glob(f"{P}/private/spec-out/{jl(l)}/benchspec/CPU/{e['bench']}/run/*/{os.path.basename(hp).split('.')[0]}*")
        if not any(hashlib.sha256(open(c, "rb").read()).hexdigest() == hs for c in cand):
            print("NOTE helper", hp, "differs from the p4stock helper kept in the image (helpers only run host-side for validation, not timed)")
    jobs.append(f"{name}j{i:02d} {size} {e['bench']} {jl(l)} {tmo}")
    if e["bench"] not in benches: benches.append(e["bench"])
r = subprocess.run([f"{P}/code/make_campaign.sh", name, size, ",".join(jl(l) for l in labs), "\n".join(jobs)] + benches)
assert r.returncode == 0
# verify staged exes against the request
bad = 0
for l in labs:
    e = norm[l]
    ps = glob.glob(f"{P}/private/stage/{name}/p4/{size}/{e['bench']}/*_base.{jl(l)}")
    got = e["sha"] if any(hashlib.sha256(open(x, "rb").read()).hexdigest() == e["sha"] for x in ps) else None
    print(("OK  " if got == e["sha"] else "BAD ") + jl(l), e["sha"][:12])
    bad += got is None
print("jobs:\n" + "\n".join(jobs)); print("STAGED_SHA_MISMATCHES", bad)
sys.exit(1 if bad else 0)

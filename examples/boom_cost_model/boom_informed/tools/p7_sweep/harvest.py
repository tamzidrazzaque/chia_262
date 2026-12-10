#!/usr/bin/env python3
"""harvest.py LABEL : copy every built exe of private/spec-out/LABEL to private/exe/LABEL/BENCH/ and write
private/exe/LABEL/BENCH/SHA256 (sha256 of each exe). Idempotent (re-copies only when the sha256 changed).
For labels other than p7stock/p7F (whose objects are needed for seeded relinks), the build dirs are deleted
afterwards to keep the /scratch footprint small. Contains no SPEC material."""
import glob, hashlib, os, shutil, sys
P = "/scratch/trazzaque/SLICE/boom-research/p7-sweep"
L = sys.argv[1]
KEEP_BUILD = {"p7stock", "p7F"}

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

n = 0
for ed in sorted(glob.glob(f"{P}/private/spec-out/{L}/benchspec/CPU/*/exe")):
    bench = ed.split("/")[-2]
    exes = sorted(e for e in glob.glob(f"{ed}/*_base.{L}") if os.path.isfile(e))
    if not exes:
        continue
    dst = f"{P}/private/exe/{L}/{bench}"
    os.makedirs(dst, exist_ok=True)
    lines = []
    for e in exes:
        s = sha(e)
        d = os.path.join(dst, os.path.basename(e))
        if not (os.path.exists(d) and sha(d) == s):
            shutil.copy2(e, d + ".tmp"); os.replace(d + ".tmp", d)
        lines.append(f"{s}  {os.path.basename(e)}\n")
        n += 1
    with open(dst + "/SHA256.tmp", "w") as f:
        f.writelines(lines)
    os.replace(dst + "/SHA256.tmp", dst + "/SHA256")
    print(L, bench, " ".join(l.split()[0][:12] + ":" + l.split()[1] for l in lines))
if L not in KEEP_BUILD and not L.startswith("p7stock_s") and not L.startswith("p7F_s"):
    for bd in glob.glob(f"{P}/private/spec-out/{L}/benchspec/CPU/*/build"):
        shutil.rmtree(bd, ignore_errors=True)
print(f"harvest {L}: {n} exes")

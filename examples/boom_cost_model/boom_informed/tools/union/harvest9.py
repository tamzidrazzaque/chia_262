#!/usr/bin/env python3
"""harvest9.py LABEL [BENCH...] : copy built exes from work/bulk/spec-out/LABEL to private/exe/LABEL/BENCH + SHA256 manifest (names X_base.LABEL)."""
import glob, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p9lib import P, INT, sha256
L = sys.argv[1]; B = sys.argv[2:] or INT
for b in B:
    ex = sorted(glob.glob(f"{P}/work/bulk/spec-out/{L}/benchspec/CPU/{b}/exe/*_base.{L}"))
    if not ex: print("noexe", L, b); continue
    od = f"{P}/private/exe/{L}/{b}"; os.makedirs(od, exist_ok=True)
    man = {}
    for e in ex:
        d = f"{od}/{os.path.basename(e)}"; shutil.copy2(e, d); man[os.path.basename(e)] = sha256(d)
    open(f"{od}/SHA256", "w").write("".join(f"{s}  {n}\n" for n, s in sorted(man.items())))
    print("harvested", L, b, {k: v[:12] for k, v in man.items()})

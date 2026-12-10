#!/usr/bin/env python3
"""U2 members that are not placed: 505.mcf_r = U1 compiler + -flto=2 (p9U2lto), 548.exchange2_r = gated objects, default order (single object file: no link order to change)."""
import os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p9lib import P, sha256
for bench, src in (("505.mcf_r", "p9U2lto"), ("548.exchange2_r", "p9U2gfs")):
    sd = f"{P}/private/exe/{src}/{bench}"; dd = f"{P}/private/exe/p9U2/{bench}"; os.makedirs(dd, exist_ok=True); man = {}
    for n in os.listdir(sd):
        if n == "SHA256": continue
        dn = n[: -len(src)] + "p9U2"; shutil.copy2(f"{sd}/{n}", f"{dd}/{dn}"); man[dn] = sha256(f"{dd}/{dn}")
    open(f"{dd}/SHA256", "w").write("".join(f"{s}  {n}\n" for n, s in sorted(man.items()))); print(bench, man)

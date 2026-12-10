#!/usr/bin/env python3
"""seeds.py U1SEED LABEL SEED  | seeds.py U2SHIFT LABEL SHIFT_BYTES : layout-control binaries (no SPEC material).
 U1SEED: whole-TU link-order shuffle of the p9U1 objects (code/relink.py, same algorithm as the stock seed relinks p7stock_s1/_s2 -> same permutation); seed 0 must reproduce p9U1.
 U2SHIFT: C3-ordered U2 relinked with the ordered region shifted by SHIFT bytes (pad sections, hwplace --shift) = placement layout control."""
import glob, os, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p9lib import P, INT, sha256
mode, label, arg = sys.argv[1], sys.argv[2], int(sys.argv[3])
HW = "/scratch/trazzaque/SLICE/boom-research/p9-union/code/hwplace9.py"
env = {"HOME": os.environ.get("HOME", "/tmp"), "PATH": "/usr/bin:/bin"}
def man_write(od, man): open(f"{od}/SHA256", "w").write("".join(f"{s}  {n}\n" for n, s in sorted(man.items())))
for b in INT:
    if mode == "U1SEED":
        if b == "548.exchange2_r": continue            # one object file: no link order
        bd = glob.glob(f"{P}/work/bulk/spec-out/p9U1/benchspec/CPU/{b}/build/build_base_p9U1.*")[0]
        src = f"{P}/private/exe/p9U1/{b}"; main = [n for n in os.listdir(src) if n.endswith("_base.p9U1") and not n.startswith(("ldecod", "imagevalidate"))][0]
        lname = main[: -len("_base.p9U1")]; od = f"{P}/private/exe/{label}/{b}"; os.makedirs(od, exist_ok=True)
        tmp = f"{P}/work/bulk/tmp/seed_{label}_{b}"; os.makedirs(tmp, exist_ok=True)
        r0 = subprocess.run(["python3", "-B", f"{P}/code/relink.py", bd, f"{tmp}/s0", "0", "--exe-name", lname], capture_output=True, text=True, env=env, cwd=bd)
        same0 = r0.returncode == 0 and sha256(f"{tmp}/s0") == sha256(f"{src}/{main}")
        r = subprocess.run(["python3", "-B", f"{P}/code/relink.py", bd, f"{od}/{lname}_base.{label}", str(arg), "--exe-name", lname], capture_output=True, text=True, env=env, cwd=bd)
        if r.returncode: print(b, "FAIL", r.stderr[-200:]); continue
        man = {f"{lname}_base.{label}": sha256(f"{od}/{lname}_base.{label}")}
        for n in os.listdir(src):
            if n.endswith("_base.p9U1") and n != main: shutil.copy2(f"{src}/{n}", f"{od}/{n[:-4]}{label}"); man[f"{n[:-4]}{label}"] = sha256(f"{od}/{n[:-4]}{label}")
        man_write(od, man); shutil.rmtree(tmp, ignore_errors=True)
        print(b, "seed", arg, "s0==U1:", same0, "differs from U1:", sha256(f"{od}/{lname}_base.{label}") != sha256(f"{src}/{main}"))
    else:
        if b in ("548.exchange2_r", "505.mcf_r"): continue
        wd = f"{P}/private/place/{b}"
        if not os.path.exists(f"{wd}/c3.ord"): print(b, "no c3 yet"); continue
        bd = glob.glob(f"{P}/work/bulk/spec-out/p9U2gfs/benchspec/CPU/{b}/build/build_base_p9U2gfs.*")[0]
        src = f"{P}/private/exe/p9U2/{b}"; main = [n for n in os.listdir(src) if n.endswith("_base.p9U2") and not n.startswith(("ldecod", "imagevalidate"))][0]
        lname = main[: -len("_base.p9U2")]; od = f"{P}/private/exe/{label}/{b}"; os.makedirs(od, exist_ok=True)
        subprocess.run(["python3", "-B", HW, "order", f"{wd}/prof.json", "c3", f"{wd}/c3_sh{arg}.ord", "--secs", f"{wd}/secs.json", "--shift", str(arg)], check=True, env=env)
        np_ = arg // 16
        subprocess.run(["python3", "-B", HW, "padobj", str(np_), f"{wd}/pad{arg}.o"], check=True, env=env)
        subprocess.run(["python3", "-B", HW, "link", bd, lname, f"{wd}/c3_sh{arg}.ord", f"{od}/{lname}_base.{label}", "--pad-obj", f"{wd}/pad{arg}.o"], check=True, env=env)
        man = {f"{lname}_base.{label}": sha256(f"{od}/{lname}_base.{label}")}
        for n in os.listdir(src):
            if n.endswith("_base.p9U2") and n != main: shutil.copy2(f"{src}/{n}", f"{od}/{n[:-4]}{label}"); man[f"{n[:-4]}{label}"] = sha256(f"{od}/{n[:-4]}{label}")
        man_write(od, man); print(b, "shift", arg, "ok")

#!/usr/bin/env python3
"""place.py BENCH [STRATEGY=c3]: profile-guided function placement for the p9U2fs (-ffunction-sections) build of BENCH.
 1. TEST-input run(s) of the default-order exe under QEMU + rvfront (prof=1): per-TB counts + taken-CFI edges [qemu-functional profile, TEST input only]
 2. hwplace.py (p6-icache-layout, read-only tool): profile -> per-function weights/edges; secs; order c3 (call-chain clustering, 4 KiB merge cap)
 3. relink with --section-ordering-file (the recorded final link line of the SPEC build)
 Output: private/exe/p9U2/BENCH/<exe>_base.p9U2 (+ helpers copied from p9U2fs, renamed) + SHA256; private/place/BENCH/*.
Profile is TEST, evaluation is TRAIN (no leakage). No SPEC material leaves private/."""
import glob, json, os, re, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p9lib import P, sha256, _lines, _strip
HW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hwplace9.py")
Q = "/scratch/trazzaque/SLICE/boom-research/p3-rtl-spec-sampling/qemu/qemu-9.2.4/build/qemu-riscv64"
PLUG = "/scratch/trazzaque/SLICE/boom-research/p6-icache-layout/code/qemu-front/librvfront.so"
SRC = "p9U2gfs"; DST = "p9U2"
bench = sys.argv[1]; strat = sys.argv[2] if len(sys.argv) > 2 else "c3"
root = f"{P}/work/bulk/spec-out/{SRC}/benchspec/CPU/{bench}"
bd = glob.glob(f"{root}/build/build_base_{SRC}.*")[0]
exes = sorted(glob.glob(f"{root}/exe/*"))
rd = sorted(glob.glob(f"{root}/run/run_base_test_{SRC}.*"))[-1]
wd = f"{P}/private/place/{bench}"; os.makedirs(wd, exist_ok=True)
# main exe = the one the benchmark's run commands invoke most (x264: x264_r)
cmds = []
for line in _lines(os.path.join(rd, "speccmds.cmd")):
    stdin = None
    toks = line.split(" ")
    while toks and toks[0] in ("-k", "-o", "-e", "-i"):
        if toks[0] == "-i": stdin = toks[1]
        toks = toks[1:] if toks[0] == "-k" else toks[2:]
    c = _strip(" ".join(toks))
    cmds.append((c, stdin))
names = [c.split(" ")[0] for c, _ in cmds]
main = max(set(names), key=names.count)
mainexe = os.path.basename(main).replace("./", "")
lname = mainexe[: -len("_base." + SRC)]
print(bench, "main", mainexe, "link name", lname, "ncmds", len(cmds))
tmp = f"{P}/work/bulk/tmp/place_{bench}"; shutil.rmtree(tmp, ignore_errors=True)
shutil.copytree(rd, tmp, symlinks=True)
parts = []
for i, (c, stdin) in enumerate(cmds if not (os.path.exists(f'{wd}/all.prof') and os.path.getsize(f'{wd}/all.prof') > 0) else []):
    out = f"{wd}/prof.{i}"
    if c.split(" ")[0].lstrip("./") == mainexe:
        cc = f"{Q} -plugin {PLUG},out={out},prof=1 " + c
    else:
        cc = f"{Q} " + c       # helper (e.g. ldecod): run unprofiled, its outputs feed later commands
    redir = f" < {tmp}/{stdin}" if stdin else ""
    r = subprocess.run(["bash", "-c", f"cd {tmp} && ulimit -s 8192 && exec nice -n 15 {cc}{redir} > {wd}/stdout.{i} 2> {wd}/stderr.{i}"],
                       env={"HOME": os.environ.get("HOME", "/tmp"), "PATH": "/usr/bin:/bin", "OMP_NUM_THREADS": "1"})
    print(" cmd", i, "rc", r.returncode, c[:90])
    if os.path.exists(out + ".prof"): parts.append(out + ".prof")
if parts:
    with open(f"{wd}/all.prof", "w") as o:
        for p in parts: o.write(open(p).read())
exe0 = f"{root}/exe/{mainexe}"
def hw(*a): subprocess.run(["python3", "-B", HW, *a], check=True)
hw("profile", exe0, f"{wd}/all.prof", f"{wd}/prof.json")
hw("secs", bd, lname, f"{wd}/secs.json")
hw("order", f"{wd}/prof.json", strat, f"{wd}/{strat}.ord", "--secs", f"{wd}/secs.json")
od = f"{P}/private/exe/{DST}/{bench}"; os.makedirs(od, exist_ok=True)
dst_main = f"{od}/{lname}_base.{DST}"
hw("link", bd, lname, f"{wd}/{strat}.ord", dst_main)
man = {os.path.basename(dst_main): sha256(dst_main)}
for e in exes:
    b = os.path.basename(e)
    if b == mainexe: continue
    d2 = f"{od}/{b[:-len(SRC)]}{DST}"; shutil.copy2(e, d2); man[os.path.basename(d2)] = sha256(d2)
open(f"{od}/SHA256", "w").write("".join(f"{s}  {n}\n" for n, s in sorted(man.items())))
print("placed", dst_main, man[os.path.basename(dst_main)][:16], "default", sha256(exe0)[:16])
shutil.rmtree(tmp, ignore_errors=True)

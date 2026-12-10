#!/usr/bin/env python3
"""prof_extra.py BENCH: TEST-input rvfront profile + c3 order for the p9U2gfs default-order exe of BENCH (used for benchmarks p9 did not place: 505.mcf_r, 548.exchange2_r).
Same steps/tools as p9-union/code/place.py (profile -> hwplace9.py profile/secs/order c3), but NO relink. Output results/place_extra/BENCH/{prof.json,secs.json,c3.ord}."""
import glob, os, shutil, subprocess, sys
sys.path.insert(0, "/scratch/trazzaque/SLICE/boom-research/p9-union/code")
from p9lib import P, _lines, _strip
HW = "/scratch/trazzaque/SLICE/boom-research/p9-union/code/hwplace9.py"
Q = "/scratch/trazzaque/SLICE/boom-research/p3-rtl-spec-sampling/qemu/qemu-9.2.4/build/qemu-riscv64"
PLUG = "/scratch/trazzaque/SLICE/boom-research/p6-icache-layout/code/qemu-front/librvfront.so"
SRC = "p9U2gfs"
bench = sys.argv[1]
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BULK = "/tmp/claude-200366/-scratch-trazzaque/17a131c5-be9f-4f54-82d1-89cdef5a3d36/scratchpad/p11-bulk/p11-selector"
root = f"{P}/work/bulk/spec-out/{SRC}/benchspec/CPU/{bench}"
bd = glob.glob(f"{root}/build/build_base_{SRC}.*")[0]
rd = sorted(glob.glob(f"{root}/run/run_base_test_{SRC}.*"))[-1]
wd = f"{H}/results/place_extra/{bench}"; os.makedirs(wd, exist_ok=True)
cmds = []
for line in _lines(os.path.join(rd, "speccmds.cmd")):
    stdin = None; t = line.split(" ")
    while t and t[0] in ("-k", "-o", "-e", "-i"):
        if t[0] == "-i": stdin = t[1]
        t = t[1:] if t[0] == "-k" else t[2:]
    cmds.append((_strip(" ".join(t)), stdin))
names = [c.split(" ")[0] for c, _ in cmds]; main = max(set(names), key=names.count)
mainexe = os.path.basename(main).replace("./", ""); lname = mainexe[: -len("_base." + SRC)]
tmp = f"{BULK}/prof_{bench}"; shutil.rmtree(tmp, ignore_errors=True); shutil.copytree(rd, tmp, symlinks=True)
parts = []
for i, (c, si) in enumerate(cmds if not os.path.exists(f"{wd}/all.prof") else []):
    out = f"{wd}/prof.{i}"
    cc = (f"{Q} -plugin {PLUG},out={out},prof=1 " if c.split(" ")[0].lstrip("./") == mainexe else f"{Q} ") + c
    redir = f" < {tmp}/{si}" if si else ""
    r = subprocess.run(["bash", "-c", f"cd {tmp} && ulimit -s 8192 && exec nice -n 15 {cc}{redir} > {wd}/stdout.{i} 2> {wd}/stderr.{i}"],
                       env={"HOME": os.environ.get("HOME", "/tmp"), "PATH": "/usr/bin:/bin", "OMP_NUM_THREADS": "1"})
    print("cmd", i, "rc", r.returncode)
    if os.path.exists(out + ".prof"): parts.append(out + ".prof")
if parts:
    with open(f"{wd}/all.prof", "w") as o:
        for p in parts: o.write(open(p).read())
exe0 = f"{root}/exe/{mainexe}"
def hw(*a): subprocess.run(["python3", "-B", HW, *a], check=True)
hw("profile", exe0, f"{wd}/all.prof", f"{wd}/prof.json")
hw("order", f"{wd}/prof.json", "c3", f"{wd}/c3.ord")   # secs.json only needed by strategy static; hwplace9 secs fails on this link line (shlex)
for f in glob.glob(f"{wd}/stdout.*") + glob.glob(f"{wd}/stderr.*") + glob.glob(f"{wd}/prof.[0-9]*"): os.remove(f)
os.remove(f"{wd}/all.prof"); shutil.rmtree(tmp, ignore_errors=True)
print("done", bench)

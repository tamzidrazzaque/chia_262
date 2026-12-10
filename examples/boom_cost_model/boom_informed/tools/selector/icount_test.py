#!/usr/bin/env python3
"""icount_test.py EXEDIR LABEL BENCH : exact dynamic instruction count [qemu-icount] of the TEST-input run of BENCH using the executables in EXEDIR/BENCH
(named *_base.LABEL). Reuses p9-union/code/p9lib.py (read-only) and its bpstat QEMU plugin; commands/inputs come from the never-run p7stock TEST run dir.
Writes results/icount_test/LABEL__BENCH.json. No SPEC material is stored (only the count, rc, exe sha)."""
import glob, json, os, re, shutil, subprocess, sys, tempfile, time
sys.path.insert(0, "/scratch/trazzaque/SLICE/boom-research/p9-union/code")
import p9lib as L
QPLUG = "/scratch/trazzaque/SLICE/boom-research/p3-anish-ablation/qemu-build"
exedir, label, bench = sys.argv[1:4]
BP = len(sys.argv) > 4 and sys.argv[4] == "bp"   # bp mode: branch-predictor MODEL stats [model] (TAGE-like + gshare) in addition to exact icount
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = f"{H}/results/{'bp_test' if BP else 'icount_test'}/{label}__{bench}.json"
if os.path.exists(out): print("cached", out); sys.exit(0)
os.makedirs(os.path.dirname(out), exist_ok=True)
BULK = "/tmp/claude-200366/-scratch-trazzaque/17a131c5-be9f-4f54-82d1-89cdef5a3d36/scratchpad/p11-bulk/p11-selector"
rd = L.stock_rundir(bench, "test")
cmds = [L._strip(l) for l in L._lines(os.path.join(rd, "speccmds.cmd"))]
# stdin redirects
stdins = []
for l in L._lines(os.path.join(rd, "speccmds.cmd")):
    t = l.split(" "); si = None
    while t and t[0] in ("-k", "-o", "-e", "-i"):
        if t[0] == "-i": si = t[1]
        t = t[1:] if t[0] == "-k" else t[2:]
    stdins.append(si)
tmp = tempfile.mkdtemp(prefix="ic-", dir=BULK); w = os.path.join(tmp, "run")
shutil.copytree(rd, w, symlinks=True)
shas = {}
mains = sorted({os.path.basename(c.split(" ")[0]) for c in cmds})
for m in mains:
    base = m[: -len(L.BASE)]                     # X_base.
    src = f"{exedir}/{bench}/{base}{label}"
    shutil.copy2(src, os.path.join(w, m)); shas[m] = L.sha256(src)
ins = 0; bpacc = [0, 0, 0, 0]; rcs = []; t0 = time.time()
try:
    for i, c in enumerate(cmds):
        redir = f" < {w}/{stdins[i]}" if stdins[i] else ""
        q = f"{QPLUG}/qemu-riscv64 -plugin {QPLUG}/libbpstat.so,outfile={tmp}/bp{i}{'' if BP else ',mode=inline'}"
        r = subprocess.run(["bash", "-c", f"cd {w} && ulimit -s 8192 && exec timeout 7200 {q} {c}{redir} "],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env={"HOME": os.environ.get("HOME", "/tmp"), "PATH": "/usr/bin:/bin", "OMP_NUM_THREADS": "1"})
        rcs.append(r.returncode)
        if os.path.exists(f"{tmp}/bp{i}"):
            for l in open(f"{tmp}/bp{i}"):
                if l.startswith("I "):
                    f = l.split(); ins += int(f[1])
                    if BP: bpacc = [a + int(b) for a, b in zip(bpacc, f[2:6])]
    ok, lines = L.compare(w); ok &= all(rc == 0 for rc in rcs)
    res = {"test_validates": bool(ok), "compare": lines, "label": label, "bench": bench, "icount": ins, "cond_branches": bpacc[0], "taken": bpacc[1], "tage_miss": bpacc[2], "gshare_miss": bpacc[3], "rcs": rcs, "ncmd": len(cmds), "sha256": shas, "wall_s": round(time.time() - t0, 1), "src": "qemu-icount, TEST input"}
    json.dump(res, open(out, "w"), indent=1)
    print(label, bench, ins, rcs, f"{time.time()-t0:.0f}s")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

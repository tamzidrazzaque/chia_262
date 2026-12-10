#!/usr/bin/env python3
"""fdo_train.py : FDO training step of code/fdo_chain.sh. For every benchmark with a p7fdo1 (instrumented,
-fprofile-generate=PROF1) exe: run the TEST input (p7stock's never-run test run dir: same commands, exe swapped) under
qemu-user, OMP_NUM_THREADS=1. The profile therefore comes from the TEST input; the F2 runs measure TRAIN.
Then copy every PROF1 *.gcda to PROF2 with the build-path label p7fdo1 -> p7fdo, which is exactly the name
-fprofile-use=PROF2 looks for when p7fdo compiles the same object in its own build dir (checked on a test file).
Writes state/fdo_train.json {bench: {status, rcs, ngcda}}; benchmarks without a profile are excluded from p7fdo.
Idempotent (a bench with status ok is skipped). Contains no SPEC material."""
import glob, os, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p7lib import *
from concurrent.futures import ThreadPoolExecutor
PROF1, PROF2 = f"{P}/private/fdoprof/gen", f"{P}/private/fdoprof/use"
st_path = f"{P}/state/fdo_train.json"
st = load_json(st_path, {})


def train(bench):
    if st.get(bench, {}).get("status") == "ok":
        return bench, st[bench]
    src = stock_rundir(bench, "test")
    mains = main_exes(bench)
    tmp = f"{P}/private/tmp/fdotrain_{bench}"
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.copytree(src, tmp, symlinks=True)
    rec = {"rcs": []}
    try:
        for e in mains:
            n1 = e[: -len(BASE)] + "p7fdo1"
            shutil.copy2(f"{P}/private/exe/p7fdo1/{bench}/{n1}", f"{tmp}/{n1}")
        cmds = []
        for line in open(f"{src}/speccmds.cmd"):
            line = line.rstrip("\n")
            if not line or line.startswith(("-E ", "-r", "-N ", "-C ", "-c ", "-u ")):
                continue
            from p7lib import _strip
            c = _strip(line)
            for e in mains:
                c = c.replace("./" + e, "./" + e[: -len(BASE)] + "p7fdo1")
            cmds.append(c)
        for c in cmds:
            r = subprocess.run(["bash", "-c", f"cd {tmp} && ulimit -s 8192 && exec timeout 36000 {QEMU} {c}"],
                               env={"HOME": os.environ.get("HOME", "/tmp"), "PATH": "/usr/bin:/bin", "OMP_NUM_THREADS": "1"})
            rec["rcs"].append(r.returncode)
        rec["ncmd"] = len(cmds)
    except Exception as ex:
        rec["error"] = str(ex)[:300]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return bench, rec


benches = [b for b in ALL if glob.glob(f"{P}/private/exe/p7fdo1/{b}/*")]
os.makedirs(PROF1, exist_ok=True); os.makedirs(PROF2, exist_ok=True)
with ThreadPoolExecutor(4) as ex:
    for bench, rec in ex.map(train, benches):
        if rec.get("status") == "ok":
            continue
        key = "#" + bench + "#build#"
        g1 = [f for f in os.listdir(PROF1) if key in f]
        rec["ngcda"] = len(g1)
        for f in g1:
            shutil.copy2(f"{PROF1}/{f}", f"{PROF2}/{f.replace('p7fdo1', 'p7fdo')}")
        ok = "error" not in rec and rec["rcs"] and all(x == 0 for x in rec["rcs"]) and g1
        rec["status"] = "ok" if ok else "fail"
        st[bench] = rec
        save_json(st_path, st)
        print(bench, rec["status"], rec.get("rcs"), "gcda", len(g1), rec.get("error", ""))
# benchmarks with no usable profile are excluded from p7fdo (with the reason)
for cf in glob.glob(f"{P}/configs/active/*p7fdo*.json"):
    c = load_json(cf)
    ex = c.get("exclude", {})
    for b in ALL:
        r = st.get(b)
        if r is None:
            ex[b] = "FDO: no instrumented (p7fdo1) build"
        elif r["status"] != "ok":
            ex[b] = f"FDO: test-input training failed (rcs {r.get('rcs')}, gcda {r.get('ngcda')}) {r.get('error', '')}"[:200]
        else:
            ex.pop(b, None)
    c["exclude"] = ex
    save_json(cf, c)

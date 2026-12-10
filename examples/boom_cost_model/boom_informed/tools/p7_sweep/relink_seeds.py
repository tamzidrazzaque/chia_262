#!/usr/bin/env python3
"""relink_seeds.py LABEL BASE SEED : layout-control binaries. For every benchmark built for BASE, re-run the SPEC
final link of each main exe with the object files in a seeded random order (p5-combined code/layout/relink.py,
copied to code/relink.py; seed 0 must reproduce BASE's exe bit-exactly, checked here per benchmark first).
Output: private/exe/LABEL/BENCH/<stem>.LABEL + SHA256. A benchmark whose seeded link equals the BASE exe
(e.g. a single object file) is recorded as a no-op in state/relink/LABEL.json and not measured.
Idempotent (skips benchmarks already done). Contains no SPEC material."""
import glob, os, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p7lib import *
label, base, seed = sys.argv[1], sys.argv[2], int(sys.argv[3])
st_path = f"{P}/state/relink/{label}.json"
st = load_json(st_path, {})
env = {"HOME": os.environ.get("HOME", "/tmp"), "PATH": "/usr/bin:/bin"}
for bench in ALL:
    if bench in st and st[bench].get("status") == "ok":
        continue
    bds = sorted(glob.glob(f"{P}/private/spec-out/{base}/benchspec/CPU/{bench}/build/build_base_{base}.*/make*.out"))
    if not bds:
        continue
    bd = os.path.dirname(bds[-1])
    try:
        mains = main_exes(bench)
    except FileNotFoundError:
        continue
    rec = {"exes": {}}
    outdir = f"{P}/private/exe/{label}/{bench}"
    tmp = f"{P}/private/tmp/relink_{label}_{bench}"
    shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    ok = True
    for e in mains:
        stem = e[: -len("." + BASE)]                 # e.g. mcf_r_base
        exe_name = stem[: -len("_base")]              # SPEC link output name, e.g. mcf_r
        base_exe = f"{P}/private/exe/{base}/{bench}/{stem}.{base}"
        if not os.path.exists(base_exe):
            ok = False; rec["error"] = f"no base exe {base_exe}"; break
        r0 = subprocess.run(["python3", f"{P}/code/relink.py", bd, f"{tmp}/s0", "0", "--exe-name", exe_name],
                            capture_output=True, text=True, env=env, cwd=bd)
        if "no link line found" in r0.stderr:
            # relink.py only rewrites link lines with >1 object: a single-object program (548.exchange2_r is one TU)
            # has no whole-object link order to shuffle -> recorded as a no-op layout control, not measured
            rec["exes"][f"{stem}.{label}"] = {"noop": True, "objs": "1", "note": "single object file"}
            continue
        if r0.returncode or sha256(f"{tmp}/s0") != sha256(base_exe):
            ok = False; rec["error"] = f"seed 0 does not reproduce {stem}: {r0.stderr[-300:]}"; break
        r = subprocess.run(["python3", f"{P}/code/relink.py", bd, f"{tmp}/sN", str(seed), "--exe-name", exe_name],
                           capture_output=True, text=True, env=env, cwd=bd)
        if r.returncode:
            ok = False; rec["error"] = f"seed {seed} link failed: {r.stderr[-300:]}"; break
        nobj = r.stdout.split("objs")[1].split()[0] if "objs" in r.stdout else "?"
        s = sha256(f"{tmp}/sN")
        rec["exes"][f"{stem}.{label}"] = {"sha256": s, "objs": nobj, "base_sha256": sha256(base_exe),
                                         "noop": s == sha256(base_exe)}
        os.makedirs(outdir, exist_ok=True)
        shutil.copy2(f"{tmp}/sN", f"{outdir}/{stem}.{label}")
    shutil.rmtree(tmp, ignore_errors=True)
    if ok:
        rec["noop"] = all(v["noop"] for v in rec["exes"].values())
        if not rec["noop"]:
            with open(f"{outdir}/SHA256.tmp", "w") as f:
                for n, v in rec["exes"].items():
                    f.write(f"{v['sha256']}  {n}\n")
            os.replace(f"{outdir}/SHA256.tmp", f"{outdir}/SHA256")
    rec["status"] = "ok" if ok else "error"
    st[bench] = rec
    save_json(st_path, st)
    print(label, bench, rec["status"], "noop" if rec.get("noop") else "", rec.get("error", ""))

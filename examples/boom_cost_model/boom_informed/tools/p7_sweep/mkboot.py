#!/usr/bin/env python3
"""mkboot.py [--smoke JOBSPEC...] [--force] : build the next FireSim boot image from the plan.

Selection: first the drift control (p7stock 548.exchange2_r, every boot), then 'ready' jobs in plan order until
their estimated target seconds reach BOOT_TARGET_S. A boot is only made if the ready work is >= MIN_BOOT_S, or no
work is still waiting on builds/validation, or --force. With --smoke, the given LABEL:BENCH jobs are used instead.
Stage (private/stage/NAME/p7/train/BENCH/): the never-run p7stock train run dir without *.cmd and executables,
each label's main exe(s) (sha256-checked against the manifest and the QEMU validation record), run_LABEL.sh
(p7lib.run_script = the exact commands QEMU validated). Image: mkimg.py (br-base copy + debugfs), zstd.
Writes state/boots/NAME.json (status built). The stage dir is deleted after the image is made.
Contains no SPEC material."""
import glob, os, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p7lib import *
import plan as planmod

BOOT_TARGET_S = 1400      # measured work per boot (~9 h wall at ~45 M target cycles/s), + the control
MIN_BOOT_S = 600
CONTROL = ("p7stock", "548.exchange2_r")
args = sys.argv[1:]
force = "--force" in args
smoke = [a for a in args if ":" in a]

p = planmod.plan()
est = p["est"]
existing = sorted(os.path.basename(f)[:-5] for f in glob.glob(f"{P}/state/boots/*.json"))
n = 1 + max([int(e[1:4]) for e in existing if e[:1] in "bs" and e[1:4].isdigit()] or [0])
name = (f"s{n:03d}" if smoke else f"b{n:03d}")

def vok(L, B):
    sh = {k: s for k, (pp, s) in label_exes(L, B).items()}
    v = load_json(f"{P}/state/val/{L}/{B}.json", {})
    return v.get("status") == "PASS" and v.get("sha256") == sh

sel = []
if smoke:
    for s in smoke:
        L, B = s.split(":")
        sel.append({"label": L, "bench": B, "est": est.get(B, 400.0)})
else:
    ready = [j for j in p["jobs"] if j["status"] == "ready"]
    waiting = [j for j in p["jobs"] if j["status"] == "waiting"]
    tot = 0.0
    for j in ready:
        if tot >= BOOT_TARGET_S:
            break
        sel.append(j); tot += j["est"]
    if not sel or (tot < MIN_BOOT_S and waiting and not force):
        print(f"no boot: ready {tot:.0f}s (min {MIN_BOOT_S}), waiting {len(waiting)}"); sys.exit(3)
jobs = [{"label": CONTROL[0], "bench": CONTROL[1], "est": est.get(CONTROL[1], 77.0), "control": True}] + sel
for i, j in enumerate(jobs):
    j["job"] = f"{name}c0" if j.get("control") else f"{name}j{i:02d}"
    # guest timeout: generous because FP estimates start from QEMU icount at an assumed IPC of 1.0
    j["tmo"] = int(max(1200, 5 * j["est"] + 600))
    if not vok(j["label"], j["bench"]):
        sys.exit(f"refusing: {j['label']} {j['bench']} not QEMU-validated with the current exe")

ST = f"{P}/private/stage/{name}"
shutil.rmtree(ST, ignore_errors=True)
os.makedirs(f"{ST}/p7", exist_ok=True); os.makedirs(f"{ST}/etc/init.d", exist_ok=True)
benches = sorted({j["bench"] for j in jobs})
manifest = []
for b in benches:
    src = stock_rundir(b)
    dst = f"{ST}/p7/train/{b}"
    shutil.copytree(src, dst, symlinks=True,
                    ignore=lambda d, names: [x for x in names if x.endswith(".cmd") or
                                             (d == src and os.path.isfile(os.path.join(d, x)) and os.access(os.path.join(d, x), os.X_OK))])
    for L in sorted({j["label"] for j in jobs if j["bench"] == b}):
        for nme, (path, s) in label_exes(L, b).items():
            shutil.copy2(path, f"{dst}/{nme}"); os.chmod(f"{dst}/{nme}", 0o755)
            if sha256(f"{dst}/{nme}") != s:
                sys.exit(f"copy corrupted {nme}")
            manifest.append(f"{s}  train/{b}/{nme}")
        with open(f"{dst}/run_{L}.sh", "w") as f:
            f.write(run_script(b, L))
        os.chmod(f"{dst}/run_{L}.sh", 0o755)
shutil.copy2(f"{P}/code/guest/p7run.sh", f"{ST}/p7/p7run.sh"); os.chmod(f"{ST}/p7/p7run.sh", 0o755)
shutil.copy2(f"{P}/private/guest/cyc", f"{ST}/p7/cyc"); os.chmod(f"{ST}/p7/cyc", 0o755)
shutil.copy2(f"{P}/code/guest/S99run", f"{ST}/etc/init.d/S99run"); os.chmod(f"{ST}/etc/init.d/S99run", 0o755)
with open(f"{ST}/p7/jobs.txt", "w") as f:
    for j in jobs:
        f.write(f"{j['job']} train {j['bench']} {j['label']} {j['tmo']}\n")
# no host paths may reach the guest
bad = subprocess.run(f"grep -lE '(^|[ ;])/(scratch|home)/' {ST}/p7/train/*/run_*.sh", shell=True, capture_output=True, text=True).stdout
if bad.strip():
    sys.exit("HOST PATH in run script: " + bad)
du = lambda d: int(subprocess.run(["du", "-sm", d], capture_output=True, text=True).stdout.split()[0])
need = du(ST)
outs = sum(2 * du(f"{ST}/p7/train/{j['bench']}") + 50 for j in jobs)
size = 600 + need * 2 + outs
os.makedirs(f"{P}/private/img", exist_ok=True)
img = f"{P}/private/img/{name}.img"
r = subprocess.run(["python3", f"{P}/code/mkimg.py", f"{P}/private/boot/br-base.img", img, str(size),
                    f"{ST}/p7:/p7", f"{ST}/etc/init.d:/etc/init.d"], capture_output=True, text=True, cwd=ST)
if r.returncode:
    sys.exit("mkimg failed: " + r.stdout[-500:] + r.stderr[-500:])
subprocess.run(["zstd", "-q", "-f", "-T4", img, "-o", img + ".zst"], check=True)
os.remove(img)
shutil.rmtree(ST, ignore_errors=True)
zsha = sha256(img + ".zst")
tot_est = sum(j["est"] for j in jobs)
# wall deadline = every job hitting its guest timeout, + boot and 60 target-s/job copy/tar, at a pessimistic 25 M target
# cycles/s, + 2 h. A boot that runs longer than that cannot be healthy (the guest timeouts would have fired).
deadline = int((150 + sum(j["tmo"] + 60 for j in jobs)) * 1e9 / 25e6 + 7200)
rec = {"name": name, "status": "built", "t_built": time.strftime("%F %T"), "jobs": jobs, "est_target_s": round(tot_est, 1),
       "deadline_wall_s": deadline, "img_zst": img + ".zst", "img_sha256": zsha, "img_mb": size, "exe_manifest": manifest,
       "smoke": bool(smoke)}
save_json(f"{P}/state/boots/{name}.json", rec)
print(f"built {name}: {len(jobs)} jobs, est {tot_est:.0f} target-s, image {size} MiB, zst {os.path.getsize(img + '.zst') >> 20} MiB, deadline {deadline}s")

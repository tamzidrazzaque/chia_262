#!/usr/bin/env python3
"""ingest.py : headless intake of new configs (wave 2). Every configs/incoming/*.json is checked and either activated
(moved to configs/active/) or rejected (configs/rejected/NAME.json + NAME.reason). Formats (see log.md "Wave 2"):
  {"label": "p7bfX", "tier": 2.5, "order": 1, "desc": "...", "measure": ["548.exchange2_r", ...] | ["ALL"|"INT"|"FP"],
   "source": {"kind": "exes", "binaries": {"548.exchange2_r": {"exe": "/abs/exe", "sha256": "<64 hex>"}, ...}}}
  {"label": "p7X", "tier": 3.5, "order": 1, "desc": "...", "measure": ["ALL"],
   "source": {"kind": "cfg", "bin": "/abs/dir/with/riscv64-unknown-linux-gnu-{gcc,g++,gfortran}", "extra": "<OPTIMIZE extra>",
              "mode": "plain"|"fdo"}}
'exes': each exe is sha256-checked and copied to private/exe/LABEL/BENCH/<stem>.LABEL (stem = p7stock's main exe;
inputs/commands/compare come from p7stock). 'cfg': code/gen_cfg.sh + a build step configs/active/LABEL.build (build_all.sh).
Then QEMU validation, planning, staging, running, collecting happen automatically like wave 1.
After an activation, pushed boots that have not started are withdrawn so the new priorities apply at once."""
import glob, json, os, re, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p7lib import *

def log(m):
    with open(f"{P}/logs/ingest.log", "a") as f:
        f.write(f"{time.strftime('%F %T')} {m}\n")
    print(m)

active = {load_json(f, {}).get("label") for f in glob.glob(f"{P}/configs/active/*.json")}
activated = False
for f in sorted(glob.glob(f"{P}/configs/incoming/*.json")):
    base = os.path.basename(f)[:-5]
    try:
        c = json.load(open(f))
        L = c.get("label", "")
        if not re.fullmatch(r"[A-Za-z0-9_]{2,24}", L):
            raise ValueError(f"bad label {L!r}")
        if L in active:
            raise ValueError(f"label {L} already active")
        float(c.get("tier", "x"))
        src = c.get("source", {})
        k = src.get("kind")
        if k == "exes":
            bins = src["binaries"]
            c.setdefault("measure", list(bins))
            for b, d in bins.items():
                if b not in ALL:
                    raise ValueError(f"unknown benchmark {b}")
                mains = main_exes(b)
                if len(mains) != 1:
                    raise ValueError(f"{b}: {len(mains)} main exes")
                if sha256(d["exe"]) != d["sha256"]:
                    raise ValueError(f"sha256 mismatch {d['exe']}")
            for b, d in bins.items():
                stem = main_exes(b)[0][: -len("." + BASE)]
                od = f"{P}/private/exe/{L}/{b}"
                os.makedirs(od, exist_ok=True)
                shutil.copy2(d["exe"], f"{od}/{stem}.{L}"); os.chmod(f"{od}/{stem}.{L}", 0o755)
                with open(f"{od}/SHA256", "w") as g:
                    g.write(f"{d['sha256']}  {stem}.{L}\n")
        elif k == "cfg":
            bn = src["bin"]
            for x in ("gcc", "g++", "gfortran"):
                if not os.access(f"{bn}/riscv64-unknown-linux-gnu-{x}", os.X_OK):
                    raise ValueError(f"missing compiler {bn}/riscv64-unknown-linux-gnu-{x}")
            r = subprocess.run([f"{P}/code/gen_cfg.sh", L, bn, src.get("extra", ""), src.get("mode", "plain")],
                               env={**os.environ, "CFGDIR": f"{P}/private/cfg"}, capture_output=True, text=True)
            if r.returncode:
                raise ValueError("gen_cfg failed " + r.stderr[-200:])
            ms = []
            for m in c.get("measure", ["ALL"]):
                ms += {"ALL": ALL, "INT": INT, "FP": FP}.get(m, [m])
            with open(f"{P}/configs/active/{L}.build", "w") as g:
                g.write(f"{L} build {' '.join(ms)}\n")
            c["source"]["kind"] = "build"
        else:
            raise ValueError(f"unknown source kind {k!r}")
        c["ingested"] = time.strftime("%F %T")
        save_json(f"{P}/configs/active/{base}.json", c)
        os.remove(f)
        active.add(L); activated = True
        log(f"activated {L} tier {c['tier']} ({k}) from {base}.json")
    except Exception as e:
        os.makedirs(f"{P}/configs/rejected", exist_ok=True)
        shutil.move(f, f"{P}/configs/rejected/{base}.json")
        with open(f"{P}/configs/rejected/{base}.reason", "w") as g:
            g.write(f"{time.strftime('%F %T')} {type(e).__name__}: {e}\n")
        log(f"REJECTED {base}.json: {e}")
if activated:
    for bf in glob.glob(f"{P}/state/boots/*.json"):
        b = load_json(bf)
        if b and b["status"] == "pushed":
            subprocess.run([f"{P}/code/withdraw.sh", b["name"]])
        elif b and b["status"] == "built":
            b["status"] = "withdrawn"; save_json(bf, b)
            if os.path.exists(b["img_zst"]):
                os.remove(b["img_zst"])
    # a new build step is picked up by build_all.sh (tick.sh starts it every pass; it re-reads configs/active/*.build)

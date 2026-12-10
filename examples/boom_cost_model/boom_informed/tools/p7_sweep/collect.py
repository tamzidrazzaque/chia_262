#!/usr/bin/env python3
"""collect.py : pull and verify every FINISHED boot that is not collected yet (only those dirs, never the whole
results tree), then validate each job (SPEC compare.cmd/specdiff on the guest outputs, sha256 of the exe that ran)
and record it in state/results/LABEL/BENCH.json. Also refreshes state/instance_status.txt. Idempotent and
restartable: a boot is marked collected only after all its jobs are recorded; re-running redoes nothing that is done.
Path: instance ~/p7/results/NAME -> manager ~/megaboom-driver/sweep/results/NAME (rsync) -> a3 (tar|zstd, md5
verified against the manager copy) -> private/results/NAME. Contains no SPEC material."""
import glob, os, re, shutil, subprocess, sys, tarfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p7lib import *

K = ["-i", os.path.expanduser("${F2_SSH_KEY:-$HOME/.ssh/f2_manager_key}"), "-o", "ConnectTimeout=30", "-o", "BatchMode=yes"]
import os
M = "ubuntu@" + os.environ["F2_MANAGER_HOST"]
IP = "192.168.1.240"
ISSH = f"ssh -i ${F2_FIRESIM_KEY:-~/firesim.pem} -o UserKnownHostsFile=~/megaboom-driver/sweep/known_hosts -o BatchMode=yes -o ConnectTimeout=30 ubuntu@{IP}"
RS = f"rsync -a -e 'ssh -i ${F2_FIRESIM_KEY:-~/firesim.pem} -o UserKnownHostsFile=~/megaboom-driver/sweep/known_hosts -o BatchMode=yes'"
assert IP == "192.168.1.240"


def mgr(cmd, binary=False, timeout=3600):
    r = subprocess.run(["ssh"] + K + [M, cmd], capture_output=True, timeout=timeout)
    out = r.stdout
    while out.startswith(b"Agent pid"):
        out = out[out.index(b"\n") + 1:]
    return r.returncode, (out if binary else out.decode(errors="replace"))


def inst(cmd, timeout=600):
    import shlex
    return mgr(f"{ISSH} {shlex.quote(cmd)}", timeout=timeout)


def log(msg):
    with open(f"{P}/logs/collect.log", "a") as f:
        f.write(f"{time.strftime('%F %T')} {msg}\n")


def instance_status():
    # NEVER 'fpga-describe-local-image -R' here: -R rescans/resets the PCI slot and kills a running FireSim driver
    # (smoke boots s001, s002 and the p4-image A/B t001 died within seconds of a 10-min tick, 2026-12-06)
    rc, out = inst("cd ~/p7 && for d in $(ls -d results/*/ 2>/dev/null); do n=$(basename $d); printf 'BOOT %s begin=%s end=%s\\n' $n "
                   "\"$(cat $d/begin 2>/dev/null)\" \"$(cat $d/end 2>/dev/null)\"; done; echo QUEUE $(ls queue | grep -v -e sha256 -e deadline | tr '\\n' ' '); "
                   "echo CUR $(cat sim/cur.name 2>/dev/null); echo DF $(df -m / | awk 'NR==2{print $4}'); "
                   "echo RUNNER $(screen -ls | grep -c '\\.p7q'); echo DRIVER $(screen -ls | grep -c '\\.fsim0'); "
                   "if screen -ls | grep -q '\\.fsim0'; then echo AGFI not-queried-while-driver-runs; else echo AGFI $(sudo fpga-describe-local-image -S 0 -H | grep -o 'agfi-[0-9a-f]* *[a-z]*' | head -1); fi; "
                   "echo LAST $(grep -a P7 sim/uartlog 2>/dev/null | tail -1); tail -3 results/queue.log | sed 's/^/QLOG /'")
    with open(f"{P}/state/instance_status.txt.tmp", "w") as f:
        f.write(f"# {time.strftime('%F %T')} rc={rc}\n" + out)
    os.replace(f"{P}/state/instance_status.txt.tmp", f"{P}/state/instance_status.txt")
    st = {}
    for l in out.splitlines():
        m = re.match(r"BOOT (\S+) begin=(.*) end=(.*)$", l)
        if m:
            st[m.group(1)] = {"begin": m.group(2).strip(), "end": m.group(3).strip()}
    return rc, st


def pull(name):
    dst = f"{P}/private/results/{name}"
    rc, out = mgr(f"mkdir -p ~/megaboom-driver/sweep/results && cd ~/megaboom-driver/sweep/results && "
                  f"{RS} ubuntu@{IP}:p7/results/{name}/ {name}/ && {RS} ubuntu@{IP}:p7/results/queue.log ./ && echo RSYNC_OK")
    if "RSYNC_OK" not in out:
        raise RuntimeError(f"rsync {name}: {out[-300:]}")
    rc, raw = mgr(f"cd ~/megaboom-driver/sweep/results && tar -cf - {name} | zstd -q -3 -T4", binary=True)
    tmp = f"{P}/private/tmp/pull_{name}"
    shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    with open(f"{tmp}/t.zst", "wb") as f:
        f.write(raw)
    subprocess.run(f"zstd -dc {tmp}/t.zst | tar -C {tmp} -xf -", shell=True, check=True)
    rc, mmd5 = mgr(f"cd ~/megaboom-driver/sweep/results && find {name} -type f | sort | xargs md5sum")
    lmd5 = subprocess.run(f"cd {tmp} && find {name} -type f | sort | xargs md5sum", shell=True, capture_output=True, text=True).stdout
    if mmd5.strip() != lmd5.strip() or not lmd5.strip():
        raise RuntimeError(f"md5 mismatch pulling {name}")
    shutil.rmtree(dst, ignore_errors=True)
    os.replace(f"{tmp}/{name}", dst)
    shutil.rmtree(tmp, ignore_errors=True)
    log(f"pulled {name}: {len(lmd5.splitlines())} files md5 OK")


def record(label, bench, att):
    p = f"{P}/state/results/{label}/{bench}.json"
    r = load_json(p, {"attempts": []})
    r["attempts"] = [a for a in r["attempts"] if a["job"] != att["job"]] + [att]
    save_json(p, r)


def check_job(boot, j, uart):
    jd = f"{P}/private/results/{boot['name']}/p7out/{j['job']}"
    att = {"job": j["job"], "boot": boot["name"], "label": j["label"], "bench": j["bench"],
           "control": bool(j.get("control")), "t": time.strftime("%F %T")}
    started = f"P7START {j['job']} " in uart
    if not os.path.exists(f"{jd}/done"):
        att["status"] = "noresult" if started else "notstarted"
        att["counts"] = started
        return att
    c = open(f"{jd}/cyc.txt").read().split() if os.path.exists(f"{jd}/cyc.txt") else []
    tl = [l for l in open(f"{jd}/time.txt").read().splitlines() if l.strip()] if os.path.exists(f"{jd}/time.txt") else []
    t = tl[-1].split() if tl else []
    att.update({"rc": c[0] if c else "NA", "real_s": t[0] if len(t) >= 3 else "NA", "user_s": t[1] if len(t) >= 3 else "NA",
                "sys_s": t[2] if len(t) >= 3 else "NA", "cycles": c[1] if len(c) >= 3 else "NA",
                "instret": c[2] if len(c) >= 3 else "NA"})
    # the exe that ran must be the staged, QEMU-validated one
    want = {n: s for n, (p, s) in label_exes(j["label"], j["bench"]).items()}
    got = {}
    if os.path.exists(f"{jd}/sha256.txt"):
        for l in open(f"{jd}/sha256.txt"):
            pp = l.split()
            if len(pp) == 2:
                got[pp[1]] = pp[0]
    att["sha_ok"] = all(got.get(n) == s for n, s in want.items())
    if att["rc"] != "0":
        att["status"] = f"FAIL_rc{att['rc']}"
    elif not att["sha_ok"]:
        att["status"] = "FAIL_sha"
    else:
        tmp, w = fresh_workdir(j["bench"])
        try:
            with tarfile.open(f"{jd}/outputs.tar") as t:
                t.extractall(w)
            ok, lines = compare(w)
        except Exception as e:
            ok, lines = False, [f"compare error {e}"]
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        with open(f"{jd}/validate.txt", "w") as f:
            f.write(("PASS" if ok else "FAIL") + f" {j['label']} train {j['bench']}\n" + "\n".join(lines) + "\n")
        att["status"] = "PASS" if ok else "FAIL_spec"
        att["compare"] = lines[:6]
    att["counts"] = True
    return att


def main():
    os.makedirs(f"{P}/logs", exist_ok=True)
    rc, st = instance_status()
    if rc != 0:
        log(f"instance unreachable rc={rc}")
        return
    changed = False
    for f in sorted(glob.glob(f"{P}/state/boots/*.json")):
        b = load_json(f)
        n = b["name"]
        if b["status"] in ("collected", "withdrawn", "built"):
            continue
        s = st.get(n, {})
        if s.get("begin") and not s.get("end") and b["status"] != "running":
            b["status"] = "running"; b["t_begin"] = s["begin"]; save_json(f, b)
        if not s.get("end"):
            continue
        try:
            pull(n)
        except Exception as e:
            log(f"pull {n} failed: {e}"); continue
        ups = glob.glob(f"{P}/private/results/{n}/uartlog")
        uart = open(ups[0], errors="replace").read() if ups else ""
        for j in b["jobs"]:
            att = check_job(b, j, uart)
            record(j["label"], j["bench"], att)
            j["result"] = att["status"]
            log(f"{n} {j['job']} {j['label']} {j['bench']} {att['status']} {att.get('real_s', '')}")
        b["status"] = "collected"; b["end"] = s["end"]; b["t_collected"] = time.strftime("%F %T")
        save_json(f, b)
        changed = True
        mgr(f"rm -rf ~/megaboom-driver/sweep/results/{n}")
        if os.path.exists(b.get("img_zst", "")):
            os.remove(b["img_zst"])
    if changed or "--tables" in sys.argv:
        subprocess.run(["python3", f"{P}/code/tables.py"])


if __name__ == "__main__":
    main()

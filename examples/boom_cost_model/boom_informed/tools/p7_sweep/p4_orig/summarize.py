#!/usr/bin/env python3
"""Validate and tabulate FPGA jobs in private/results/*/p4out/*: one row per job.
Writes results/fpga_results.tsv (numbers + PASS/FAIL only). Label: [firesim-megaboom-f2]."""
import glob, os, re, subprocess
P = "/scratch/trazzaque/SLICE/boom-research/p4-fpga-spec"
rows = []
jobs = {}
for up in glob.glob(f"{P}/private/results/**/*uartlog", recursive=True):
    for l in open(up, errors="replace"):
        m = re.search(r"P4START (\S+) (\S+) (\S+) (\S+)", l)
        if m:
            jobs[m.group(1)] = m.groups()[1:]
for jd in sorted(glob.glob(f"{P}/private/results/*/p4out/*")):
    job = os.path.basename(jd)
    if not os.path.exists(f"{jd}/done") or job not in jobs:
        continue
    size, bench, label = jobs[job]
    if not os.path.exists(f"{jd}/validate.txt"):
        subprocess.run(["python3", f"{P}/code/validate.py", jd, label, size, bench], capture_output=True)
    v = open(f"{jd}/validate.txt").readline().split()[0] if os.path.exists(f"{jd}/validate.txt") else "NA"
    tl = [l for l in open(f"{jd}/time.txt").read().splitlines() if l.strip()]
    t = tl[-1].split() if tl else []      # busybox time prefixes "Command exited with non-zero status N"
    c = open(f"{jd}/cyc.txt").read().split()
    if len(t) < 3:
        t = ["NA"] * 3
    if len(c) < 3:                        # guest could not record cyc (e.g. guest disk full): no measurement
        c = ["NA"] * 3
    if c[0] != "0":                       # job exit status != 0: never a valid measurement
        v = f"FAIL_rc{c[0]}"
    cyc, ins = c[1], c[2]
    ipc = f"{int(ins)/int(cyc):.3f}" if cyc.isdigit() and ins.isdigit() else "NA"
    rows.append([job, bench, size, label, c[0], t[0], t[1], t[2], cyc, ins, ipc, v])
hdr = ["job", "bench", "size", "label", "rc", "real_s", "user_s", "sys_s", "cycles", "instret", "ipc", "spec_verify"]
with open(f"{P}/results/fpga_results.tsv", "w") as f:
    f.write("# [firesim-megaboom-f2] MegaBoomV3 FRFCFS16GBQuadRankLLC4MB F2, agfi-0f4582f3f39b9a8a4, 1 GHz target; counters = whole-system deltas\n")
    f.write("\t".join(hdr) + "\n")
    for r in rows:
        f.write("\t".join(r) + "\n")
for r in rows:
    print("\t".join(r))

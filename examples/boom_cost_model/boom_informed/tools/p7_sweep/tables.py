#!/usr/bin/env python3
"""tables.py : result tables from state/ (numbers + PASS/FAIL only, no SPEC material), all [firesim-megaboom-f2].
  results/p7_results.tsv   one row per F2 job attempt of this sweep (incl. per-boot drift controls)
  results/p7_table.tsv     bench x config: train seconds (guest /usr/bin/time real) and ratio vs stock;
                           'p4:' = reused byte-identical p4-lane measurement, '=' = identical binary measured under
                           another label, 'x' = excluded (see p7_exclusions.tsv), '-' = not measured yet
  results/p7_controls.tsv  548.exchange2_r p7stock control per boot vs the p4 reference 76,784,723,327 cycles
  results/p7_exclusions.tsv  every excluded/failed/noop (label, bench) with the reason
Then copies them to /home/eecs/trazzaque/boom-research-backup/p7-sweep/ (latest + dated)."""
import glob, math, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p7lib import *
import plan as planmod

TAG = "# [firesim-megaboom-f2] MegaBoomV3 F2 (agfi-0f4582f3f39b9a8a4, 1 GHz target), instance i-0ccdf7323fadefce0; TRAIN inputs; counters = whole-system deltas"
REF_CYC = 76784723327
p = planmod.plan()
cfgs = planmod.configs()
labels = [c["label"] for c in cfgs]
os.makedirs(f"{P}/results", exist_ok=True)

# 1. all attempts
rows = []
for f in sorted(glob.glob(f"{P}/state/results/*/*.json")):
    for a in load_json(f, {"attempts": []})["attempts"]:
        rows.append(a)
rows.sort(key=lambda a: a["job"])
hdr = ["job", "boot", "bench", "label", "control", "rc", "real_s", "user_s", "sys_s", "cycles", "instret", "ipc", "sha_ok", "status"]
with open(f"{P}/results/p7_results.tsv", "w") as f:
    f.write(TAG + "\n" + "\t".join(hdr) + "\n")
    for a in rows:
        ipc = "NA"
        try:
            ipc = f"{int(a['instret']) / int(a['cycles']):.3f}"
        except (KeyError, ValueError, ZeroDivisionError):
            pass
        f.write("\t".join(str(x) for x in [a["job"], a["boot"], a["bench"], a["label"], int(a.get("control", False)),
                                           a.get("rc", "NA"), a.get("real_s", "NA"), a.get("user_s", "NA"), a.get("sys_s", "NA"),
                                           a.get("cycles", "NA"), a.get("instret", "NA"), ipc, a.get("sha_ok", "NA"), a["status"]]) + "\n")

# 2. bench x config
val = {}
reuse = load_json(f"{P}/state/reuse_index.json", {})
for j in p["jobs"]:
    k = (j["label"], j["bench"])
    if j["status"] == "done":
        a = [x for x in load_json(f"{P}/state/results/{j['label']}/{j['bench']}.json")["attempts"] if x["status"] == "PASS"][0]
        val[k] = (float(a["real_s"]), a["real_s"])
    elif j["status"] == "reused":
        k, h = j["reuse_key"]
        r = reuse[k][h][0]
        val[k] = (float(r["real_s"]), "p4:" + r["real_s"])
    elif j["status"] in ("excluded", "failed", "noop"):
        val[k] = (None, "x" if j["status"] != "noop" else "noop")
for j in p["jobs"]:
    if j["status"] == "dup":
        src = tuple(j["why"].split("/"))
        if src in val and val[src][0] is not None:
            val[(j["label"], j["bench"])] = (val[src][0], "=" + val[src][1].replace("p4:", ""))
stock = {b: val.get(("p7stock", b), (None,))[0] for b in ALL}
with open(f"{P}/results/p7_table.tsv", "w") as f:
    f.write(TAG + "\n# seconds | ratio vs p7stock (p4stock-identical on intrate). Geomean over benchmarks with both values.\n")
    f.write("bench\t" + "\t".join(labels) + "\t|\t" + "\t".join(f"{l}/stock" for l in labels[1:]) + "\n")
    for b in ALL:
        cells = [val.get((l, b), (None, "-"))[1] for l in labels]
        rats = []
        for l in labels[1:]:
            v = val.get((l, b), (None,))[0]
            rats.append(f"{v / stock[b]:.4f}" if v and stock[b] else "-")
        f.write(b + "\t" + "\t".join(cells) + "\t|\t" + "\t".join(rats) + "\n")
    for grp, bl in (("geomean_INT", INT), ("geomean_FP", FP), ("geomean_ALL", ALL)):
        out = []
        for l in labels[1:]:
            rs = [val[(l, b)][0] / stock[b] for b in bl if val.get((l, b), (None,))[0] and stock[b]]
            out.append(f"{math.exp(sum(map(math.log, rs)) / len(rs)):.4f}(n={len(rs)})" if rs else "-")
        f.write(grp + "\t" * len(labels) + "\t|\t" + "\t".join(out) + "\n")

# 3. controls
with open(f"{P}/results/p7_controls.tsv", "w") as f:
    f.write(TAG + f"\n# drift control: p7stock 548.exchange2_r train (sha256 == p4stock 96219a63...) first job of every boot; ref cycles {REF_CYC} (p4 v01)\n")
    f.write("job\tboot\treal_s\tcycles\tdelta_vs_ref\tstatus\n")
    for a in rows:
        if a.get("control") or (a["label"], a["bench"]) == ("p7stock", "548.exchange2_r"):
            d = "NA"
            try:
                d = f"{int(a['cycles']) / REF_CYC - 1:+.2e}"
            except (KeyError, ValueError):
                pass
            f.write(f"{a['job']}\t{a['boot']}\t{a.get('real_s', 'NA')}\t{a.get('cycles', 'NA')}\t{d}\t{a['status']}\n")

# 4. exclusions
with open(f"{P}/results/p7_exclusions.tsv", "w") as f:
    f.write("label\tbench\tstatus\treason\n")
    for j in p["jobs"]:
        if j["status"] in ("excluded", "failed", "noop", "dup", "reused"):
            f.write(f"{j['label']}\t{j['bench']}\t{j['status']}\t{j.get('why', '')}\n")

# 5. backup
B = "/home/eecs/trazzaque/boom-research-backup/p7-sweep"
os.makedirs(B, exist_ok=True)
stamp = time.strftime("%Y%m%d")
for n in ("p7_results.tsv", "p7_table.tsv", "p7_controls.tsv", "p7_exclusions.tsv"):
    shutil.copy2(f"{P}/results/{n}", f"{B}/{n}")
    shutil.copy2(f"{P}/results/{n}", f"{B}/{n[:-4]}_{stamp}.tsv")
print("tables written; backup", B)

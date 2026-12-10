#!/usr/bin/env python3
"""reuse.py : index of EXISTING [firesim-megaboom-f2] TRAIN measurements of the p4 lane (read-only), keyed by the
sha256 of the main executable that ran (from p4's staged private/img/*.exe.sha256 manifests; fallback: the exe in
p4's private/spec-out). A p7 job whose main exe sha256 matches a SPEC-PASS p4 row is not re-run ("reused").
Writes state/reuse_index.json. Contains no SPEC material."""
import csv, glob, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p7lib import P, save_json, sha256, loadhash
P4 = "/scratch/trazzaque/SLICE/boom-research/p4-fpga-spec"

lab_sha = {}   # (label, bench, exe stem) -> set(sha)
for f in glob.glob(f"{P4}/private/img/*.exe.sha256"):
    for l in open(f):
        p = l.split()
        if len(p) != 2:
            continue
        s, path = p
        parts = path.split("/")
        if len(parts) != 3 or parts[0] != "train":
            continue
        bench, exe = parts[1], parts[2]
        m = re.match(r"(.+_base)\.(.+)$", exe)
        if m:
            lab_sha.setdefault((m.group(2), bench, m.group(1)), set()).add(s)
idx = {}
rows = [r for r in csv.reader(open(f"{P4}/results/fpga_results.tsv"), delimiter="\t") if r and not r[0].startswith("#")]
hdr = rows[0]
for r in rows[1:]:
    d = dict(zip(hdr, r))
    if d.get("size") != "train" or d.get("spec_verify") != "PASS" or d.get("rc") != "0":
        continue
    stem = None
    cands = [(k, v) for k, v in lab_sha.items() if k[0] == d["label"] and k[1] == d["bench"]]
    if not cands:   # fallback: the label's run-dir exe in p4 spec-out
        for e in glob.glob(f"{P4}/private/spec-out/{d['label']}/benchspec/CPU/{d['bench']}/run/run_base_train_*/*_base.{d['label']}"):
            stem = os.path.basename(e).rsplit(".", 1)[0]
            cands.append(((d["label"], d["bench"], stem), {sha256(e)}))
    for (lab, bench, stem), shas in cands:
        if "imagevalidate" in stem or "ldecod" in stem:
            continue
        for s in shas:
            idx.setdefault(s, []).append({"job": d["job"], "bench": bench, "label": lab, "stem": stem,
                                          "real_s": d["real_s"], "cycles": d["cycles"], "instret": d["instret"]})
# loadable-image hash of every indexed exe (find the file by sha256 among p4's spec-out copies)
lidx = {}
for s, v in idx.items():
    r = v[0]
    for e in glob.glob(f"{P4}/private/spec-out/{r['label']}/benchspec/CPU/{r['bench']}/*/*/{r['stem']}.{r['label']}") + \
             glob.glob(f"{P4}/private/spec-out/{r['label']}/benchspec/CPU/{r['bench']}/exe/{r['stem']}.{r['label']}"):
        if sha256(e) == s:
            lh = loadhash(e)
            for x in v:
                x["loadhash"] = lh
            lidx.setdefault(lh, []).extend(v)
            break
idx = {"sha256": idx, "loadhash": lidx}
save_json(f"{P}/state/reuse_index.json", idx)
print(f"reuse index: {len(idx['sha256'])} exe sha256, {len(idx['loadhash'])} load hashes with PASS train rows")

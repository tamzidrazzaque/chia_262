#!/usr/bin/env python3
"""evaluate.py: compare selector decisions (results/selector_decisions.json) with (a) U2's actual per-benchmark choices and (b) measured F2 outcomes.
F2 data are read from p4 fpga_results.tsv and p7_table.tsv ONLY here (the selector never sees them). All F2 numbers [firesim-megaboom-f2], TRAIN, n=1 binary unless noted.
Writes results/eval.tsv and prints a table. Verdict rules (fixed here; layout sd = values stated in p9-union log R2 / FINAL_REPORT 2.1):
  F2 effect counts as RESOLVED if |1-ratio| > 2*layout_sd of that benchmark; otherwise 'within noise'; no matching control -> 'no F2 control'."""
import csv, json, math
R = "/scratch/trazzaque/SLICE/boom-research"; H = f"{R}/p11-selector"
INT = "500.perlbench_r 502.gcc_r 505.mcf_r 520.omnetpp_r 523.xalancbmk_r 525.x264_r 531.deepsjeng_r 541.leela_r 548.exchange2_r 557.xz_r".split()
SD = {"505.mcf_r": .023, "525.x264_r": .017, "523.xalancbmk_r": .042, "520.omnetpp_r": .009, "541.leela_r": .003, "548.exchange2_r": .004}   # layout sd of stock relinks; others assumed 2.6%
sd = lambda b: SD.get(b, .026)
rows = [l.rstrip("\n").split("\t") for l in open(f"{R}/p4-fpga-spec/results/fpga_results.tsv") if not l.startswith("#")][1:]
t = {}   # (bench,label) -> list of seconds (train)
for r in rows:
    if r[2] == "train" and r[4] == "0" and r[11] == "PASS": t.setdefault((r[1], r[3]), []).append(float(r[5]))
stock = {b: t[(b, "p4stock")][0] for b in INT}
p9u2 = {}
hdr = None
for l in open(f"{R}/p7-sweep/results/p7_table.tsv"):
    p = l.rstrip("\n").split("\t")
    if p[0] == "bench": hdr = p; continue
    if hdr and p[0] in INT:
        v = p[hdr.index("p9U2")]
        if v not in ("-", "x"): p9u2[p[0]] = float(v)
f2 = lambda b, lab: (t[(b, lab)][0] / stock[b]) if (b, lab) in t else None
sel = json.load(open(f"{H}/results/selector_decisions.json"))
# U2's actual choices (p9-union log, 'U2 members' line)
U2 = {b: dict(LTO="on" if b == "505.mcf_r" else "off", CI="on", PLC="on" if b not in ("505.mcf_r", "548.exchange2_r") else "off", RU_veto="on") for b in INT}
U2["505.mcf_r"]["CI"] = "n/a"   # gate changed 0 mcf functions
def verdict(dec_on, eff, b):
    if eff is None: return "no F2 control"
    gain = 1 - eff
    if abs(gain) <= 2 * sd(b): return "within noise"
    return "agree" if (gain > 0) == dec_on else "DISAGREE"
out = []
def add(b, comp, selv, u2v, eff, what):
    on = selv == "on"
    v = verdict(on, eff, b) if selv in ("on", "off") else ("n/a" if selv == "n/a" else "unknown")
    out.append(dict(bench=b, component=comp, selector=selv, u2=u2v, f2_effect=None if eff is None else round(eff, 4), evidence=what, verdict=v))
for b in INT:
    s = sel[b]
    # LTO: F2 p4lto/p4stock (mcf, exchange2 only)
    add(b, "LTO", s["LTO"], U2[b]["LTO"], f2(b, "p4lto"), "p4lto/p4stock s0")
    # RU veto: F2 pFru/pFss ; veto ON helps iff ratio<1 ; decision 'off' (unroll allowed) is right iff ratio>1
    e = None if f2(b, "pFru") is None else f2(b, "pFru") / f2(b, "pFss")
    # verdict convention: 'on' selector for veto == benefit when ratio<1 ; map to generic: effect of ENABLING veto
    add(b, "RU_veto", s["RU_veto"], U2[b]["RU_veto"], e, "pFru/pFss (veto effect, F** vs F**ru)")
    add(b, "RU2_veto", s["RU2_veto"], U2[b]["RU_veto"], e, "pFru/pFss (veto effect, F** vs F**ru)")
    # PLC (v1 and v2): F2 same-object placement controls exist for xalancbmk (p6x_c3/p6x_def) and omnetpp (kAbc3/p4stock)
    if b == "523.xalancbmk_r": e = t[(b, "p6x_c3")][0] / t[(b, "p6x_def")][0]; w = "p6x_c3/p6x_def same objects"
    elif b == "520.omnetpp_r": e = f2(b, "kAbc3"); w = "kAbc3/p4stock (train-profile C3 on stock objects)"
    else: e = None; w = "none (U2/U1 delta is confounded with gate + -ffunction-sections)"
    for v in ("v1", "v2"): add(b, f"PLC_{v}", s["PLC_" + v + "_standalone"], U2[b]["PLC"], e, w)
    # CI: only exchange2 has an F2 control for the pattern (Slc = lop0+condinc on stock tune vs stock)
    e = f2(b, "p6_ex2_Slc_s1") if b == "548.exchange2_r" else None
    add(b, "CI", s["CI"], U2[b]["CI"], e, "Slc(lop0+condinc, stock tune)/stock" if e else "none (no isolated gate control)")
    add(b, "CI2", s["CI2"], U2[b]["CI"], e, "Slc(lop0+condinc, stock tune)/stock" if e else "none (no isolated gate control)")
# U2/U1 F2 (confounded) for context
ctx = {b: (None if b not in p9u2 else p9u2[b] / stock[b], f2(b, "pFru")) for b in INT}
with open(f"{H}/results/eval.tsv", "w") as o:
    w = csv.DictWriter(o, fieldnames=list(out[0]), delimiter="\t"); w.writeheader(); w.writerows(out)
    o.write("\n# F2 context (not a control): bench, U2/stock s0, U1(pFru)/stock s0\n")
    for b, (a, c) in ctx.items(): o.write(f"# {b}\t{a}\t{c}\n")
for r in out: print("\t".join(str(r[k]) for k in ("bench", "component", "selector", "u2", "f2_effect", "verdict")))
print("\ncontext U2/stock, U1/stock (F2 s0):")
for b, (a, c) in ctx.items(): print(b, None if a is None else round(a, 4), None if c is None else round(c, 4))

# cross-check: TEST-input ratios vs TRAIN exact icounts of the same exes (p9 state/val icount, [qemu-icount])
print("\ncross-check test vs train icount ratios [qemu-icount]: U2gfs/U1 (CI), LTO(p9U2lto|p9U2ltoL)/U1")
import os
def tr(l, b):
    f = f"{R}/p9-union/state/val/{l}/{b}.json"
    return json.load(open(f)).get("icount") if os.path.exists(f) else None
ch = json.load(open(f"{H}/results/characteristics.json"))
for b in INT:
    u1, u2 = tr("p9U1", b), tr("p9U2", b)   # p9U2 = placed U2 (same instructions as U2gfs by construction)
    tt = ch[b]["icount_test"]
    ci_test = None if not (tt["p9U2gfs"] and tt["p9U1"]) else tt["p9U2gfs"] / tt["p9U1"]
    print(b, "CI test %.4f train %s" % (ci_test, "-" if not (u1 and u2) else "%.4f" % (u2 / u1)))
for b, l in (("505.mcf_r", "p9U2lto"), ("541.leela_r", "p9U2ltoL")):
    tt = ch[b]["icount_test"]; print(b, l, "test lto/U1 %.4f" % (tt[l] / tt["p9U1"]), "train", "%.4f" % (tr(l, b) / tr("p9U1", b)), "| stock-LTO test/stock %.4f" % (tt["p7lto"] / tt["p7stock"]))

# ---- summary tallies
import collections
print("\nTALLY of F2 verdicts per rule (agree / DISAGREE / within noise / no F2 control / n/a)")
tal = collections.defaultdict(collections.Counter)
for r in out: tal[r["component"]][r["verdict"]] += 1
for k, v in tal.items(): print(k, dict(v))
print("\nselector vs U2 decision match (same on/off)")
for comp, key in (("LTO", "LTO"), ("CI", "CI"), ("CI2", "CI"), ("PLC_v1", "PLC"), ("PLC_v2", "PLC"), ("RU_veto", "RU_veto"), ("RU2_veto", "RU_veto")):
    rs = [r for r in out if r["component"] == comp and r["selector"] in ("on", "off") and r["u2"] in ("on", "off")]
    print(comp, "match", sum(r["selector"] == r["u2"] for r in rs), "of", len(rs), "differs:", [r["bench"].split(".")[1].split("_")[0] for r in rs if r["selector"] != r["u2"]])
# v3 vs U2 composite and F2 proxy rows
v3 = {}
for l in list(csv.reader(open(f"{H}/results/selector_recipe_v3.tsv"), delimiter="\t"))[1:]: v3[l[0]] = l[1:]
print("\nv3 composite vs U2 and nearest existing F2 row [firesim-megaboom-f2] (proxy only, see log)")
near = {"500.perlbench_r": ("pFru", f2("500.perlbench_r", "pFru")), "502.gcc_r": ("pFru", f2("502.gcc_r", "pFru")), "505.mcf_r": ("p9U2 (LTO+ru)", p9u2["505.mcf_r"] / stock["505.mcf_r"]),
        "520.omnetpp_r": ("p9U2 (adds gate)", p9u2["520.omnetpp_r"] / stock["520.omnetpp_r"]), "523.xalancbmk_r": ("p9U2 (adds ru+gate)", p9u2["523.xalancbmk_r"] / stock["523.xalancbmk_r"]),
        "525.x264_r": ("pFss", f2("525.x264_r", "pFss")), "531.deepsjeng_r": ("pFru (LTO unmeasured)", f2("531.deepsjeng_r", "pFru")), "541.leela_r": ("pFru (LTO unmeasured)", f2("541.leela_r", "pFru")),
        "548.exchange2_r": ("mean p6_ex2_Flopc_s0/s1 (F**+lop0+condinc)", (t[("548.exchange2_r", "p6_ex2_Flopc_s0")][0] + t[("548.exchange2_r", "p6_ex2_Flopc_s1")][0]) / 2 / stock["548.exchange2_r"]), "557.xz_r": ("pFru", f2("557.xz_r", "pFru"))}
g = 1.0
for b in INT:
    print(b, "v3:", v3[b], "| row:", near[b][0], round(near[b][1], 4)); g *= near[b][1]
print("v3 proxy geomean(10) = %.4f" % (g ** 0.1))
pred = {"525.x264_r": .98, "548.exchange2_r": .85, "557.xz_r": 1.00}   # p9 pre-registered U2 predictions (not measurements)
u2row = {b: (p9u2[b] / stock[b] if b in p9u2 else pred[b]) for b in INT}
print("U2 proxy geomean(10) = %.4f  (7 F2 rows + 3 p9 PRE-REGISTERED PREDICTIONS %s)" % (math.exp(sum(math.log(v) for v in u2row.values()) / 10), pred))
print("U1 (pFru) F2 geomean(10) = %.4f" % math.exp(sum(math.log(f2(b, "pFru")) for b in INT) / 10))

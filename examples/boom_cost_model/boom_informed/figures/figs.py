import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Polygon, FancyArrowPatch
import numpy as np
from common import *
from results import compute

plt.rcParams.update({"font.size": 20, "axes.titlesize": 24, "axes.labelsize": 22, "legend.fontsize": 18,
                     "xtick.labelsize": 18, "ytick.labelsize": 18, "font.family": "DejaVu Sans",
                     "svg.fonttype": "none", "axes.spines.top": False, "axes.spines.right": False})
V = compute()
H, E2 = V["H"], V["ex2"]

# ------------------------------------------------------------------ fig1 headline
def fig_headline():
    fig, ax = plt.subplots(figsize=(24, 9.5))
    series = [("A", "Anish's tuning", C["orange"]), ("F**", "megaboom tune", C["blue"]),
              ("F**ru", "megaboom tune, no variable-trip unrolling", C["green"]),
              ("Slc", "stock + lop0 + condinc (exchange2 only)", C["verm"]),
              ("F**lop+condinc", "megaboom tune + lop0 + condinc (exchange2 only)", C["pink"])]
    groups = INT10 + ["geomean"]; w = 0.16; used = set()
    for gi, b in enumerate(groups):
        d = V["geo"] if b == "geomean" else H[b]
        names = [n for n, _, _ in series if n in d and (b != "geomean" or n in ("A", "F**", "F**ru"))]
        # layout band (stock relinks)
        if b in V["layout"] and V["layout"][b]["n"] > 1:
            L = V["layout"][b]
            ax.add_patch(Rectangle((gi - .47, L["lo"]), .94, L["hi"] - L["lo"], color="#d0d0d0", zorder=0,
                                   label="stock at other link orders" if "band" not in used else None)); used.add("band")
        off0 = -(len(names) - 1) / 2 * w
        for k, n in enumerate(names):
            col = [c for nn, _, c in series if nn == n][0]; lab = [l for nn, l, _ in series if nn == n][0]
            v = d[n]
            ax.bar(gi + off0 + k * w, v - 1, w * .92, bottom=1, color=col, edgecolor="k", lw=1,
                   label=lab if n not in used else None, zorder=3); used.add(n)
            if b == "geomean" or (b == "548.exchange2_r"):
                ax.text(gi + off0 + k * w, (v + .006) if v > 1 else v - .006, f"{v:.3f}", ha="center",
                        va="bottom" if v > 1 else "top", fontsize=13, rotation=90, zorder=5)
            elif v > 1.07 or v < .92:
                ax.text(gi + off0 + k * w, v + (.004 if v > 1 else -.004), f"{v:.2f}", ha="center",
                        va="bottom" if v > 1 else "top", fontsize=13, rotation=90, zorder=5)
        if b == "523.xalancbmk_r":  # A, same-seed paired ratios as diamonds
            k = names.index("A")
            ys = [x for x in V["xal_AS"].values() if x]
            ax.plot([gi + off0 + k * w] * len(ys), ys, "kD", ms=9, mfc="white", zorder=6,
                    label="xalancbmk: Anish vs stock, same link order")
            ax.vlines(gi + off0 + k * w, min(ys), max(ys), color="k", lw=2, zorder=6)
    ax.axhline(1, color="k", lw=1.5, zorder=2)
    ax.set_xticks(range(len(groups))); ax.set_xticklabels([SHORT.get(g, g) for g in groups], rotation=25, ha="right")
    ax.set_ylim(0.80, 1.22); ax.set_ylabel("run time / stock   (lower is faster)")
    ax.set_title("Run time vs stock GCC, SPEC integer", fontsize=26)
    ax.legend(loc="upper left", ncol=2, frameon=True, fontsize=15)
    fig.tight_layout(); save_fig(fig, "fig1_headline_fpga"); plt.close(fig)

# ------------------------------------------------------------------ fig2 exchange2 seeds
def fig_ex2():
    fig, ax = plt.subplots(figsize=(18, 9))
    names = list(E2.keys()); cols = [C["orange"], C["blue"], C["sky"], C["yellow"], C["verm"], C["pink"]]
    mk = {0: "o", 1: "s", 2: "^"}
    for i, n in enumerate(names):
        d = E2[n]; mean = np.mean(list(d.values()))
        ax.bar(i, mean - 1, .62, bottom=1, color=cols[i], edgecolor="k", lw=1.2, zorder=2)
        for s, v in d.items():
            ax.plot(i + (s - 1) * .17, v, mk[s], color="k", mfc="white", ms=13, mew=2, zorder=5)
            ax.text(i + (s - 1) * .17, v - .007, f"{v:.3f}", ha="center", va="top", fontsize=13, rotation=90, zorder=6)
    ax.plot([], [], "ko", mfc="w", ms=12, label="link-order seed 0"); ax.plot([], [], "ks", mfc="w", ms=12, label="seed 1")
    ax.plot([], [], "k^", mfc="w", ms=12, label="seed 2"); ax.axhline(1, color="k")
    PLAIN = {"A (Anish)": "Anish's\ntuning", "F**": "megaboom\ntune", "F**lop": "megaboom tune\n+ lop0", "Slt (lop0 + tree-loop-if-convert)": "existing flags only\n(lop0 + if-convert)",
             "Slc (lop0 + condinc)": "lop0 + condinc\n(ours)", "F**lop+condinc": "megaboom tune\n+ lop0 + condinc"}
    ax.set_xticks(range(len(names))); ax.set_xticklabels([PLAIN.get(n, n) for n in names], fontsize=17)
    ax.set_ylim(.78, 1.0); ax.set_ylabel("run time / stock")
    ax.set_title("exchange2 at three link orders", fontsize=26)
    ax.legend(loc="lower left", fontsize=16)
    fig.tight_layout(); save_fig(fig, "fig2_exchange2_seeds"); plt.close(fig)

# ------------------------------------------------------------------ fig3 mechanism diagram (colour + B/W)
def fig_mech(bw):
    fig, ax = plt.subplots(figsize=(18, 6)); ax.set_xlim(0, 120); ax.set_ylim(22, 64); ax.axis("off")
    ex_c = "white" if bw else "#cfe8f6"; new_c = "white" if bw else "#fbd9c4"; k = "k"
    def box(x, y, w, h, txt, lw=2, fc="white", fs=20, bold=False):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.2,rounding_size=0.8", fc=fc, ec=k, lw=lw))
        ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=fs, weight="bold" if bold else None)
    ax.text(60, 62, "Why exchange2 gets faster", ha="center", fontsize=28, weight="bold")
    for x, t, fc, lw in [(2, "Stock GCC", "white", 2), (42, "Existing GCC flag", ex_c, 2), (82, "New: condinc", new_c, 4)]:
        box(x, 46, 36, 7, t, fc=fc, bold=True, lw=lw)
        ax.add_patch(FancyArrowPatch((x + 18, 46), (x + 18, 41), arrowstyle="-|>", mutation_scale=22, lw=2, color=k))
    box(2, 26, 36, 14, "branches mispredict\n51.5 per 1k insns")
    box(42, 26, 36, 14, "removes dead work\n32% of the gain")
    box(82, 26, 36, 14, "no branch\n8.6 per 1k insns\n68% of the gain", lw=4)
    fig.tight_layout(); save_fig(fig, "fig3_mechanism_bw" if bw else "fig3_mechanism"); plt.close(fig)

# ------------------------------------------------------------------ fig4 why Anish tuning
def fig_why():
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(26, 10), gridspec_kw={"width_ratios": [1.5, 1]})
    vals = [H[b]["A"] for b in INT10]; order = np.argsort(vals)
    bs = [INT10[i] for i in order]; vs = [vals[i] for i in order]
    a1.barh(range(len(bs)), [v - 1 for v in vs], left=1, color=[C["blue"] if v < 1 else C["verm"] for v in vs], edgecolor="k")
    mech = {"548.exchange2_r": "unrolling: fewer mispredicts", "541.leela_r": "slow divides, unrolling, peel limit",
            "525.x264_r": "peel limit", "523.xalancbmk_r": "I-cache misses, layout noise"}
    for i, (b, v) in enumerate(zip(bs, vs)):
        a1.text(max(v, 1) + .004 if v > 1 else 1.004, i, f"{v:.3f}  " + mech.get(b, ""), va="center", fontsize=15)
    a1.set_yticks(range(len(bs))); a1.set_yticklabels([SHORT[b] for b in bs]); a1.axvline(1, color="k")
    a1.set_xlim(.9, 1.42); a1.set_xlabel("run time / stock"); a1.set_title("Anish's tuning vs stock", fontsize=26)
    s = V["leela_shares"]; items = [("slow divides", s["divider"]), ("unrolling everywhere", s["unroll"]), ("peel limit", s["peel"]),
                                     ("register-pressure flag", s["iralp"]), ("branch cost 12", s["bc12"]), ("other tuning", s["tune"])]
    cols = [C["verm"], C["orange"], C["yellow"], C["sky"], C["grey"], C["grey"]]
    a2.barh(range(len(items))[::-1], [v for _, v in items], color=cols, edgecolor="k")
    for i, (n, v) in zip(range(len(items))[::-1], items): a2.text(v + (1 if v > 0 else -1), i, f"{v:+.1f}%", va="center", ha="left" if v > 0 else "right", fontsize=17)
    a2.set_yticks(range(len(items))[::-1]); a2.set_yticklabels([n for n, _ in items]); a2.axvline(0, color="k"); a2.set_xlim(-15, 62)
    a2.set_xlabel("share of the slowdown (%)")
    a2.set_title("Why leela slows down", fontsize=26)
    fig.tight_layout(); save_fig(fig, "fig4_why_A_hurts"); plt.close(fig)

# ------------------------------------------------------------------ fig5 train vs ref
def fig_ref():
    fig, ax = plt.subplots(figsize=(15, 8.5)); e = "548.exchange2_r"
    bars = [("A / stock\ntrain input", V["ex2_train_AS"], C["blue"]), ("A / stock\nref input", V["ex2_ref_AS"], C["orange"]),
            ("Anish's\nref input", V["anish"]["ratio"], C["grey"])]
    for i, (n, v, c) in enumerate(bars):
        ax.bar(i, v - 1, .6, bottom=1, color=c, edgecolor="k", lw=1.5)
        ax.text(i, v - .003, f"{v:.3f}\n({(v-1)*100:+.1f}%)", ha="center", va="top", fontsize=19)
    ax.axhline(1, color="k"); ax.set_xticks(range(3)); ax.set_xticklabels([b[0] for b in bars], fontsize=16)
    ax.set_ylim(.88, 1.01); ax.set_ylabel("run time / stock")
    ax.set_title("exchange2: train vs ref", fontsize=26)
    fig.tight_layout(); save_fig(fig, "fig5_train_vs_ref"); plt.close(fig)

# ------------------------------------------------------------------ fig6 trust
def fig_trust():
    fig, ax = plt.subplots(1, 3, figsize=(30, 9.5), gridspec_kw={"width_ratios": [1.1, 1.1, .9]})
    a = ax[0]; rows = V["calib"]
    for r in rows:
        hl = r["bench"] in ("x264", "mcf")
        a.plot(r["f2"], r["tool"], "o", ms=12 if hl else 9, color=C["verm"] if r["bench"] == "x264" else (C["blue"] if r["bench"] == "mcf" else "#555"), mec="k", alpha=.9)
    lo, hi = .9, 1.2; a.plot([lo, hi], [lo, hi], "k-", lw=1.5); a.fill_between([lo, hi], [lo * .977, hi * .977], [lo * 1.034, hi * 1.034], color="#ddd", zorder=0)
    a.plot([], [], "o", color=C["verm"], mec="k", label="x264 (reads high)"); a.plot([], [], "o", color=C["blue"], mec="k", label="mcf (wrong)")
    a.plot([], [], "o", color="#555", label="other"); a.legend(loc="upper left", fontsize=15)
    a.set_xlabel("FPGA run time / stock"); a.set_ylabel("simulation estimate")
    a.set_title(f"Simulation vs FPGA (error {V['calib_rms']*100:.1f}%)", fontsize=24)
    b = ax[1]; ys = list(V["layout"].items()); xt = []
    for i, (bn, L) in enumerate(ys):
        b.plot([i] * len(L["ratios"]), L["ratios"], "ko", mfc="w", ms=12, mew=2); b.vlines(i, L["lo"], L["hi"], color="k", lw=3)
        b.text(i + .12, L["hi"], f"{L['spread']*100:.1f}%", fontsize=15, va="bottom"); xt.append(SHORT[bn])
    xi = [n for n, _ in ys].index("523.xalancbmk_r"); aa = [v for v in V["xal_AS"].values() if v]
    b.plot([xi + .25] * len(aa), aa, "D", color=C["orange"], mec="k", ms=11, label="xalancbmk: Anish vs stock")
    b.plot([xi + .35], [V["xal_A1_vs_stock0"]], "*", color=C["verm"], mec="k", ms=20, label="worst case (+15%)")
    b.axhline(1, color="#888"); b.set_xticks(range(len(ys))); b.set_xticklabels(xt, rotation=20); b.set_ylim(.96,1.19); b.legend(fontsize=14, loc="upper left")
    b.set_ylabel("stock run time at another link order / original"); b.set_title("Link-order noise on stock", fontsize=24)
    c = ax[2]; c.axis("off")
    ctl = [r for r in V["p7_controls"] if r.get("status") == "PASS"]; p7c = float(ctl[0]["real_s"]) if ctl else None
    txt = "Results we took back\n\n  - branch cost 12 speedup\n  - invariant-div win on xalancbmk\n     (it was layout)\n  - unrolling loss on mcf\n     (it was layout)\n  - 'unroll veto' is not new\n     (same as -fno-unroll-loops)"
    c.text(0, .95, txt, va="top", fontsize=24, family="DejaVu Sans Mono" if False else None)
    fig.tight_layout(); save_fig(fig, "fig6_methodology_trust"); plt.close(fig)

# ------------------------------------------------------------------ fig8 sweep
def fig_sweep():
    sw = V["sweep"]; fig, ax = plt.subplots(figsize=(26, 9)); x = np.arange(len(sw)); done = 0; vals = []
    for i, r in enumerate(sw):
        t, src, ratio = r["cfg"]["p7F"]
        if ratio is None:
            ax.bar(i, .02, .6, bottom=1, color="white", edgecolor="#777", hatch="///"); continue
        meas = "measured" in src
        ax.bar(i, ratio - 1, .6, bottom=1, color=C["blue"] if meas else C["sky"], edgecolor="k", lw=1.2,
               hatch="" if meas else "..")
        ax.text(i, ratio + (.003 if ratio > 1 else -.003), f"{ratio:.3f}", rotation=90, ha="center", va="bottom" if ratio > 1 else "top", fontsize=13)
        vals.append(ratio); done += meas
    ax.axhline(1, color="k"); ax.set_xticks(x); ax.set_xticklabels([r["bench"].split(".")[1].replace("_r", "") for r in sw], rotation=55, ha="right", fontsize=15)
    ax.axvline(9.5, color="#888", ls="--"); ax.set_ylim(.9, 1.1); ax.set_ylabel("F** time / stock GCC 15.1")
    nm = sum(1 for r in sw if r["cfg"]["p7F"][2] and "measured" in r["cfg"]["p7F"][1])
    ax.set_title("All SPEC rate benchmarks: megaboom tune vs stock", fontsize=26)
    ax.plot([], [], "s", color=C["blue"], mec="k", label="new run"); ax.plot([], [], "s", color=C["sky"], mec="k", label="earlier run, same binary")
    ax.plot([], [], "s", color="white", mec="#777", label="not run yet"); ax.legend(fontsize=16, loc="upper right")
    ax.text(4.5, 1.085, "integer", ha="center", fontsize=20); ax.text(16, 1.085, "floating point", ha="center", fontsize=20)
    fig.tight_layout(); save_fig(fig, "fig8_full_spec_sweep"); plt.close(fig)

# ------------------------------------------------------------------ fig9 combination
def fig_combo():
    fig, ax = plt.subplots(1, 3, figsize=(26, 8.5))
    a = ax[0]; d = V["leela_div"]
    a.bar(range(len(d)), [d[s]["bothp_prog"] - 1 for s in d], .6, bottom=1, color=C["blue"], edgecolor="k")
    for i, s in enumerate(d): a.text(i, d[s]["bothp_prog"] - .0004, f"{d[s]['bothp_prog']:.4f}", ha="center", va="top", fontsize=16)
    a.set_xticks(range(len(d))); a.set_xticklabels([f"seed {s}" for s in d]); a.axhline(1, color="k"); a.set_ylim(.985, 1.003)
    a.set_title("leela divides:\nprogram + hardware vs program only", fontsize=24)
    b = ax[1]; bd = V["ex2_fdo_vs_both"]
    b.bar(range(len(bd)), [v - 1 for v in bd.values()], .6, bottom=1, color=C["orange"], edgecolor="k")
    for i, v in enumerate(bd.values()): b.text(i, v - .0006, f"{v:.3f}", ha="center", va="top", fontsize=16)
    b.set_xticks(range(len(bd))); b.set_xticklabels([f"stock pad\n{k}" if k else "seed 0" for k in bd]); b.axhline(1, color="k"); b.set_ylim(.975, 1.008)
    b.set_title("exchange2 unrolling:\nGCC FDO vs per-loop rule", fontsize=24)
    c = ax[2]; dj = V["dj"]; vs = [("P\n(program)", dj["P_rev"], C["green"]), ("HP\n(prog+hw)", dj["HP_rev"], C["blue"])]
    c.bar(range(2), [v - 1 for _, v, _ in vs], .6, bottom=1, color=[x[2] for x in vs], edgecolor="k")
    for i, (_, v, _) in enumerate(vs): c.text(i, v - .0008, f"{v:.4f}", ha="center", va="top", fontsize=16)
    c.set_xticks(range(2)); c.set_xticklabels([x[0] for x in vs]); c.axhline(1, color="k"); c.set_ylim(.975, 1.006)
    c.set_title("deepsjeng branches:\nprogram + hardware vs program only", fontsize=24)
    for x in ax: x.set_ylabel("run time ratio")
    fig.tight_layout(); save_fig(fig, "fig9_phase3_combination"); plt.close(fig)

if __name__ == "__main__":
    for fn in (fig_headline, fig_ex2, lambda: fig_mech(False), lambda: fig_mech(True), fig_why, fig_ref, fig_trust, fig_sweep, fig_combo):
        fn()
    print("figs ok")

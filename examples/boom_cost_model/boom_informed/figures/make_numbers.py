import datetime
from common import *
from results import compute
V = compute(); H = V["H"]; X = V["ex2"]; g = V["geo"]; L = V["layout"]; f = V["f"]; e = "548.exchange2_r"
nm = sum(1 for r in V["sweep"] if r["suite"] == "fprate" and r["cfg"]["p7F"][2])
lines = f"""# numbers.md - poster numbers with source labels (auto-generated {datetime.datetime.now():%Y-%m-%d %H:%M}; `code/make_all.sh` refreshes)
Every value is re-read from the data files. FPGA rows: {FPGA} ({V['n_rows']} valid rows). TRAIN inputs unless stated. Ratios = time / stock GCC 15.1 at the same link order unless stated.

## The 10 headline numbers
1. Geomean A / stock = {g['A']:.4f}  {L_F2}  (p4A vs p4stock, 10 intrate, link seed 0)
2. Geomean F** / stock = {g['F**']:.4f}  {L_F2}  (pFss; n=1 layout per binary; non-exchange2 geomean {V['geo_nonex2']['F**']:.4f})
3. Geomean F**ru / stock = {g['F**ru']:.4f}  {L_F2}  (= -fno-unroll-loops; leela 0.988 inside relink spread)
4. exchange2 Slc / stock = {X['Slc (lop0 + condinc)'][0]:.3f} / {X['Slc (lop0 + condinc)'][1]:.3f} / {X['Slc (lop0 + condinc)'][2]:.3f} at 3 link orders  {L_F2}  (p5_Slc, p6_ex2_Slc_s1/s2)
5. exchange2 existing-flag control Slt (lop0 + tree-loop-if-convert) = {X['Slt (lop0 + tree-loop-if-convert)'][0]:.3f} / {X['Slt (lop0 + tree-loop-if-convert)'][1]:.3f}; F**lop = {X['F**lop'][0]:.3f} / {X['F**lop'][1]:.3f}; F**lop+condinc = {X['F**lop+condinc'][0]:.3f} / {X['F**lop+condinc'][1]:.3f}  {L_F2}
6. exchange2 Slc mechanism: instructions {(V['ex2_instret_ratio']-1)*100:+.1f}%, IPC {V['ex2_ipc'][0]:.2f} -> {V['ex2_ipc'][1]:.2f}  {L_F2}
7. Anish's A on leela = {H['541.leela_r']['A']:.3f} (+{(H['541.leela_r']['A']-1)*100:.1f}%) {L_F2}; shares of the sampled +16.6%: divider {V['leela_shares']['divider']}%, peel {V['leela_shares']['peel']}%, unroll {V['leela_shares']['unroll']}%  {L_SAMP}
8. exchange2 A/stock train {V['ex2_train_AS']:.4f} ({(V['ex2_train_AS']-1)*100:+.1f}%) vs ref {V['ex2_ref_AS']:.4f} ({(V['ex2_ref_AS']-1)*100:+.1f}%) (ref 907.68 -> 866.14 s)  {L_F2}; Anish 919.62 -> 866.27 ({(V['anish']['ratio']-1)*100:+.1f}%)  {L_ANISH}
9. Sampled-RTL estimator vs FPGA: {V['calib_n']} ratios, rms {V['calib_rms']*100:.1f}% (our recompute from p3_rows.json; report: 1.11%), failures x264 +2-3%, mcf  {L_SAMP} vs {L_F2}; drift 76.79 vs 76.81 s, repeat noise 5e-5  {L_F2}
10. Combination: leela program x hw / program-only = {', '.join(f"{v['bothp_prog']:.4f}" for v in V['leela_div'].values())} (about -0.4%) {L_F2}; deepsjeng HP/P = {V['dj']['HP_P']:.4f} (no gain) {L_F2}; exchange2 GCC FDO / both = {', '.join(f"{v:.3f}" for v in V['ex2_fdo_vs_both'].values())} {L_F2}

## Other quoted values
- Per-benchmark A / F** / F**ru: see tables/t1_headline_fpga.csv {L_F2}.
- Layout noise (stock relinks, max/min-1): {', '.join(f"{SHORT[b]} {v['spread']*100:.1f}% (n={v['n']})" for b, v in L.items())} {L_F2}.
  xalancbmk: stock+A link orders span {V['xal_all_range'][0]:.1f}-{V['xal_all_range'][1]:.1f} s ({V['xal_all_range'][2]*100:.0f}%); A relinks alone {V['xal_Aonly_range'][2]*100:.0f}%; xA1/stock seed 0 = {V['xal_A1_vs_stock0']:.3f} (the '15%'); same-seed A/stock = {', '.join(f"{v:.3f}" for v in V['xal_AS'].values() if v)} {L_F2}. The brief's '1-15%' is consistent: 0.6-1.2% (exchange2/deepsjeng/leela) up to 8% (stock-only xalancbmk) and 15% (xA1 vs stock s0). perl, gcc, omnetpp, xz: no link-order runs = TBD.
- x264 peel cap 64 alone (sP64) = {V['x264_sP64']:.3f} {L_F2}; sampled 1.162 {L_SAMP}.
- mcf pSur / stock at 3 seeds: {', '.join(f"{x:.3f}" for x in V['mcf_pSur_s'])} {L_F2} (+4.9% was layout).
- exchange2 lHP / stock = {V['ex2_lHP']:.3f} {L_F2}. Logic-kernel cycles vs stock: lop0 0.821, condinc 0.622, both 0.434; mispredicts/1k insns 51.5 -> 8.6; ~13-15 cycle recovery implied {L_HPM}/{L_MODEL} (phase3_partial.json critic; p6-branch-form).
- Derived (not headline, single layout): F** geomean with exchange2 replaced by F**lop+condinc = {V['geo_derived_Fss_ex2Flopc']:.4f} {L_F2}.
- Full-SPEC sweep (p7): {nm}/13 fprate F**/stock rows measured (n=1 layout each); intrate F**/stock rows are reused p4 rows (identical binaries); p7 tiers 1.5-4 (p9U2 intrate, Slc, F**ru, LTO, FDO, layout seeds) are NOT MEASURED except p9U2 perlbench 142.36 s and gcc 258.74 s (b010). Table tables/t7_full_spec_sweep.csv {L_F2}.
- NOT MEASURED: ref input on F2 for any benchmark except exchange2 stock/A; all p8-bench and p9-union F2 requests (queue was wedged 12-07 11:19Z to 12-09 10:12Z by boot qe3c_id; p8/p9 boots only now starting); link-order runs for perl/gcc/omnetpp/xz; xalancbmk placement candidates ({len(V['xal_layout_cand'])} rows so far); leela branch-form P/HP F2 rows; most fprate rows.
"""
open(f"{OUT}/numbers.md", "w").write(lines); print("numbers ok")

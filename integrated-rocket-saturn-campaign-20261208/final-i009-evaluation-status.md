# Frozen i009 versus stock GCC evaluation — status

This is an **incomplete interim evaluation**, not a final claim. The benchmark suite and model remain fixed to `rocket-saturn-diverse-22-v2` and i009.

- Integrated profile: `rocket-saturn-integrated-memory-joint-entry16-load2-store0-v1`, SHA-256 `89fbe0839ca8722ea41abe1524209bfc777440f19428534879d8f4c7342da6b2`.
- Stock compiler: external unmodified stock GCC, SHA-256 `e46d71073c10417353a0718b8ff6bfadb818757b887da2622d353926a26700b0c`.
- Integrated compiler: GCC 15.1.0 Integrated V2 build; xgcc SHA-256 `b5a44a6b3867c17e7b431dfa5456302e09cd5eb01baab4355854112d820d4022`; cc1 SHA-256 `3e058da2e2c7b2dd48220212e7364424cdfbe260342d4e8f6fee417c99929`.
- Shared target: FireSim worker `i-06397d31ea48ce801`, AGFI `agfi-012e92467d7d2149a`, Saturn driver SHA-256 `5d3353ea8e6bf2891555da3d7b29122b1143a2e3d8c61a2a55741f1fd0bc94bd`, VLEN 256, DLEN 128.
- Matched common flags: `-march=rv64gcv_zvbb_zvl256b -mabi=lp64d -mrvv-vector-bits=scalable -O3 -ffast-math -fno-lto`.

The fixed 22-case CSV contains 17 accepted case-level matched stock/i009 pairs, four cases without valid i009 hardware timings (FP division, FP multiply-add, and two FP reductions), and one correctness exclusion (TSVC s122). Each included case currently has only one balanced role pair. The accepted results passed the campaign's correctness checks and target pre/post known-work scale gates; the absolute `rdcycle` values have not been independently cross-validated against another clock. Repeated balanced samples remain outstanding.

Using a ±1% neutral band, the 17 measured cases comprise 10 improved, 6 neutral, and 1 regressed. The one regression is TSVC s000 at 0.981×. The six neutral cases are direct strided store, TSVC s112, TSVC s31111, and the contiguous, indexed, and segmented memory cases. TSVC s122 is excluded because stock GCC had 8 full-array oracle mismatches (actual FNV `74821b36f5440249`, expected `b0d10c9641df0f09`); integrated passed, so there is no matched correctness result.

Among the measured families, geometric-mean speedups are: integer DIV/REM 2.069×, strided memory 1.932×, portable TSVC 1.395×, and contiguous/indexed/segmented memory 1.001×. Floating-point and reductions are not evaluated. The family-balanced geometric mean across the four currently measured families is 1.537×; the raw 17-case geometric mean is 1.589×. These are interim summaries because four cases are missing, s122 is excluded, every included case has one sample, and cycle semantics remain independently unvalidated.

The missing workload retry was staged with the same i009 compiler/profile and benchmark contract. It did not reach image setup: worker preflight rejected the run at 1.65 GB free against the existing 3.0 GiB admission requirement. The existing `saturn_space.py` cleanup verifier is SPEC-specific; the repository coordination record explicitly says not to apply it blindly to generic-C stages. No cleanup guard was bypassed and no worker files were removed. A reviewed generic-C exact-image cleanup path or equivalent authorized free-space restoration is required before this worker can admit another image. The failed first floating attempt remains invalid and is not counted.

Artifacts:

- `performance-results.csv` — all 22 rows, including missing and excluded cases.
- `final-i009-speedups.png` — 1.0× stock reference line; N/A bars are left unmeasured/excluded.
- `scripts/finalize_i009_evaluation.py` — deterministic summary generator using accepted i009 result JSON only.

The CSV and chart are regenerated with:

```sh
python3 integrated-rocket-saturn-campaign-20261208/scripts/finalize_i009_evaluation.py
```

# Rocket + Saturn integrated auto-vectorization campaign

This is the frozen final evaluation campaign. Iteration 009 is the sole proposed model in the results. No further CHIA optimization or SPEC execution was part of the closeout.

## Final result

- Fixed suite: 22 configurations, 21 valid stock/i009 pairs, 1 correctness exclusion (TSVC s122).
- Per valid case: one paired FireSim observation; no repeated-sample confidence estimates.
- Family-balanced geometric mean: 1.332x; case-weighted geometric mean: 1.454x.
- Improved: 10; neutral within ±1%: 10; regressed: 1.
- FP/reduction families are neutral; regression is TSVC s000 at 0.981x.
- No SPEC execution-cycle claims are included.

Authoritative details are in [final-i009-evaluation-status.md](final-i009-evaluation-status.md), the 22-row [performance-results.csv](performance-results.csv), and [final-i009-speedups.png](final-i009-speedups.png). The CSV includes the excluded s122 row and correctness status. Regenerate the summary and chart from checked-in evidence with:

```sh
python3 scripts/finalize_i009_evaluation.py
```

## Frozen model

The selected profile is [integrated-memory-joint-entry16-load2-store0-v1.json](profiles/integrated-memory-joint-entry16-load2-store0-v1.json), SHA-256 `89fbe0839ca8722ea41abe1524209bfc777440f19428534879d8f4c7342da6b2`. It retains `int_div_element=4`, direct-strided entry 16, load request 2, store request 0, and the selected contiguous beat-service values. See the profile for all coefficients and the final report for compiler/profile/hardware identity. The flattened GCC patch is [i009-cumulative.patch](../examples/rocket_cost_model/candidates/saturn-comprehensive-v2/i009-cumulative.patch).

## Fixed benchmark suite and reproduction

[benchmark-suite-v1.json](benchmark-suite-v1.json) defines the 22 cases and family handling. Ordinary-C sources, correctness oracles and packaging/runner infrastructure are under [generic_c_lane_v1](../examples/rocket_cost_model/microbench/generic_c_lane_v1/). The campaign used matched ISA/ABI/optimization flags, identical inputs, the same accepted target configuration and correctness checks before cycles were admitted. Timing excludes Linux boot and staging overhead. Exact flags, profile SHA, compiler binary hashes, target AGFI/driver and measurement coverage are in the final report.

Local compilation/correctness setup and authorized FireSim requirements are in [SATURN_REPRODUCTION_GUIDE.md](../examples/rocket_cost_model/SATURN_REPRODUCTION_GUIDE.md). Private manager and worker settings are deliberately not reproduced here.

## Iteration evidence

Records for iterations 001–009, 011, 012 and 014 are preserved in [iterations/](iterations/). 010 and 013 have no campaign directories; their identities are not fabricated. Records distinguish proposals, local screens and target evaluations. Iteration 005 is an experimental manual negative control, not the winner. Later exploratory profiles are not combined with final i009 measurements. Historical compiler-only and failed experiments are evidence, not performance results.

Bounded target cycle validation is documented in [cycle-counter-validation.md](cycle-counter-validation.md). It uses source-grounded Rocket `rdcycle` semantics and target known-work scaling gates; no independent clock cross-calibration is available. The s122 stock correctness failure and unresolved diagnosis are in the final status report.

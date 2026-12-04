# Direct-strided entry-cost pilot: two-worker result

This is an exploratory target-cycle result for the exact `direct-strided-entry16-eval-v1` contract. It does not authorize coefficient promotion or an application speedup claim.

## Experimental identity

- Target: `FireSimREFV256D128RocketConfig`, VLEN=256, DLEN=128; both workers used accepted AGFI `agfi-012e92467d7d2149a` and driver SHA-256 `5d3353ea…bc94bd`.
- Same source, compiler, cost patch, flags, inputs, and exact three ELFs on two independent boots. Parent entry=0, entry8=8, entry16=16; issue=0 and request=1 fixed.
- Correctness passed all six cases for each role on each worker; 30 measurement rows per role per worker; clean guest shutdown and idle postflight on both.
- Counter scale checks passed 1x/2x/4x on both workers. This is a necessary sanity check, not proof of full `rdcycle` semantics or vector/memory completion behavior.
- Per-call values below are medians pooled from ten raw samples across two boots. Raw cycles are primary. Control-subtracted cycles are diagnostic only.

## Results

| Kernel | Parent raw cycles/call | Entry 8 | Δ vs parent | Entry 16 | Δ vs parent |
|---|---:|---:|---:|---:|---:|
| `direct_store_n24` | 95.176 | 95.164 (-0.01%) | 95.188 (+0.01%) |
| `direct_store_n32` | 120.082 | 119.742 (-0.28%) | 120.680 (+0.50%) |
| `direct_store_n48` | 854.930 | 858.727 (+0.44%) | 860.516 (+0.65%) |
| `rw176_n24` | 215.895 | 164.141 (-23.97%) | 164.141 (-23.97%) |
| `rw176_n32` | 268.645 | 279.508 (+4.04%) | 213.133 (-20.66%) |
| `rw176_n48` | 384.828 | 395.609 (+2.80%) | 309.227 (-19.65%) |

Code generation predicts the split: at stride 176, parent is vector for N=24/32/48, entry8 is scalar only at N=24, and entry16 is scalar at all three sizes. All direct-store negative controls remain scalar for all profiles and stay within about 0.7% of parent.

The target-cycle direction repeats across both boots: entry8’s scalar N=24 case is faster, but entry8’s vector N=32/48 cases are slightly slower; entry16’s scalar N=32/48 cases are faster than the parent by about 20%. This supports the local decision boundary as a candidate for follow-up; it does not show that entry16 is globally optimal. The test covers one stride, tiny fixed trip counts, hot-cache microkernels, and fixed parent→entry8→entry16 profile order. The contract explicitly keeps `hardware_cycle_semantics_verified=false` and `performance_claim_allowed=false`.

The `stock` role aliases parent byte-for-byte; this is not an original-stock-GCC comparison. No NAB/MCF or SPEC application performance result follows from this kernel result.

## Reproducibility and limitations

- Machine-readable results and exact identities: [`direct-strided-entry16-two-worker-results-20261204.json`](direct-strided-entry16-two-worker-results-20261204.json).
- Contract: [`direct-strided-entry16-eval-v1.json`](../../microbench/generic_c_lane_v1/direct-strided-entry16-eval-v1.json).
- Local correctness/codegen validation: [`direct-strided-entry16-eval-v1-local-validation-20261204.json`](direct-strided-entry16-eval-v1-local-validation-20261204.json).
- Raw private evidence archives, each verified against its SHA-256 manifest, are retained outside Git under `/scratch/trazzaque/Corey/direct-strided-entry16-eval-v1-worker1-sample000/` and `...worker2-sample001/`.
- Worker1 final idle receipt: `9a1d3485…24fa04`, 3,893,694,464 bytes free. Worker2: `21b42e6a…6948b`, 7,732,322,304 bytes free. Both receipts confirm idle and no reservation.
- Worker1’s stage-local no-op receipt was absent; a bracketed host-init audit records no work, make-q exit 0, and unchanged protected hashes. Worker2’s stage-local no-op receipt passed. This distinction is preserved in the JSON.

## Next experiment

Keep entry16 as an unpromoted candidate. CHIA should explain how these results update its previous prediction. Next use at least one held-out trip count and stride/access-distance, include a reversed role order, and independently qualify counter/completion semantics. Continue application-level candidate preparation in parallel; do not infer application benefit from this microkernel.

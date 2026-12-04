# Direct-strided entry-cost holdout: target result

This is a completed exploratory sample, not a performance claim. Worker2 completed one fresh guest boot, all three role executions, all four output oracles, clean shutdown, and idle postflight. Five within-boot trials used 128 calls per trial. The raw `rdcycle` interval is primary; subtracting an empty control is shown only as a diagnostic. Counter semantics are not yet certified and this sample has no independent-boot replication.

Worker1 ran a separately staged sample, completed the benchmark roles, then panicked during guest shutdown. Its evidence is preserved separately and contributes no timing sample. The failure must not be averaged with worker2 or treated as a workload failure.

## Raw target cycles per call: median (min–max)

| Kernel | Scalar | Parent/stock alias | Entry=8 |
|---|---:|---:|---:|
| rw176_n24 | 164.141 (164.133–164.227) | 215.727 (211.664–249.977) | 164.141 (164.133–165.547) |
| rw176_n48 | 309.133 (309.133–310.945) | 384.883 (384.789–389.438) | 395.578 (394.906–434.062) |
| direct_store_n24 | 95.211 (95.133–101.328) | 95.234 (95.156–100.352) | 95.211 (95.133–100.609) |
| direct_store_n48 | 859.586 (853.148–866.594) | 848.766 (840.141–870.094) | 855.203 (852.289–873.539) |

## Interpretation

- `rw176_n24`: entry=8 scalarizes this case and matches the scalar control (164.141 raw cycles/call); it is 23.9% lower than the parent vector implementation (215.727). This is consistent with the compiler sensitivity prediction for the N=24 boundary, but remains a one-boot result.
- `rw176_n48`: entry=8 remains vectorized and is 2.8% slower than the parent (395.578 vs 384.883). The scalar version is faster than both vector versions (309.133). Thus the coefficient does not generalize to the longer trip count and should not be treated as globally beneficial.
- `direct_store_n24` is effectively unchanged. `direct_store_n48` entry=8 is 0.8% slower than parent, a difference too small for interpretation from this sample.
- The stock alias is byte-identical to parent and was not separately executed. These results distinguish behavior from scalar and parent; they do not show an improvement over original stock GCC.
- Control-subtracted medians/ranges are included in the JSON for diagnostics. Do not use those to convert target cycles into GCC cost units.

## Provenance and preserved evidence

- Image: `636d7a86c617a96d7fc3043c71f5834a73e3ba3aac9dc0632d0be09fef70956e`; worker label: `worker2`; whole-boot simulation cycles: `4189958852` (context only).
- Plan SHA-256: `faae39a761c93c516e92efdc0722e0d3eeb8bdfac0db923c8f95fa5d756be091`; workload descriptor SHA-256: `04a784f248febf7225729186ae299ce10ada97eea1eb43757583b1436da3c4d9`.
- Cycle summary SHA-256: `52b11f4de8122a8f01ee7e188755c12cb36e0072b50206393f5f819495bb6b5d`; validated result SHA-256: `aec8d1d6f7446122c269720c2075688f1f43743a1ba251e21c74905e5e94e5d3`.
- Private raw manager archive: `/scratch/trazzaque/Corey/direct-strided-holdout-worker2-validated-20261204/manager-stage.tar.gz` (SHA-256 `9e0921dc0b5c469d612a974480caecd214fdaf841f7744d97990e5ff3e0b84b6`).
- Private failed worker1 manager archive: `/scratch/trazzaque/Corey/direct-strided-holdout-worker1-failed-20261204/manager-evidence.tar.gz` (SHA-256 `7059b7e527a0f343d09e87e937276f3010563ffdc13963cf96be2896d84d667c`).
- Machine-readable values, all raw/adjusted medians and ranges, compiler/source/ELF identities, and status limitations: [`direct-strided-entry-holdout-v1-hardware-20261204.json`](direct-strided-entry-holdout-v1-hardware-20261204.json).

## Next experiment

Use this outcome as a CHIA feedback record with prediction status `partially supported / inconclusive`: the scalarization at N=24 matched the local decision boundary and was faster in this boot; the retained vector N=48 candidate was slower than both parent and scalar. Before coefficient selection, validate the cycle boundary with target 1×/2×/4× scaling and run a fresh, independently staged N=24/N=48 comparison including entry=16 (the local compiler screen predicts entry=16 scalarizes N=48). Freeze exact ELFs and repeat across another boot or worker. Continue application pilots in parallel with explicit progress markers, but do not claim app performance until v2 cycle records and guest correctness pass.

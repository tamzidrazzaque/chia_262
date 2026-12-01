# Scalar-controlled Saturn memory screen (target run)

One FireSim run on the accepted VLEN256/DLEN128 Saturn platform. This distinct binary adds matched scalar load/store controls to the earlier vector-only screen. All raw CSV/UART and manager logs remain private; this file and `summary.json` contain sanitized findings.

## Result and provenance

- Run: `memory-rvv-microbench-scalar-v1-20261201-002`; FireSim run `2026-12-01--15-38-15-saturn-spec-6ef364584df83d43b86afad4-memscal002`.
- Binary SHA-256: `6ef364584df83d43b86afad4227121f7c85368cedea24b61dde5a215e4117dd6`; C source `1fcfeb79799f0070de5fe462c68edcf67c23904f5c5784616926352fb6543e79`; assembly `f355a86d8afaea8eeaf97517f4cddf37c1eb8e560d63b30aa73277a1027333e9`.
- AGFI `agfi-012e92467d7d2149a`; driver SHA-256 `5d3353ea8e6bf2891555da3d7b29122b1143a2e3d8c61a2a55741f1fd0bc94bd`; accepted bootbinary SHA-256 `dbdf30cae7e8c88d3242c24a97591582686a0dbcc985b8b9cf34a72739673eb8`.
- Raw CSV SHA-256 `7d12f76e5407373a53879747f0cc73f4b18645d48b4bb658073d02968687ab90`; UART SHA-256 `59f35af83210ebb4d7c73a6bea45b3cffd3f51b8e857d27f1863107ebb827d08`. The manager copy hashes matched the preserved private copies.
- 36/36 warmups and 252/252 repeats passed correctness; actual VL matched requested VL in every row. No failures or skips.
- Run exited successfully and guest powered down cleanly. Whole-boot target count: 4,035,591,947 cycles. Fresh postflight found the worker idle.
- Whole-boot cycles cover the complete FireSim guest run and are not the per-case performance metric.

## Per-case target measurements

Each case has seven alternating treatment/control-order repeats, each with 100,000 loop iterations. Values below are median adjusted cycles per loop body and per active element. For RVV rows one vector memory instruction is issued per loop body. For scalar rows the loop body handles 1, 2, or 4 scalar elements, so per-active-element values divide by that count. `summary.json` includes raw and adjusted cycles, per-loop/per-element distributions, MAD, min/max, and all case counts.

| Operation | Pattern | Path | Count/VL | Est. requests/vector | Adjusted cycles/body (median) | Adjusted cycles/element (median) | Raw cycles/body (median) |
|---|---|---:|---:|---:|---:|---:|---:|
| load | contiguous | RVV m1 | 1 | 1 | 1.000 | 1.000 | 3.000 |
| load | contiguous | RVV m1 | 2 | 1 | 1.000 | 0.500 | 3.000 |
| load | contiguous | RVV m1 | 4 | 2 | 1.000 | 0.250 | 3.001 |
| load | contiguous | scalar | 1 | — | 1.000 | 1.000 | 3.000 |
| load | contiguous | scalar | 2 | — | 2.000 | 1.000 | 4.000 |
| load | contiguous | scalar | 4 | — | 4.000 | 1.000 | 6.000 |
| load | indexed | RVV m1 | 1 | 1 | 7.000 | 7.000 | 9.001 |
| load | indexed | RVV m1 | 2 | 2 | 12.000 | 6.000 | 14.001 |
| load | indexed | RVV m1 | 4 | 4 | 18.000 | 4.500 | 20.000 |
| load | indexed | scalar | 1 | — | 1.000 | 1.000 | 3.000 |
| load | indexed | scalar | 2 | — | 2.000 | 1.000 | 4.000 |
| load | indexed | scalar | 4 | — | 4.000 | 1.000 | 6.000 |
| load | strided | RVV m1 | 1 | 1 | 7.000 | 7.000 | 9.000 |
| load | strided | RVV m1 | 2 | 2 | 7.000 | 3.500 | 9.000 |
| load | strided | RVV m1 | 4 | 4 | 12.000 | 3.000 | 14.001 |
| load | strided | scalar | 1 | — | 1.000 | 1.000 | 3.000 |
| load | strided | scalar | 2 | — | 2.000 | 1.000 | 4.000 |
| load | strided | scalar | 4 | — | 4.000 | 1.000 | 6.000 |
| store | contiguous | RVV m1 | 1 | 1 | 2.500 | 2.500 | 4.500 |
| store | contiguous | RVV m1 | 2 | 1 | 2.500 | 1.250 | 4.500 |
| store | contiguous | RVV m1 | 4 | 2 | 2.500 | 0.625 | 4.500 |
| store | contiguous | scalar | 1 | — | 1.000 | 1.000 | 3.000 |
| store | contiguous | scalar | 2 | — | 2.000 | 1.000 | 4.000 |
| store | contiguous | scalar | 4 | — | 4.000 | 1.000 | 6.000 |
| store | indexed | RVV m1 | 1 | 1 | 7.000 | 7.000 | 9.000 |
| store | indexed | RVV m1 | 2 | 2 | 12.000 | 6.000 | 14.000 |
| store | indexed | RVV m1 | 4 | 4 | 18.000 | 4.500 | 20.001 |
| store | indexed | scalar | 1 | — | 1.000 | 1.000 | 3.000 |
| store | indexed | scalar | 2 | — | 2.000 | 1.000 | 4.000 |
| store | indexed | scalar | 4 | — | 4.000 | 1.000 | 6.000 |
| store | strided | RVV m1 | 1 | 1 | 7.000 | 7.000 | 9.000 |
| store | strided | RVV m1 | 2 | 2 | 7.000 | 3.500 | 9.000 |
| store | strided | RVV m1 | 4 | 4 | 18.105 | 4.526 | 20.105 |
| store | strided | scalar | 1 | — | 1.000 | 1.000 | 3.000 |
| store | strided | scalar | 2 | — | 2.000 | 1.000 | 4.000 |
| store | strided | scalar | 4 | — | 4.000 | 1.000 | 6.000 |

## Interpretation

The pattern distinction is pronounced in this hot-address screen. Contiguous RVV load adjusted cost stays near one cycle per vector instruction from VL1 to VL4; contiguous store is about 2.5 cycles/body. Indexed RVV load/store rises from about 7 cycles/body at VL1 to 12 at VL2 and 18 at VL4. Strided RVV load/store is about 7 cycles/body at VL1/VL2 and 12–18 at VL4. Matched scalar controls are near one cycle per scalar element for loads and stores across patterns; the vector indexed/strided per-element measurements remain higher in this setup.

Compared descriptively with `memory-v1` (a separate boot and a different vector-only binary), adjusted cycles/body at VL1/2/4 were: contiguous load 1.000/1.000/1.000 before and 1.000/1.000/1.000 here; indexed load 6/11/16 before and 7/12/18 here; strided load 6/6/11 before and 7/7/12 here; contiguous store 2.25/2.25/2.25 before and 2.50/2.50/2.50 here; indexed store 6/11/16.1 before and 7/12/18 here; strided store 6/6/16.1 before and 7/7/18.1 here. The qualitative pattern is consistent, but these are unpaired runs. The changed C harness/binary and run variability prevent attributing the roughly one-cycle shifts to hardware or code alone. Do not pool the two runs.

The suite repeatedly accesses a tiny fixed working set and observes one result/destination path. It does not measure streaming bandwidth, independent memory issue throughput, or all Saturn memory queues. The control subtraction is diagnostic and retains observation/fence overhead. Expected request counts are structural estimates, not counters. These values are hardware evidence to guide a model hypothesis, not GCC cost units.

## Reproducibility

The machine-readable summary binds the exact binary, source, assembly, accepted platform, image/driver, raw file hashes, counts, clean-exit and postflight evidence. QEMU validation is recorded separately as functional-only; QEMU timing is not used here.

## Workload correspondence and next cost-model step

The suite's strided case uses e64 elements with a 16-byte stride and repeatedly
accesses a tiny hot footprint. NAB's observed direct-strided vector load at
`molutil.c:603` uses e32 elements with a 176-byte stride. Treat the screen as
evidence that contiguous, direct-strided, and indexed mechanisms differ, not as
a direct performance model for that NAB loop. It does not measure streaming,
multiple independent outstanding requests, or dynamic NAB hotness.

The next isolated GCC experiment should keep native direct-strided IFN costing
separate from indexed gather/scatter, contiguous memory, and segment operations.
GCC currently charges native direct-strided IFNs through scalar load/store lane
surrogates; Saturn's ordinary direct-strided path advances one element per
request. Existing x2 sensitivity demonstrates a real vectorization boundary
change in NAB, but is adverse and unmeasured on hardware. Do not adopt x2 as a
coefficient: first characterize a workload-relevant e32, 176-byte-stride case
and obtain dynamic or target workload evidence for the affected region.

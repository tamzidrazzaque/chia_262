# Saturn e32 stride-176 memory characterization

This is a preliminary FireSim hardware characterization of a NAB-shaped,
fixed-stride memory microbenchmark on the accepted Saturn image. The complete
machine-readable aggregate is in [`summary.json`](summary.json). It contains
per-case raw, matched-control, and adjusted cycle distributions (median, range,
MAD, and CV), plus raw and adjusted cycles per operation iteration and per
active element. Each distribution is based on seven eligible repeats.

The exact benchmark binary SHA-256 is
`710562cc129fea126332d149828bbb2818dd32c0e015b3dac3b963a02afd769c`.
The manager target ELF was built with GCC 13.2.0; the exact compiler
executable hash, effective flags, and matching C/assembly/Makefile source
hashes are in `summary.json`. The local QEMU receipt refers to a separate GCC
15.1.0 ELF (`bd3c61d7…`) because the manager GCC 13.2.0 rejects
`-mrvv-vector-bits=scalable`. The target ELF passed correctness on FireSim;
the different local QEMU ELF passed functional checks only. Do not treat them
as the same binary or use the QEMU run as a timing validation of the target
ELF.

The run used AGFI `agfi-012e92467d7d2149a`, accepted driver SHA-256
`5d3353ea8e6bf2891555da3d7b29122b1143a2e3d8c61a2a55741f1fd0bc94bd`, and
accepted bootbinary SHA-256
`dbdf30cae7e8c88d3242c24a97591582686a0dbcc985b8b9cf34a72739673eb8`.

## Measurement and correctness

The cycle source is user-mode `rdcycle` on the FireSim target. There were 12
cases, each with one passing warmup and seven passing measured repeats: 96 CSV
rows total, 84 eligible measurements, zero failed or skipped repeats. The
guest and controller both exited with status 0, FireSim reported a pass, and
the postflight check found the worker idle.

Each row reports raw target cycles, a matched no-memory loop control, and
`adjusted_cycles = raw_cycles - control_cycles`. Raw and adjusted cycles are
also normalized by 100,000 loop iterations. For RVV, one loop iteration issues
one vector memory instruction; for the scalar route, an iteration issues VL
scalar word operations. Per-active-element values divide the per-iteration
value by VL. These normalized values describe this benchmark's instruction
routes and loop; they are not GCC cost units or isolated instruction latency.

| Route | VL | Raw cycles/op iteration | Raw cycles/active element | Raw CV | Adjusted cycles/op iteration | Adjusted cycles/active element | Adjusted CV |
|---|---:|---:|---:|---:|---:|---:|---:|
| `vlse32` load | 1 | 9.00045 | 9.00045 | 2.73% | 7.00029 | 7.00029 | 3.49% |
| `vlse32` load | 2 | 9.00058 | 4.50029 | 0.95% | 7.00045 | 3.500225 | 1.22% |
| `vlse32` load | 4 | 14.00081 | 3.500202 | 0.49% | 12.00071 | 3.000177 | 0.58% |
| Scalar-strided load | 1 | 3.00019 | 3.00019 | 1.65% | 1.00000 | 1.00000 | 4.88% |
| Scalar-strided load | 2 | 4.00030 | 2.00015 | 1.21% | 2.00014 | 1.00007 | 2.41% |
| Scalar-strided load | 4 | 6.00024 | 1.50006 | 0.86% | 4.00006 | 1.000015 | 2.09% |
| `vsse32` store | 1 | 9.00022 | 9.00022 | 0.56% | 6.99998 | 6.99998 | 0.72% |
| `vsse32` store | 2 | 9.00050 | 4.50025 | 0.74% | 7.00026 | 3.50013 | 0.95% |
| `vsse32` store | 4 | 20.00032 | 5.00008 | 0.34% | 18.00006 | 4.500015 | 0.55% |
| Scalar-strided store | 1 | 3.00022 | 3.00022 | 4.55% | 1.00005 | 1.00005 | 13.21% |
| Scalar-strided store | 2 | 4.00019 | 2.000095 | 1.51% | 2.00011 | 1.000055 | 3.00% |
| Scalar-strided store | 4 | 6.00021 | 1.500053 | 1.08% | 4.00007 | 1.000018 | 1.62% |

The single scalar-store VL1 adjusted sample set has elevated CV; consult the
per-repeat distributions in `summary.json` before treating that point as
stable. Whole-run FireSim target cycles are recorded there as context only,
not as a workload performance metric.

## Scope and limits

This run measures e32, LMUL=m1, VL 1/2/4, with a 176-byte stride. It covers
vector strided loads (`vlse32`), vector strided stores (`vsse32`), and scalar
strided load/store routes. It does not cover contiguous, indexed, segmented,
streaming, or cache-miss memory behavior.

The test repeatedly reuses one 192-word region and fixed lane offsets 0, 44,
88, and 132 words. Vector loads overwrite the same `v8` destination each
iteration; vector stores reuse the same source register and addresses. This
hot-address, single-destination setup does not measure independent-register
throughput or representative streaming-memory behavior. The scalar cases
issue one scalar load or store per active lane at the fixed offsets, so they
compare a scalar instruction route against one RVV strided instruction, not
just the intrinsic latency of a memory unit.

The whole-run target count in `summary.json` is **context only**: it includes
boot and simulation activity and must not be compared as workload cycles.

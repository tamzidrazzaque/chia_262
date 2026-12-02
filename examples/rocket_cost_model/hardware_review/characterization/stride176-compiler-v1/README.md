# Stride-176 compiler decision and target-cycle pilot

This one-run pilot connects the matched fixed-trip GCC screen to actual cycles
on the accepted Saturn FireSim image. Machine-readable sanitized results are in
[`summary.json`](summary.json). The raw role output, UART, manager console, and
FireSim logs remain private on the manager and are bound by the capture-manifest
hash in that summary.

## Compiler decision

The loop reads and writes FP32 values at a 176-byte stride and adds a scalar
offset. The same GCC 15.1 build and target options were used for compile-time
trip counts 1, 2, 4, 8, and 16. Local cost traces and assembly show:

- Scalar control and the direct-strided x2 profile stay scalar at all five
  counts. Their ELFs are byte-identical.
- Rocket-tuned GCC is scalar through 8 and emits RVV at 16.
- The Saturn x1 profile is scalar through 4 and emits RVV at 8 and 16.
- At N=8, Saturn x1 estimated VF=8, scalar iteration cost 3, and vector body
  cost 18; at N=16 it also selected vector code. The x2 direct-strided request
  cost raises the N=8 vector estimate to 34, above its profitability boundary,
  so x2 retains the scalar ELF.

The vectorization decision is not evidence that a vector implementation is
faster. At N=8 and N=16, the passing Saturn x1 measurements were slower than
the scalar/x2-identical executable. This is a useful counterexample to using
vector instruction counts as a performance proxy and suggests the larger
direct-strided request coefficient is directionally sensible for this kernel.
It does not establish a generally calibrated coefficient.

## Target measurements

Each passing role had 35 valid rows: five trip counts by seven alternating
raw/control trials. Raw `rdcycle` is primary; the raw cycles per call include
the measurement loop, function call, sink load/add, and kernel. No-op
subtraction remains diagnostic only. The table reports within-run median and
range, not cross-run confidence intervals.

| N | Scalar/x2 median raw cycles/call (min–max) | Saturn x1 median raw cycles/call (min–max) | x1 relative to scalar |
|---:|---:|---:|---:|
| 1 | 19.006 (19.006–19.017) | 19.006 (19.006–19.013) | 0.0% |
| 2 | 21.006 (21.006–21.007) | 21.006 (21.006–21.007) | 0.0% |
| 4 | 27.006 (27.006–38.615) | 27.006 (27.006–39.907) | 0.0% |
| 8 | 39.006 (39.006–39.006) | 109.020 (109.020–120.373) | +179.5% |
| 16 | 73.006 (73.006–84.552) | 160.538 (160.036–169.204) | +119.9% |

The x2 result is inherited from the scalar measurement because its complete ELF
hash is identical; no duplicate target run was needed. The small N=1–4
differences are absent at the reported precision because both code paths remain
scalar. The N=8/16 measurements show this particular Saturn x1 vector code is
not profitable for this short, hot, widely strided kernel in this run.
Executables ran in fixed order (scalar, Rocket, Saturn x1); role order was not
balanced, which is another reason to treat these as exploratory.

The Rocket-tuned role exited with status 2 at N=16, trial 5 after producing 33
of 35 rows. Its harness combines sink correctness and nonzero-cycle checks, so
the exact failure type is not distinguished by the recorded stderr. Its
partial rows are excluded. The full three-role task and collection are marked
failed; the successful scalar and Saturn x1 rows are still retained as
individually validated observations. UART showed one successful completion
and clean shutdown, the VLEN-256 probe passed, and worker postflight was idle.

## Limits and next use

This is one FireSim run with seven repetitions inside that boot. The `rdcycle`
read path and its interaction with all vector completion cases have not been
independently certified. Do not treat these as confirmed speedup/regression,
application performance, or GCC-cost-unit calibration. The kernel is a
hot-memory microcase; it does not predict NAB performance. Preserve the Rocket
failure separately and do not retry or infer an RTL fault from this single
case. Use the result to prioritize the x1-versus-x2 coefficient boundary in a
future distinct experiment, after the TSVC runtime pilot establishes a
reusable per-kernel cycle path.

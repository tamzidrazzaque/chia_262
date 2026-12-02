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

### Reconciled issue-only profitability trace

A fresh read of the detailed `-fdump-tree-vect-details` records resolves the
earlier apparent mismatch. For the final scalable `RVVM1SI` candidate at N=8,
Rocket reports vector body cost 10 and runtime profitability threshold 12;
Saturn x1 reports body cost 18 and threshold 8; the issue-only profile
(`indexed_setup=1`, `direct_strided_issue=1`, `direct_strided_request=1`)
reports body cost 20 and threshold 15. Scalar iteration cost is 3 in all
three; vector prologue and outside costs are 4 in the x1 and issue-only
records. Thus N=8 is vectorized by x1 at its threshold, but rejected by
issue-only and Rocket. At N=16, the issue-only trace accepts vectorization.
The issue-only and Rocket final assembly hashes are identical, while x1 is
distinct. The simplified body ratio (`18/3` against VF=8) omitted GCC's
prologue/outside-aware profitability threshold and did not explain the final
decision.

This makes coefficient 1 a meaningful sensitivity: it flips the N=8 codegen
to scalar, which is consistent with the one-boot result that x1 was slower
than scalar at N=8. It is still not proof that the coefficient is generally
correct or that an even larger coefficient is useful. GCC costs are abstract
heuristic units; the exact compile command was not preserved with the raw dump.
Sanitized extracted records and raw-dump hashes are in
[`vectorizer-threshold-trace.json`](vectorizer-threshold-trace.json). The
ambiguous Rocket role status-2 failure remains separate; no RTL diagnosis is
supported by these data.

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
A later read-only audit of the preserved raw stderr confirmed only the combined
correctness/counter validation message; stdout contains a PASS banner and no
explicit expected-versus-actual mismatch. Therefore, a specific Rocket
correctness failure is not established.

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

## Fresh worker-2 repeat (sample 7)

The later `microbench-stride176-cycle-v1-007` stage is recorded separately in
[`worker2-sample-7-partial-result.json`](worker2-sample-7-partial-result.json);
it must not be pooled with the earlier complete scalar/x1 sample. The accepted
image and VLEN-256 probe passed, UART recorded one PASS and clean shutdown, and
worker-2 postflight was idle. Scalar completed all 35 rows. Rocket exited 132
without rows. Saturn x1 stopped at N=8, trial 6, after 27/35 rows with the
runner's combined “correctness or cycle failure” status. The source confirms
that message can mean an output-check failure or a zero cycle delta; the raw
stage evidence cannot distinguish them. Exclude all Rocket and x1 timings from
this attempt. The scalar N=8 and N=16 raw medians match the earlier complete
sample to 3 decimal places (39.006 and 73.006 cycles/call, respectively),
using the same ELF hash. This is a limited scalar-control repeatability check;
it does not validate `rdcycle` semantics. The repeat provides no new valid
candidate-vs-parent comparison and supports no RTL diagnosis or performance
claim.

## Local independent coefficient sensitivity

Using the same checked-in fixed-trip source and working GCC 15.1 driver/cc1,
I compiled a 3-by-3 grid (`issue=0..2`, `request=1..3`) and recorded kernel
object hashes without linking new executables. The machine-readable trace,
per-profile assembly/dump/object hashes, and QEMU identity cross-check are in
[`coefficient-grid-20261202.json`](coefficient-grid-20261202.json).
For this loop, estimated `cnunits=8`; one strided load and one strided store
make each request-coefficient increment add 16 GCC body-cost units, while
each issue-coefficient increment adds 2. The observed body formula is
`18 + 2*issue + 16*(request - 1)`; scalar iteration cost stays 3.

At request=1, issue=0 gives body cost 18 and vectorizes N=8/16 (threshold 8);
issue=1 gives cost 20, rejects N=8 at threshold 15, and retains vector code
for N=16; issue=2 gives cost 22 and threshold 24, so both counts stay scalar.
Request=2 gives body cost 34 even at issue=0, which fails GCC's vector-cost/VF
check for both counts. Request=3 raises it to 50. All profiles keep N=1/2/4
scalar, and the nine configurations produce only three distinct assembly
files and three kernel-object hashes. Every profile's new object is byte-
identical to one of the scalar/x2, Rocket/issue-only, or x1 objects that passed
the prior 35-row QEMU protocol. This gives code-object identity with existing
correctness evidence, but no new executable or QEMU run. The grid has no new
hardware timing results. The original x1-vs-scalar target run is the only
complete candidate comparison, and the newer x1 rows remain excluded.

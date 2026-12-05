# TSVC timeout and guest-progress analysis (2026-12-03)

## What the old receipts establish

The old full-TSVC attempts are not performance results. The s114 fixed manifest SHA is `837bac55168b5b4fac82c683e472a3d852e7a706c1f8dddbc0e634708df3ebb7` (scalar ELF `2d2d40b0...c1463cb`); s2102 manifest SHA is `495078dbda03f0ce0bde35c6da880ba1fb8684666a0bfbcf3f2af4dcc2892225` (control/request ELF hashes are bound in the manifest). The progress-diagnostic s114 sample 3 was plan `1a15e527...e1e2cad`.

| Workload/stage | Host elapsed | Last trustworthy guest evidence | Outcome |
|---|---:|---|---|
| s114 sample 2 | 23,909 s (6.64 h) | S99run launcher; no per-role result/clean shutdown | Exact FireSim process was stopped; no workload result |
| s114 progress sample 3 | 911 s | Linux init, generic runner, RVV probe, then pre-exec scalar `ROLE_BEGIN` | 900 s diagnostic host budget expired; no process CPU tick or result |
| s2102 sample 2 | 19,815 s (5.50 h) | S99run launcher; no per-role result/clean shutdown | Exact FireSim process was stopped; no workload result |

A simulator heartbeat or advancing target-cycle count only establishes that
FireSim is alive. For s114 sample 3, `ROLE_BEGIN` is printed before the
background executable launch; it does not show that the ELF entered `main`.
The old runner redirects program stdout to guest files and only collects those
files after the process exits. Its diagnostic loop sleeps for 60 **guest**
seconds before reading `/proc/<pid>/stat`; the watchdog is bounded in **host**
seconds. The exact archived old runner SHA is `d36867d0a0732f7d13a14c989aa9f48c0524e05bc910d0e9f6903c6a402bd5c6`; the bounded runner SHA is `2ddfcf1e04c48a2dc32b2f764432f12a913ecb42d115d9ffeebe469926941d20`. No tick sample was captured, so the old evidence cannot distinguish
slow guest execution, a process stuck before/inside exec, or a blocked kernel.

## Bound workload size

The staged fixed manifests and corresponding compiler receipts set
`TSVC_ITERATIONS=10` for these TSVC binaries; the ELF hashes in those manifests
match the old stages. In the pinned TSVC source, `LEN_2D=256` and
`BENCH_ITERS(scale, divide_by)` uses integer division and clamps its result to
at least one.

- s114 executes `BENCH_ITERS(200, 256) = 1` triangular sweep per selected
  function: `256*255/2 = 32,640` inner updates, before array initialization,
  reference execution and checksum work.
- s2102 executes `100 * BENCH_ITERS(1, 256) = 100` matrix sweeps. Its two
  nested 256-element loops visit 65,536 cells per sweep: 6,553,600 matrix
  stores, plus diagonal writes and harness work.

These bounds do not look like an accidentally unbounded/default-100,000
iteration build. They also do not by themselves prove the tasks should finish
within a particular target time. Still, they make “the source requested an
enormous repeat count” an unsupported explanation for the multi-hour records.
The old symptoms point to an unresolved launch/execution/guest-simulation
problem, but the evidence does not isolate which one.

## New bounded C probe

The distinct `s114-bounded-cycle-v1` generic-C run used direct guest writes to
`/dev/console` at role main-entry, counter-gate, each case start and each
case completion. UART parsing verified all four roles and all 15 cases per
role; the completion checksums matched each role's stdout. It completed in
176.9 seconds manager time (100.4 seconds reported simulation time) and shut
down cleanly. Thus this image/runner can boot and execute bounded C work
promptly, and the new markers successfully separate benchmark completion from
simulator heartbeat.

This is not the old TSVC ELF or old stage. It therefore does not prove the
TSVC timeout cause. Also, the vector roles failed the cross-role output oracle
(stock at all sizes; request3/issue3 at N=64), so no cycle rows are usable.
The direct marker design should be reused, but the correctness failure needs a
separate, minimal explanation before this kernel can be timed. The private
runner comparison archive SHA-256 is
`204febb28b6e2138998bde675a35ab0bc0dde68231bea67f45b8be3141074c4d`.

The new run's simulation/manager time ratio is also inconsistent with treating
a previous rough ~170:1 observation as a general FireSim slowdown factor. The
ratio is from one bounded run and is not a calibrated model. Do not use either
ratio alone to explain the old runs.

## Next discriminating measurement

Do not replay the consumed stages or interpret heartbeat as workload progress.
If the exact TSVC path needs another diagnostic, use a **new uniquely staged,
scalar-only diagnostic** with the existing exact scalar ELF and a 1-simulated-
second `/proc/<pid>/stat` monitor that emits PID-bound CPU ticks to the live
UART; keep it correctness-only and bound host time. This would distinguish a
CPU-running process from a static simulator without involving the known RVV
output failure. If the process is admitted and finishes, its final output can
also be validated. If a source-instrumented diagnostic is later warranted,
place direct markers in `main` and at bounded kernel checkpoints, and give it a
new workload ID. Neither diagnostic should produce performance evidence.

Any new stage needs fresh formal preflight, exact artifact/source/image
binding, the reviewed guarded image path, and idle postflight. Do not modify the
accepted FPGA, driver, boot binary, trigger helpers, or old stage descriptors.

## Cross-suite iteration-count distinction (2026-12-05)

The original portable TSVC archive and the historical TSVC-RVV ELF use
different iteration definitions. In the portable archive's `tsc.c`,
`ntimes=200000`; its original s2102 loop computes
`100 * (ntimes / LEN2)` with `LEN2=256`, or 78,100 passes over a 256x256
matrix. That is 5,118,361,600 zero stores plus 19,993,600 diagonal writes.
This is a plausible reason the *unmodified full portable suite* can spend a
long time in s2102. It is not the iteration count used by the historical
TSVC-RVV timeout ELF.

The pinned TSVC-RVV build log records `-DTSVC_ITERATIONS=10`; its `BENCH_ITERS`
macro clamps `(iterations / LEN_2D)` to at least one. Its s2102 body therefore
runs 100 matrix passes, 6,553,600 zero stores plus 25,600 diagonal writes.
The old TSVC-RVV timeout remains unexplained by iteration volume on that exact
build: guest launch/execution, boot, or simulator progress still need
distinguishing evidence. Do not transfer the 5.12-billion-store estimate from
portable TSVC to the TSVC-RVV task.

For any new standalone original-portable s2102 kernel, retain the original
body but clamp the scaled outer-pass count to at least one. A plain
`TSVC_ITERATIONS=10` substitution into the original division would execute
zero passes and would not test the kernel. Record the chosen pass count and
label it as a modified-harness result.

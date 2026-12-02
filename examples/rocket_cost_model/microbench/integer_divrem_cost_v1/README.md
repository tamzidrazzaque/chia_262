# Integer DIV/REM cost sensitivity kernels v1

## Versioned counter-boundary and operand-distribution follow-up

`timed_bench_v2.c` is a distinct timing build. It keeps these kernels and adds
small and full-width unsigned input distributions in one ELF, uses
`fence iorw,iorw` around `rdcycle`, fences and reads each output stream into a
volatile sink before the stop read, then checks every output against the C
oracle. A separate dependent integer loop must show broad 2x work scaling on
the target. The QEMU run validates exact outputs only; its cycle-scaling
receipt is not performance evidence.

The fixed v2 bundle compares Rocket scalar, same-ISA/same-tune vectorization
disabled, neutral parent, element3, and element4 profiles at N=8 and N=256.
N=256 is a fresh local codegen holdout; hardware results remain pending. Exact
ELF hashes and per-role flags are in
[`integer-divrem-cost-sensitivity-v2.json`](../generic_c_lane_v1/integer-divrem-cost-sensitivity-v2.json).

The current compiler hook also affects signed DIV/MOD. A small signed QEMU
scope screen is recorded in
[`signed-scope-screen-20261202.json`](../../hardware_review/characterization/int-divrem-v1/signed-scope-screen-20261202.json);
it shows codegen changes but provides no target timing.

These kernels exercise the Saturn-specific GCC DIV/REM statement-cost path
with genuine compiler-generated RVV code. They complement the existing direct
assembly latency/throughput suite; they do not convert its cycle counts into
GCC cost units.

## Sets

- **Calibration:** one independent unsigned DIV or REM per element, at e32 and
  e64. These match the per-element instruction forms represented in the
  existing `int-divrem-v1` hardware characterization.
- **Held out for follow-up:** two independent operations per element, two
  serial dependent operations per element, and a loop-carried scalar recurrence
  that should not vectorize. Use these to check whether a model calibrated on
  single-operation loops generalizes to instruction overlap and dependency;
  the recurrence is a reachability negative control.

Every function is `noinline`, all input divisors are nonzero, and `main`
checks each result against a scalar reference before printing a pass line.
Compile with a fixed `-DN`, `-O3 -march=rv64gcv -mabi=lp64d
-mrvv-vector-bits=scalable -mtune=saturn-refv256d128`. The experiment sweep
should keep issue cost at its neutral value 1 while varying the DIV/REM
element cost, retaining vectorizer dumps and assembly. QEMU is functional
validation only; target timing requires an admitted FireSim run.

## Target-cycle pilot build

[`timed_bench.c`](timed_bench.c) wraps these kernels in the existing generic-C
`rdcycle` measurement pattern: one shared `noipa` indirect-call loop is used for
both each treatment and an empty-call control, with fences around counter reads.
It reports raw cycles as primary and control-subtracted cycles as diagnostic
only. It performs the full correctness oracle before timing and a second oracle
after timing. QEMU validates functionality and transcript shape; its cycle
values are not performance data, and the manifest keeps hardware cycle
semantics marked unverified.

The fixed pilot contract is
[`integer-divrem-cost-sensitivity-v1.json`](../generic_c_lane_v1/integer-divrem-cost-sensitivity-v1.json).
At N=8 it admits five distinct static ELFs: scalar control, neutral Saturn
parent (`issue=1, element=0`), issue-only (`issue=4, element=0`), and
per-element settings 2 and 3. These points were selected because the local
sensitivity matrix shows distinct generated code. They are exploratory model
settings, not fitted coefficients. Each binary measures four single DIV/REM
kernels and four independent-pair/dependent-chain kernels for five trials of
512 calls. Singles are the calibration set; the pair and chain kernels are held
out to observe generalization.

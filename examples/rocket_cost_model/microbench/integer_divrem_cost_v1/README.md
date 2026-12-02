# Integer DIV/REM cost sensitivity kernels v1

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

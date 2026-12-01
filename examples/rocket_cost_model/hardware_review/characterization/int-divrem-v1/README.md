# Saturn unsigned integer DIV/REM microbenchmark v1

This is an isolated, direct-assembly characterization suite for unsigned
vector divide and remainder. It does not modify the FP, memory, or
data-movement suites and contains no GCC cost-model changes.

## Scope

The suite includes:

- `vdivu.vv` and `vremu.vv` as separate operation cases.
- SEW 32 and 64, each at requested VL 1, 2, and 4, with LMUL=1.
- One dependent vector chain and independent vector chains of 1, 2, and 4.
- Direct scalar RV64 `divu` and `remu` loops with 1, 2, and 4 independent
  accumulator chains. The same per-chain operation order is explicitly
  unrolled in assembly, avoiding compiler vectorization of the controls.
- 257 operations per chain per invocation. The dependent vector cases feed
  each result back into the next divide/remainder. The independent vector and
  scalar cases repeatedly issue each operation from fixed, full-width
  numerator/divisor inputs into separate destinations; their results do not
  feed back, avoiding operand collapse during repetitions.
- Each operation case is paired with a matched no-op kernel: same call
  boundary, vector setup, requested VL, input loads, output stores, iteration
  count and branch, replacing each DIV/REM body instruction with one `nop`.
  The scalar controls similarly retain input loads/stores and loop structure.
  Both treatment and control results are correctness-checked. A `fence rw,rw`
  follows each kernel before the ending `rdcycle`; the same fence is included
  in treatment and control timing regions.
- Nonzero divisor vectors (lane values `3 + 2*chain + lane`) and scalar
  divisors (3, 5, 7, 9). The harness checks every active result against a
  scalar unsigned reference and checks the actual VL returned by `vsetvli`.
- Failure is recorded by case, and independent cases continue. The process
  exits nonzero if any case failed.

The dependent recurrence is a **low-value recurrence control**, not a
representative DIV/REM latency measurement. Repeated unsigned divide of its
own quotient can rapidly approach zero; repeated remainder can settle below
the divisor. Rocket MulDiv may have operand-dependent early-out behavior, so
these later iterations can differ from the first. Exclude dependent-case
cycle deltas from latency claims unless a separate operand-controlled design
is validated. The pinned Saturn RTL audit reports that its `IntegerDivide`
constructs Rocket MulDiv with `divUnroll=1` and the default
`divEarlyOut=false`; this should be rechecked against the exact RTL revision
paired with the image before interpreting target timing. Under that
configuration, the divider runs its fixed-width iteration schedule, so
operand collapse does not imply an early completion. The independent cases
keep the same full-width inputs for all 257 operations, avoiding operand
collapse. Saturn’s iterative FU stalls while its request is valid and not
last (`IntegerDivide.scala`), so 1/2/4 streams measure unrolled issue and
turnaround through the shared request path; they do not demonstrate concurrent
multi-request throughput saturation. QEMU establishes only instruction
semantics, not the Saturn RTL timing configuration.

The harness reports **54 configurations**: 16 vector operation shapes at each
of three VLs (48), plus six scalar operation controls. Each configuration
runs both its DIV/REM treatment and matched no-op control. This is a characterization starting
matrix, not a comprehensive division benchmark. It does not cover signed
operations, widening/narrowing, masking, tail policy, alternate LMULs, or
compiler-generated code.

## Build, ISA audit, and QEMU correctness

On the research host, one known-good invocation is:

```sh
RISCV_CC=/path/to/riscv64-unknown-linux-gnu-gcc \
RISCV_OBJDUMP=/path/to/riscv64-unknown-linux-gnu-objdump \
QEMU_RISCV64=/path/to/qemu-riscv64-static \
RISCV_SYSROOT=/path/to/riscv-sysroot \
./run_qemu.sh
```

The build uses `-O2 -fno-tree-vectorize -march=rv64gcv_zvbb -mabi=lp64d
-mtune=saturn-refv256d128 -mrvv-vector-bits=scalable -static`. The ELF audit requires all 16 vector treatment symbols to contain their
expected `.vv` opcode and `vsetvli` SEW/LMUL setup, all eight vector no-op
controls to retain matching setup and vector loads/stores, and the scalar
treatment/control kernels to have their expected bodies. Runtime validates
actual VL against requested VL.

QEMU validates instruction semantics and result checking only. Its printed
`rdcycle` deltas and adjusted values are explicitly **not timing data** and
must not be compared with Saturn cycles or converted into GCC cost units.

## Measurement fields and adjustment

For each treatment, let `R` be its kernel-call cycle delta and `C` the matched
no-op control delta. The harness reports:

- `raw_cycles = R`
- `control_cycles = C`
- `adjusted_cycles = R - C` (signed; negative values are retained)
- `raw_cpi = R / (257 * chain_count)`
- `adjusted_cpi = (R - C) / (257 * chain_count)`
- vector `adjusted_cpe = (R - C) / (257 * chain_count * actual_VL)`

CPI is cycles per issued scalar or vector DIV/REM instruction; CPE is cycles
per active vector element. Dependent cases have one chain. The subtraction
estimates loop/call/setup overhead; it is not a pure divider latency measure.
A no-op changes scheduling and pipeline interactions, and the call region
includes function setup, vector setup, loads, stores, and the completion fence.
Keep dependent recurrence data separate from independent streams. On hardware,
report repeated raw and control values plus variability; never interpret the
QEMU numbers as hardware measurements.

## Saturn measurement follow-up

Before dispatch, the hardware owner should verify the accepted image supports
these exact RVV encodings and run the ISA audit on the final deployed ELF.
Then run each case on the existing Saturn FireSim image, without rebuilding
the FPGA image. Use fresh process invocations and collect target `rdcycle`,
actual VL, exit status, and raw console evidence. Keep a failed case in the
record and continue with other cases only when the guest remains healthy.

For interpretable measurements, retain the fixed 257-operation work count and
matched controls included here. Repeat each correctness-passing case within
one boot before repeating promising cases in a fresh boot. Report raw cycles, control-adjusted
cycles, cycles/vector-instruction, and cycles/active element separately.
Do not fold process startup into operation-latency claims. The measured
kernel boundary includes function/setup, vector loads, loop control, stores,
and a completion fence. If a lower-overhead inner-loop timer is added, keep
it as a separately versioned mode and validate completion before its ending
cycle read.

The initial target matrix is unsigned DIV and REM × e32/e64 × VL1/2/4 ×
one recurrence-control chain and independent operation streams of 1/2/4
chains, plus scalar divu/remu independent streams with 1/2/4 chains.
Use correctness-gated repeats and report failure counts; never aggregate
failed outputs into timing statistics.

## Saturn target screen (exploratory)

The direct-assembly suite completed once on the accepted Saturn FireSim target. All 54 operation/configuration checks passed; no cases failed. The result is exploratory: each case has one treatment/control sample, so it has no repeat-variability estimate.

- ELF SHA-256: `cb1c62468ef578bcf29141963293abdadece56eb64cda6b00a04634935ab8afa`
- Accepted AGFI: `agfi-012e92467d7d2149a`
- Accepted driver SHA-256: `5d3353ea8e6bf2891555da3d7b29122b1143a2e3d8c61a2a55741f1fd0bc94bd`
- Rootfs SHA-256: `eaeadbdce3b8c6268d4860ff6f455eb1391cfbf3aad197bef6529add45d43002`
- Cases: **54 passed, 0 failed**
- Whole-boot target cycles: **3,770,962,967** (reported separately from operation samples)
- Results/UART SHA-256: `66febc5d21ec166fd0cdca1502b9e2af98c275a1ddb9e6068936d9490f22a441` / `8324bffd2c461b402950d4f200e4261f9b392b855b953ca9e7ef59c45cdffad4`

`target-summary.json` contains every case with raw treatment cycles, matched no-op control cycles, adjusted cycles, raw and adjusted CPI, and adjusted CPE when applicable. These values came from the benchmark's `rdcycle` boundaries on the FireSim target. The unchanged ELF prints the literal `qemu_not_timing` label in its output; that string is a compiled display label, not the timing source. The raw UART and FireSim run receipt establish target execution.

The control-subtracted values are diagnostic estimates that still include setup, loads/stores, loop control, and fences. Do not call them pure divide latency or convert them directly into GCC cost units. The dependent recurrence cases remain low-value controls.

### First-pass pattern in independent chains

For the four-chain cases, adjusted cycles per active element were:

| Operation | SEW | VL1 | VL2 | VL4 |
|---|---:|---:|---:|---:|
| `vdivu.vv` | 32 | 69.24 | 68.05 | 67.53 |
| `vremu.vv` | 32 | 69.31 | 68.26 | **90.36** |
| `vdivu.vv` | 64 | 68.57 | 68.16 | 67.38 |
| `vremu.vv` | 64 | 68.58 | 67.88 | 67.43 |

The e32 `vremu.vv`, VL4, four-chain point is a single-sample outlier: its
adjusted cycles are 371,553 versus roughly 277,000–279,000 for nearby e32
four-chain vector cases. It passed the output check, but there is no repeat to
distinguish run variation from operation behavior; keep it visible and do not
fit a cost from it. The other four-chain vector points cluster around 67–69
cycles per active element. Matched scalar `divu`/`remu` controls at four chains
are 64.49 adjusted cycles per scalar instruction. This is consistent with
vector DIV/REM servicing elements serially through the shared iterative unit,
with modest vector-path overhead in this test. It does not show vector divide
throughput scaling with independent vector instructions.

For e64 DIV/REM, per-element values are broadly stable from VL2 to VL4 and
decline as chain count rises, which is consistent with fixed call/setup and
observation costs becoming smaller per operation. Raw and adjusted values are
both in `target-summary.json`; this pattern is only a mechanism hypothesis
because each point has one sample and the no-op kernels are not exact timing
shadows. The suite therefore motivates testing a vector DIV/REM cost tied to
estimated element service against the scalar DIV/REM cost. It does not select
that GCC cost or establish application benefit. First verify relevant GCC
cost-record reach in an existing workload and inspect the exact emitted
instruction before implementing a target coefficient.

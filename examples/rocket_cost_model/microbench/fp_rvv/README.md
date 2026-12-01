# Saturn scalar/RVV FP64 characterization kernel

This hand-written assembly batch compares scalar FP64 and RVV FP64 add,
multiply, and fused multiply-add on the accepted Saturn image. Vector cases use
`SEW=64`, `LMUL=1`, and active `VL=1..4`. Each operation is measured as one
dependency chain and as 2, 4, and 8 independent accumulator chains. This chain
count sweep is deliberate: four independent chains are not assumed to saturate
the unit. If cycles per operation continue to fall from 4 to 8 chains, add more
chains before claiming throughput saturation. Scalar reference rows are
separate and use the same chain counts.

The measured boundary begins immediately before the arithmetic loop. Every
accumulator feeds a result store, then `fence rw,rw` precedes the ending
`rdcycle`. That data dependency prevents an ending sample before the final
vector result is available to its store. Each empty-loop control has the same
chain-count-dependent number and width of result stores and the same fence.
Both raw and control-subtracted cycles are recorded; subtraction is diagnostic
because control and treatment still differ in their execution resources.

The CSV records requested and actual VL, iterations, chain count, predicted
ordinary FP execution groups per vector instruction (`ceil(VL * 64 / 128)`),
raw/control/adjusted cycles, cycles per FP operation, and cycles per active FP
element. It writes a row for every warmup and repeat, including failed and
skipped rows. A wrong output or VL marks that row ineligible for timing, but
does not stop later cases. A warmup failure skips that configuration's timed
repeats and the sweep proceeds to the next configuration. The process returns
nonzero after flushing the full CSV if any correctness check failed. A hardware
trap that terminates the guest cannot be caught by this userspace harness; the
manager should retain the incomplete CSV and classify that run as interrupted.

The summarizer retains row-level status, failure reasons, attempted/failed/
skipped repeat counts, and a correctness failure rate. It computes timing
statistics only from repeat rows marked both correctness-passing and
`timing_eligible=yes`; failed rows' cycle fields remain diagnostic and never
enter the timing distribution. Warmup rows are never timing samples.
The companion `summarize_fp_microbench.py` creates a JSON record with medians,
min/max, quartiles, median absolute deviation, input hashes, cycle-source
classification, and run provenance. For target data, pass the accepted image
identity and a unique manager guest-run ID. QEMU output must use
`--cycle-source qemu-functional-only`; its `rdcycle` values are not timing
results.

The expected group count is a falsifiable resource-demand prediction, not a
latency measurement or a GCC cost unit. Interpret dependent cases as latency
estimates and independent-chain cases as throughput estimates only after
counter access, repeat stability, completion boundary, and control overhead
have been checked on Saturn. Report scalar reference behavior separately.

Build with the pinned RISC-V toolchain:

```sh
make RISCV_CC=/path/to/riscv64-unknown-linux-gnu-gcc \
  OUT=/private/output/fp-rvv-microbench
```

Inspect disassembly for scalar `fadd.d`/`fmul.d`/`fmadd.d`, vector
`vfadd.vv`/`vfmul.vv`/`vfmacc.vv`, and the `vsetvli` e64,m1 setup. Run the
batch under RVV QEMU as a correctness check only. For hardware, stage this
binary into one guest on the accepted image after fresh preflight finds an idle
compatible worker. Do not touch a worker leased to Cactu. Keep raw target logs
and generated records outside Git; commit only sanitized code and summaries.

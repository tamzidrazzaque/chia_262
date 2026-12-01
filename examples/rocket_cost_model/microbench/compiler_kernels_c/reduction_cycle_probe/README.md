# Compiler-generated reduction cycle probe v1

This is a small target-cycle wrapper for \`reduce_sum\` and
\`scalar_transfer_sum\` from the parent C suite. It includes
\`../bench.c\` directly, renaming only the original \`main\`, so the measured
kernel source is not copied or edited. It builds scalar, Rocket-tuned, and
Saturn-tuned binaries with the same RVV legality/scalable-vector settings as
the parent suite.

## Measurement protocol

The defaults are 2,048 calls per sample and seven samples per kernel and
binary. The executable first calls the parent suite's correctness \`main\`, so
the arrays are initialized and all outputs are checked before sampling.

For \`reduce_sum\`, each call stores its sum to \`uout[0]\`; the harness reads and
accumulates that result before the end counter read. That data dependency
requires the reduction result and its store to be available. For
\`scalar_transfer_sum\`, the returned scalar feeds the accumulating checksum.
Both measurement loops have a \`fence rw,rw\` before the starting \`rdcycle\` and
before the ending \`rdcycle\`, plus a compiler memory barrier in each loop
iteration. The hardware fence orders memory operations; the result dependency
is what ties the vector reduction to the ending measurement.

Each trial reports:

- \`raw_cycles\`: target cycles for the kernel loop, including loop/control,
  result consumption, and two counter reads;
- \`control_cycles\`: the same repetition and result-accumulation loop without
  the kernel call;
- \`adjusted_cycles\`: raw minus control, which is only a diagnostic estimate;
- per-call raw and adjusted values.

Raw values are the primary record. Control subtraction is not a pure
instruction cost and may magnify noise or differ in cache/pipeline behavior.
Keep raw and adjusted columns separate, compare within one FireSim boot where
possible, and report repeat variation. QEMU \`rdcycle\` output is for protocol
validation only; it is not performance data.

The harness checks that every repeated result equals the expected sum. A zero
measurement is treated as a correctness/counter-read failure. The control
loop does not include call overhead; therefore adjusted cycles still include
the function-call/return path and should not be interpreted as isolated
vector-instruction latency.

## Build and functional check

\`\`\`sh
make RISCV_CC=/path/to/riscv64-unknown-linux-gnu-gcc \\
  OUT_DIR=/tmp/saturn-reduction-cycle-probe-v1 all
make RISCV_CC=/path/to/riscv64-unknown-linux-gnu-gcc \\
  QEMU=/path/to/qemu-riscv64 OUT_DIR=/tmp/saturn-reduction-cycle-probe-v1 check
\`\`\`

\`make check\` runs all three static binaries under QEMU with VLEN=256. It only
checks correctness; do not compare the displayed cycle values across variants.
The Makefile also saves assembly and vectorizer diagnostics outside the
repository.

No hardware dispatch or timing claim is included. Before a FireSim run, bind
the three ELF hashes to a generic workload manifest, verify target
\`rdcycle\` semantics and worker preflight, then collect the raw CSV output.
The existing SPEC-specific manager adapter cannot admit these binaries; a
small separate generic intake is required.

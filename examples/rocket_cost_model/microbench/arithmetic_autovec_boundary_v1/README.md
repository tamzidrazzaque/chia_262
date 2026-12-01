# Arithmetic autovectorization boundary kernels

This suite provides compiler-generated C cases between the direct-assembly
microbenchmarks and full workloads. It sweeps compile-time trip counts 2, 4,
8, 16, 32, and 64, with N=128 reserved as a separate held-out check. For
each N, it builds a scalar control, stock Rocket-tuned auto-vectorized code,
and Saturn-tuned auto-vectorized code from the same source and with the same
RVV scalable ISA settings.

Kernels cover FP add, multiply, multiply-plus-add, a four-operation mixed FP
chain, integer add/multiply, and unsigned integer divide. The mixed chain
holds memory traffic fixed while increasing arithmetic work. Divide inputs
are nonzero and correctness checks compare against the operation actually
executed. The outputs are checked at program exit.

```sh
make RISCV_CC=/path/to/riscv64-unknown-linux-gnu-gcc
make run RISCV_CC=/path/to/riscv64-unknown-linux-gnu-gcc \
  QEMU=/path/to/qemu-riscv64 SYSROOT=/path/to/sysroot
make heldout RISCV_CC=/path/to/riscv64-unknown-linux-gnu-gcc HELDOUT_N=128
```

Assembly and vectorizer diagnostics are emitted per N under `OUT_DIR` (default
`/tmp/saturn-arithmetic-autovec-boundary-v1`). Compare the actual loop body,
vector setup, arithmetic instructions, and scalar cleanup in addition to
vectorizer remarks. `vdivu.vv` is a legal RVV unsigned vector divide; do not
assume division remains scalar. The ISA is unchanged across variants.

This is a code-generation and correctness screen, not a performance result.
It has no target-cycle harness. Do not use QEMU runtime as performance
evidence. Before any Saturn timing, bind compiler/cc1 and executable hashes,
inspect assembly and vectorizer traces, validate scalar/vector outputs, and
run a predeclared subset with repeated target-cycle measurements. Keep raw
cycles and any control-adjusted figures separate. The held-out trip count
must not be used to tune coefficients before evaluating the selected profile.

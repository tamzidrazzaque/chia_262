# Indexed setup sensitivity, V2

This ordinary C diagnostic evaluates the integrated V2 compiler's existing
`indexed_setup_per_vector_op` coefficient. It uses two native indexed gathers
and one FP addition per loop iteration, making the indexed path compete with a
nontrivial scalar body. It does not use explicit RVV intrinsics.

The baseline is the V2 experimental profile (setup=1); setup=2 is an isolated
CHIA-proposed numeric candidate. Both runs use identical compiler source,
flags, and kernel semantics. `run-local.sh` builds N=8,16,32,64 static ELFs,
records vectorizer reports and detailed dumps, and runs each ELF under QEMU's
VLEN=256 vector CPU with a full-array oracle. QEMU is correctness-only.

In the tested compiler, the indexed kernel is scalar for both settings at
N=8 and N=16. At N=32 and N=64, setup=1 emits VLA `vluxei64.v` gathers,
`vfadd.vv`, and a vector store; setup=2 emits scalar indexed loads, `fadd.s`,
and stores. All eight QEMU oracles pass. The change demonstrates an actual
profitability boundary, but does not show which decision is faster on Saturn.
Treat setup=2 as an experimental ablation until target measurements and broader
regression checks are complete.

Reproduction requires the existing V2-capable compiler and RISC-V toolchain:

```sh
run-local.sh XGCC GCC_TOOLCHAIN_DIR QEMU_RISCV64 OUTPUT_DIR
```

For example, pass the current build's `gcc/xgcc`, the matching GCC 15.1
RISC-V toolchain directory, and QEMU 8.2.2. Keep build outputs on scratch.

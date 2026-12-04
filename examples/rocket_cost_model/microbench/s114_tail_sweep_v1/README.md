# s114-shaped partial-vector tail sweep

This correctness-only target diagnostic narrows the earlier explicit-intrinsic
sequence test. It keeps the same s114-shaped strided column load, contiguous
row load, FP32 vector add, and in-place row store, but sweeps outer counts 40
through 55. At e32m1 this crosses all VLEN256 tail residues (0–7) and all
VLEN128 residues (0–3), including repeated full vector iterations followed by
a partial final vector. Every case compares the full 64x64 state to a scalar
oracle. It emits main-entry, per-count start/result, and final completion
markers to stdout and `/dev/console`; timing is disabled.

The previous fixed-48 probe had no tail: 48 is divisible by VLMAX 8 and 4.
Both that probe and this sweep pass QEMU at VLEN128/256. The tail sweep has not
yet run on Saturn, so it does not explain the earlier s114 mismatch. A target
failure here would implicate this explicit sequence plus tail handling, but
would not by itself prove a hardware defect or establish the cause of the old
TSVC timeout. A target pass would still leave compiler-generated register
allocation and full triangular loop interactions open.

The fixed generic-C contract is
[`s114-tail-sweep-v1.json`](../generic_c_lane_v1/s114-tail-sweep-v1.json).
It is one-role, correctness-only and emits zero timing rows. The source and
ELF hashes, QEMU validation, and bundle SHA are recorded in
[`s114-tail-sweep-v1.json`](../../hardware_review/characterization/s114-tail-sweep-v1.json).

The local build used the existing GCC 15.1 Saturn compiler and SPEC RISC-V
static runtime (no compiler or runtime rebuild):

```sh
riscv64-unknown-linux-gnu-gcc \
  -B/home/eecs/trazzaque/spec2017-research/toolchain/bin/ \
  -B/home/eecs/trazzaque/spec2017-research/toolchain/lib/gcc/riscv64-unknown-linux-gnu/15.1.0/ \
  -O2 -static -march=rv64gcv_zvbb -mabi=lp64d \
  -mtune=saturn-refv256d128 -mrvv-vector-bits=scalable \
  -fno-tree-vectorize -fno-tree-slp-vectorize \
  -o s114-tail-sweep s114_tail_sweep.c
```

The fixed guest contract runs one ELF and checks the same 16 trip counts on the
accepted VLEN256 target. The local QEMU cross-check uses VLEN128 and VLEN256;
its cycle readings are not timing evidence.

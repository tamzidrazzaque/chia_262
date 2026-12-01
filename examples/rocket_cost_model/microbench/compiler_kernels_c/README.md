# Compiler-facing arithmetic and data-movement kernels

This suite complements the existing direct-assembly FP, DIV/REM, and slide /
gather characterization. It uses compact C loops to expose GCC decisions and
does not dispatch hardware or claim operation latency.

## Kernels

`bench.c` contains FP64 add, multiply, and multiply-plus-add loops; unsigned
integer add, multiply, and divide; an integer reduction; a one-element shift;
an indexed gather idiom; and a reduction returned through a scalar ABI result.
Inputs are deterministic, each result is checked against a scalar expression,
and vectorization is deliberately left to GCC. `int_div` lets us inspect GCC's
choice for RVV unsigned vector division (`vdivu.vv`). The divisor is
`ub[i] | 1u`, and correctness is checked against that same expression. The
shift and gather
idioms are only candidates for compiler recognition: assembly must establish
whether GCC emits slides/gathers or chooses scalar/vector memory operations.

The build creates three variants from the exact same translation unit:

* `scalar`: Rocket tune, with loop and SLP vectorization disabled and
  loop-to-`memcpy` pattern formation disabled. The latter keeps the shifted
  copy as a scalar-control loop instead of letting a library-copy lowering
  reintroduce vector memory operations outside the vectorizer.
* `rocket`: ordinary auto-vectorization with `-mtune=rocket`.
* `saturn`: ordinary auto-vectorization with `-mtune=saturn-refv256d128`.

All variants use `-march=rv64gcv -mabi=lp64d -mrvv-vector-bits=scalable`.
The ISA and scalable-vector semantics remain identical; only the tune choice
and scalar-control vectorizer flags differ. The build writes binaries, assembly,
and GCC vectorization diagnostics to `/tmp/saturn-compiler-kernels-c` by
default. Override `OUT_DIR` for another private output directory.

## Local validation and inspection

```sh
make RISCV_CC=/path/to/riscv64-unknown-linux-gnu-gcc
qemu-riscv64 -L /path/to/riscv-sysroot /tmp/saturn-compiler-kernels-c/scalar
qemu-riscv64 -L /path/to/riscv-sysroot /tmp/saturn-compiler-kernels-c/rocket
qemu-riscv64 -L /path/to/riscv-sysroot /tmp/saturn-compiler-kernels-c/saturn
```

Use disassembly or the generated `.s` files to check actual instructions and
loop shape. `*.vec.txt` records loop-vectorizer decisions. In particular,
check for `vfadd.vv`, `vfmul.vv`, `vfmacc.vv`, integer `vadd` / `vmul`,
`vredsum`, and any slide/gather instructions. The C source does not guarantee
that GCC will select a given RVV instruction.

QEMU is a functional check only. This suite contains no `rdcycle` timing
boundary and does not replace the existing direct-assembly hardware
characterization. Do not treat a vectorization count as a performance result.

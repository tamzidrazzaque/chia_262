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
`timed_boundary.c` wraps these same noinline kernels with a target `rdcycle`
measurement harness. It runs the original correctness oracle, warms each
kernel, then collects five samples of 512 invocations per kernel. It rotates
kernel order and alternates treatment/control order. The treatment and control
go through the same noinline measurement function and indirect-call loop; the
control's function body is an empty `ret`. The harness records raw, control,
and signed control-subtracted cycles. An ending `fence rw,rw`, volatile reads
from both output arrays, and then the ending `rdcycle` form the same boundary
for both paths. Raw cycles are primary; subtraction is diagnostic because an
empty-call control does not model all interactions in the kernel.

Build the matched same-source pair with the exact parent and candidate
compiler drivers, recording their `-B` paths and hashes:

```sh
make timed \
  PARENT_CC=/path/to/parent/xgcc \
  CANDIDATE_CC=/path/to/candidate/xgcc \
  PARENT_BFLAGS='-B/path/to/parent/gcc/ -B/path/to/toolchain/lib/gcc/riscv64-unknown-linux-gnu/15.1.0/ -B/path/to/toolchain/lib/' \
  CANDIDATE_BFLAGS='-B/path/to/candidate/gcc/ -B/path/to/toolchain/lib/gcc/riscv64-unknown-linux-gnu/15.1.0/ -B/path/to/toolchain/lib/'
```

The corrected matched N=64 pair uses `noipa` on the shared measurement helper
so the compiler cannot specialize away the control loop. Disassembly confirms
both paths use the same retained indirect-call loop. The pair passes QEMU
correctness at VLEN256 and emits all 35 expected rows. The fixed manager
contract is
[`arithmetic-autovec-boundary-cycle-v2.json`](../generic_c_lane_v1/arithmetic-autovec-boundary-cycle-v2.json).
QEMU `rdcycle` values are functional-only and must never be used as performance
data. No Saturn timing has been collected yet. The private pair and transcripts
are under `/scratch/trazzaque/Corey/vls-timed-saturn-make-target-r4-20261202/`.
The N=128 held-out trip count must not be used to tune coefficients before
evaluating the selected profile.

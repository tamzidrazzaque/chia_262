# Direct-strided generalization batch

A correctness-checked, timed held-out batch for the direct-strided request-cost
proposal. It varies byte stride (64 and 512), trip count (8/16/32), and the
number of strided loads (one or two). It does not reuse the 176-byte training
kernel. The kernels and scalar harness are separate translation units; the
harness is built without loop or SLP vectorization so the role's kernel code is
the compiler treatment under study. The fixed roles are scalar Rocket, stock
Rocket RVV, Saturn request=1, and Saturn request=2, with issue cost fixed at 0.

The 128-call treatment is measured five times per kernel with alternating
no-op/treatment order. `fence iorw,iorw` brackets each `rdcycle` read. Raw
cycles are primary; control subtraction is diagnostic. The complete output
array and repeated return value are checked after each treatment sample. QEMU
checks all cases at VLEN128 and VLEN256; its cycle values are discarded as
performance evidence. Saturn `rdcycle` semantics remain unverified, so target
measurements are exploratory.

The local compiler trace shows that request=2 adds eight GCC cost units for
each direct-strided memory operation in this tested mode: the one-load loop's
vector-body cost rises 18 to 34 against scalar cost 3; the two-load loop rises
27 to 51 against scalar cost 5. Request=1 keeps all nine loops vectorized;
request=2 makes GCC scalarize all nine. This is a precise compiler boundary,
not a prediction that scalar wins at every stride or application. Compare
each result against its immediate parent and retain the 64/512-byte patterns
as held-out evidence until target measurements are collected.

Build a private bundle without touching FireSim:

```sh
python3 build.py \
  --gcc /path/to/saturn-gcc \
  --objdump /path/to/riscv64-unknown-linux-gnu-objdump \
  --qemu /path/to/qemu-riscv64-static \
  --static-support-prefix /path/to/compatible-riscv-toolchain \
  --out /scratch/path/to/new-output-directory
```

The generated `bundle/manifest.json` is fixed by
`generic_c_lane_v1/direct-strided-generalization-v1.json`; generated program
ELFs and QEMU cycle output stay in private scratch. Hardware execution requires
the reviewed adapter, a fresh platform-bound preflight, and a new stage. Never
reuse a consumed stage or dispatch through raw FireMarshal commands.

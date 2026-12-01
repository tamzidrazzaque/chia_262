# Integer divide/remainder vectorization reachability

## Result

The pinned width-only GCC package auto-vectorizes the ordinary unsigned
32-bit array loop in [`u32-divrem-probe.c`](u32-divrem-probe.c) under the
Saturn target flags. The vectorizer dump records the division and remainder
each as one `vector_stmt` with abstract cost 1. Disassembly contains
`vdivu.vv` and `vremu.vv`; the loop uses e32,m1 with VL4. The executable
passed its scalar-reference comparison under QEMU configured for VLEN256.

This proves GCC reachability and QEMU functional correctness for this probe.
It does not establish Saturn FPGA correctness, latency, throughput, or a
useful GCC cost value. No hardware run or cost-model modification was made.

## Provenance

- GCC revision: `1b306039ac49f8ad91ca71d3de3150a3c9fa792a`.
- GCC package: existing V5 width-only package, compiler SHA-256
  `75b8c7996abb97818220f316978f43996fc7b62c10d6ab20c2933943505fa7a3`.
- Flags: `-O3 -march=rv64gcv_zvbb -mabi=lp64d`
  `-mtune=saturn-refv256d128 -mrvv-vector-bits=scalable`.
- Probe SHA-256: `bda516a0bb36fb878ddf2c671381a30562db44294e05d0c5205c72b46cf37e49`.
- Local vectorizer dump SHA-256: `e79360494a54867a93776185f48d9e7fc5857a4dd307b69ac1288b8e9f8c83b2`.
- Local ELF SHA-256: `5da986b6e9ef98c6c9f8f19251ea4407864a593afe8becf87d1b5a48756a721d`.

The ELF and dump remain in private temporary storage; licensed SPEC files are
not involved.

## Next experiment

The codegen reachability gate is now passed. Before proposing a model change,
characterize scalar and vector DIV/REM separately. Begin with unsigned e32
and e64 at VL1/2/4, a dependent chain, and 1/2/4 independent chains, with
scalar `divu`/`remu` controls. Then add signed cases after their correctness
checks. Saturn's RTL routes vector DIV/REM through Rocket MulDiv elementwise,
so the central hypothesis is different from ordinary DLEN128 grouped
arithmetic; hardware timing is needed to test the likely cost distinction.

# Initial compiler/QEMU screen

Screened N=2, 4, 8, 16, 32, and 64 for scalar-control, `-mtune=rocket`, and
`-mtune=saturn-refv256d128` builds. All 18 executables passed under QEMU 8.2.2
with `rv64,v=true,vlen=256,elen=64`. The held-out N=128 case was neither built
nor run.

The existing GCC 15.1.0 cross compiler supports both tune names. For every N,
the Rocket and Saturn ELF hashes and generated assembly hashes are identical.
Thus the current Saturn tune produced no code-generation change for these
kernels; this screen identifies the compiler's existing decisions rather than
demonstrating a Saturn-aware improvement.

The vectorizer reports no loop-vectorized kernel at N=2, but SLP combines
two-element basic blocks into 16-byte vectors. At N=4 through 32, the seven
kernel loops are vectorized using fixed 16-byte vectors; their e64,m1 setup
uses AVL=2. At N=64, the seven loops use scalable vectors with runtime AVL.
With VLEN=256, e64,m1 VLMAX is four elements. Generated arithmetic includes
`vfadd.vv`, `vfmul.vv`, `vfmadd.vv`, `vdivu.vv`, `vadd.vv`, and `vmul.vv`.

This is correctness and code-generation evidence only. QEMU timing is not
performance evidence, and no FireSim measurement was made. The complete source,
compiler, QEMU, executable, assembly, vectorizer-report, and correctness hashes
are recorded in `initial-screen-provenance.json`; generated artifacts are retained outside the repository; local paths are omitted.

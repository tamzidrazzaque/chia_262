# Comprehensive V2 mixed ordinary-C batch

This fixed standalone batch is being prepared to connect the integrated V2
compiler profile to target feedback. It combines ordinary C loops for FP32
division, contiguous add/store, direct-strided stores with a 176-byte stride,
indexed gather-plus-add, and FP32 reduction. The compiler sees separate
no-inline kernel functions and the ordinary C loops; no RVV intrinsics are
used. A separately compiled, vectorization-disabled driver performs full-array
oracles before and after timing. Each executable has a target counter-scale
gate, a result readback and ordered timing boundaries. These produce exploratory
`rdcycle` observations, not certified target-cycle claims.

The batch also includes the original portable TSVC s112 body: LEN=32000,
`3*10` descending passes, its original initializer, and original no-op dummy
call. The selector, unrelated TSVC kernels, and explicit RVV reference
intrinsics are absent. This is a modified standalone harness, not an
unmodified standardized-suite run.
The original portable TSVC archive license is included in `LICENSE.txt`.

The matched roles are external stock GCC, V2-base parent controls,
Integrated-V1 settings replayed on the V2 compiler, V2 primary, all-implemented
diagnostic, contiguous-store extra-beat=4, and FP divide element=8. The two
replayed profiles are attribution references, not historical compiler builds.
QEMU validates correctness only. No target binary is accepted until its
manifest binds source, compiler/profile, flags, ELF hashes and QEMU oracle
results.

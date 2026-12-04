# Portable TSVC s000 extraction

This is a diagnostic execution path for one ordinary C TSVC kernel. The loop
body is extracted from UoB-HPC/TSVC_2 `src/tsvc.c`, commit
`911fc639b933df38a7728477ce4b2e68e9c8eeff` (the repository describes itself as
the updated C version based on the original TSVC C benchmark). It contains no
RVV intrinsics, reference kernels, unrelated TSVC loops, or runtime loop
selector. Source license is retained in `LICENSE.txt`.

`kernel_s000.c` retains the original `s000` computation and calls the original
external `dummy` function. The harness changes are limited to: (1) replacing
the original wall-clock boundary with the lane's `rdcycle` boundary, (2) writing
progress markers outside that boundary, (3) using the original s000 input
initialization (`a[i]=i+1`, `b[i]=i+2`), and (4) checking every output element
against an independent scalar oracle after timing. `PREFAULT` performs one
untimed warm-up invocation, matching the TSVC-RVV pilot's warm-up behavior.
The loop bound is 2 * 10 iterations rather than upstream's 2 * 100000 so this
is a bounded correctness/runtime pilot, not a standardized TSVC result.

The kernel, support, driver and `dummy` are separate translation units. Only
the kernel translation unit changes between scalar-only, stock Rocket-tuned,
and Saturn-tuned compiler roles. `stock` and `saturn` may produce identical
ELFs; those roles are retained as a negative control when that occurs. QEMU is
used only for correctness and marker validation, never for timing.

The expected full-array FNV-1a result for this seed/size is recorded in the
fixed generic-C manifest. Target cycles are exploratory until counter-boundary
and independent-boot validation pass. This extracted-kernel harness is not a
replacement for the suite; it is intended to distinguish TSVC-RVV harness or
reference-path problems from execution of the original portable C kernel.

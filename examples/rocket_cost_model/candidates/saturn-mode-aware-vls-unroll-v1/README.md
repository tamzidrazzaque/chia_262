# Mode-aware VLS unroll estimate: local prototype

## Question

The current Saturn DIV trace showed GCC preferring a fixed-width VLS loop
because it estimated that the loop could be completely unrolled. The estimate
used the likely VF for scalable costing, even though the competing VLS mode
used a smaller fixed lane count. This prototype asks whether using the target's
minimum-width estimate for the VLS comparison removes that mismatch.

The change is in `mode-aware-vls-unroll.patch`. It affects only the VLS-versus-
VLA unrolling heuristic. It does not alter ISA legality, vector modes, or
runtime VL behavior. If the minimum VF is unavailable, it falls back to the
existing estimate; if neither estimate is positive, the heuristic is skipped.

## Matched local result

The patched GCC 15.1 build compiled the same arithmetic boundary kernel for
Rocket and Saturn tune values at N=2, 4, 8, 16, 32, 64, and held-out N=128.
All 14 binaries passed the QEMU correctness oracle at VLEN256. QEMU results are
correctness checks, not timing results.

At N=64, the existing Saturn vectorizer trace had scalable VF4 and VLS VF2.
The old heuristic used likely VF4, estimated 64/4=16 VLS iterations, and
preferred VLS at the default peel threshold of 16. Assembly therefore used
`vsetivli ...,2,e64,m1`, iterating 32 times. The patched trace reports the
minimum-width VLS VF2; 64/2=32 iterations exceeds the threshold, so the VLS
preference is not activated. Saturn selects the scalable `RVVM1DI` loop and
uses runtime AVL. At VLEN256/e64/m1, the runtime VL is four, yielding 16 loop
iterations.

That mode-choice change affects all seven noinline arithmetic kernels at
N=64: FP add, multiply, FMA and chain4, plus integer add, multiply and divide.
The arithmetic opcodes and per-operation GCC unit costs are unchanged. This is
a VLS/VLA heuristic correction, not an opcode-specific DIV model. The candidate
Rocket and Saturn N=64 ELF files are byte-identical. Across N=2–64, the patched
Rocket `.text` matches its prior control for every trip count. Saturn's hot
kernel functions match their previous output through N=32; `main` differs at
N=32. N=128 was held out of the calibration sweep and passed correctness after
the rule was frozen.

The mode change gives fewer vector-loop iterations at N=64, but it does not
establish lower hardware cycles. A VL4 DIV still services four elements, and
Saturn's vector DIV path is iterative; reduced instruction/branch count may
not translate into a proportional cycle reduction. For ordinary e64 arithmetic,
VL2 gives one 128-bit execution group per vector operation, while VL4 needs two;
over 64 elements the nominal group demand is therefore unchanged (32 groups)
while the loop body executes half as many times. The VLS form sets VL once
before its loop; the VLA form issues `vsetvli` inside each iteration and has
additional dynamic-VL/pointer bookkeeping. These effects can offset the reduced
branch/operation count. No FireSim task has yet produced a performance result.

## Matched timing pilot prepared

A separate per-kernel `rdcycle` harness now builds both the current-profile
parent and mode-aware candidate at N=64 with the same source, flags and
measurement code. The timing helper is shared by treatment and control; the
control makes an indirect call to an empty `ret` function, then uses the same
fences and volatile reads of both output arrays. It collects five samples of
512 calls for each of seven kernels, rotates kernel order and alternates the
within-binary control/treatment order. Raw target cycles are primary; empty
call subtraction is diagnostic only. An independent review found that the
first v1 build allowed GCC to specialize the helper and remove the control
loop. That pair was not sent to hardware; its adjusted cycles are invalid as
an overhead estimate. The v2 source marks the shared helper `noipa`, and its
generated ELFs retain the same indirect-call loop for treatment and control.
The exact v2 manifest, compiler and ELF hashes are in
[`mode-aware-vls-timed-pair-20261202-r5.json`](../../hardware_review/characterization/int-divrem-v1/mode-aware-vls-timed-pair-20261202-r5.json).

The fixed manager contract and strict row validator are
[`arithmetic-autovec-boundary-cycle-v2.json`](../../microbench/generic_c_lane_v1/arithmetic-autovec-boundary-cycle-v2.json).
The v1 contract and binaries remain preserved as superseded evidence. The
designated coordinator confirmed that no image build or dispatch occurred for
v1. No QEMU cycles are performance data, and no Saturn result exists yet.

## Build and evidence

The compiler was built in an isolated scratch source overlay and build tree;
the shared compiler source/build and FPGA image were not modified. GCC source,
compiler, workload, artifact hashes, flags, loop traces and limitations are in
[`mode-aware-vls-unroll-v1.json`](mode-aware-vls-unroll-v1.json). Full binaries,
QEMU logs, vectorizer dumps, assembly, and build logs remain outside Git at
`/scratch/trazzaque/Corey/gcc-vls-modeaware-candidate-20261202/`.

The implementation uses the existing target hook with `POLY_VALUE_MIN`. This
is behaviorally distinct from the current Saturn likely-width hook. Generic
Rocket's min/likely estimates coincide in the tested configuration, and its
code section stayed identical. Other RVV configurations with differing
minimum and likely estimates remain untested; do not generalize the result to
them without a matched build/codegen check.

## Next decision

This is a correctness- and codegen-qualified candidate, not yet a hardware
candidate. Before target evaluation, verify the worker admission/preflight
state and use the existing accepted image and cycle-capture path. Measure this
candidate against the matched Saturn control, then decide whether a
DIV/REM-specific service-cost experiment is warranted. Do not infer a GCC cost
unit from the historical one-sample DIV microbenchmark.

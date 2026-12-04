# s114 tail-boundary diagnostic v2

This is a correctness-only explicit-RVV reproduction of the s114-shaped
strided-load / contiguous-load / FP-add / strided-store loop. It runs the
full 64x64 in-place triangular matrix against a scalar oracle for outer counts
56 through 63, the partial-vector boundary approaching the known N=64 hardware
mismatch. Each case emits ordered guest progress markers. It contains no cycle
timing.

The fixed bundle contract is
[`s114-tail-sweep-v2.json`](../generic_c_lane_v1/s114-tail-sweep-v2.json).
The local ELF passed all cases under QEMU at VLEN128 and VLEN256. This does not
establish Saturn correctness and does not exercise GCC scheduling or register
allocation. It is a discriminating input to a future fresh, guarded hardware
correctness run; do not reuse consumed s114 stages. See
[`s114-tail-boundary-qemu-20261204.json`](../../hardware_review/characterization/s114-tail-boundary-qemu-20261204.json)
for hashes and inference limits.

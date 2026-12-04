# TSVC-RVV first-kernel correctness screen

The pinned upstream translation unit was executed through five original
selectors under QEMU using the four existing `pilot10` role ELFs: scalar, stock
GCC, Saturn GCC, and profitability bypass. Each kernel was invoked with its
paired upstream `_ref` selector using `--init_mode=custom_seed=17`. All four
processes exited zero; each primary/reference checksum pair matched exactly,
and each primary checksum matched across the four compiler roles.

| Kernel | Coverage represented | Result |
|---|---|---|
| `s000` | Contiguous FP32 add | Primary/ref and all roles agree |
| `s1111` | FP32 arithmetic with stride-2 output store | Primary/ref and all roles agree |
| `s112` | Reverse traversal / recurrence | Primary/ref and all roles agree |
| `s122` | Induction/stride and cleanup-path behavior | Primary/ref and all roles agree |
| `s31111` | Reduction | Primary/ref and all roles agree; the separate full reduction oracle remains the stronger result check |

This is correctness screening only. The binaries were built with the existing
`TSVC_ITERATIONS=10` pilot configuration from upstream
`70718d5eaf03e8112be95d1f7439f81278f13881`; the exact per-role ELF and source
hashes are in
[`first-kernel-qemu-screen-20261204.json`](first-kernel-qemu-screen-20261204.json).
The stdout header's `InstCount` column is stale: its values are QEMU-emulated
cycle reads and are explicitly excluded as performance data. This comparison
does not yet include a 28-parameter numeric-only role or the integrated CHIA
candidate, and checksum equality is not a full-array oracle for every kernel.

Private raw stdout/stderr and hashes are under
`/scratch/trazzaque/Corey/tsvc-first-kernel-screen-20261204/`; its manifest
verifies the files. The binary source remained in the private pinned overlay;
no upstream source or evaluation kernel was manually vectorized.

Next: stage a short target batch with explicit guest/kernel progress. First
use the corrected cycle brackets and retain a pre-timing scale gate; use
per-kernel outputs and reference selectors for correctness. Keep these four
kernels as the first validation set, not as unseen held-out kernels.

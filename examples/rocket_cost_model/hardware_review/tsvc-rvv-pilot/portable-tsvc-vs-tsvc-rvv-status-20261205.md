# Original portable TSVC versus TSVC-RVV: current evidence

## Question

Are the observed target failures caused by the TSVC-RVV implementation, or do
they also occur with standalone kernels extracted from original portable C?
The diagnostic compares original kernel bodies compiled as ordinary C, with
vectorization disabled for the scalar role and GCC auto-vectorization enabled
for the vector roles. It excludes explicit RVV reference functions and the
suite-wide selector from those standalone executables.

## Evidence

| Path / kernel | Target observation | What it establishes |
| --- | --- | --- |
| Original portable s000, worker 2, sample 1 | Scalar and stock auto-vectorized roles both entered the standalone runner, passed the full-array oracle, and shut down cleanly. The exact source and both roles were used. | Ordinary C with a genuine scalar role can execute correctly on Saturn. One successful sample is not a reliability estimate. The single-sample cycle ratio is exploratory; the cycle-boundary method is not certified. |
| Original portable s000, worker 1, sample 008 | Linux illegal-instruction panic before user workload entry. | A failure can occur before standalone original C starts; no s000 correctness/timing conclusion from this attempt. |
| Original portable s111, worker 2, sample 1 | Linux illegal-instruction panic before runner entry. | No kernel correctness or timing result. |
| Original portable s112, worker 2, sample 1 | Linux fatal exception before workload dispatch. | No kernel correctness or timing result. |
| Original portable s112, worker 1, sample 2 | Linux fatal exception before workload dispatch; same guest uptime (0.765617 s), panic text, EPC symbol, cause, and bad address as worker-2 sample 1. | The failure is not contingent on the TSVC-RVV selector or explicit intrinsic references. It is strong evidence of a common early guest/Linux failure, but does not identify its root cause. |
| TSVC-RVV selector pilot, s000/s112 | Exact manifest argv selected the requested pair under QEMU. Saturn emitted additional kernel starts after the requested pair and then faulted. | There is a target-only selector/execution anomaly, but it is not enough to attribute pre-workload Linux panics to TSVC-RVV. |

The original s000 target record is
[`original-portable-s000-target-20261204.json`](original-portable-s000-target-20261204.json).
The s111 and s112 failure records and private evidence pointers are in this
directory. The s112 worker-1 attempt is summarized in
[`original-portable-s112-worker1-target-20261205.json`](original-portable-s112-worker1-target-20261205.json).

## Scalar baseline quality

The original portable s000 and s112 scalar kernels are compiled from ordinary
C with GCC loop and SLP vectorization disabled for the kernel translation
unit; neither source has explicit RVV references. The s000 target record
verifies that its scalar ELF contains no RVV instructions. The s112 local
screen confirms the scalar kernel body has no RVV instructions and all three
ELFs pass the QEMU full-array oracle. This removes a real confound in the
earlier TSVC-RVV “scalar” role, whose binary still contains and executes
explicit RVV `_ref` functions. It does not establish that the rest of the
original suite is more reliable.

## Decision

Use standalone original portable-C kernels as a parallel, minimal diagnostic
path and continue expanding it with short kernels. Do not yet replace
TSVC-RVV as the primary standardized evaluation suite. Current original-C
hardware evidence consists of one complete successful kernel sample and
multiple guest failures before workload entry; there is no matched successful
TSVC-RVV target baseline for s000. Retain TSVC-RVV for standardized coverage
while treating its selector anomaly as an independent correctness issue.

For each next kernel, keep the upstream loop and initialization semantics,
use fresh scalar and GCC-auto-vectorized processes, and verify the full
modified array after the timed section. The runner should emit separate
runner-entry, kernel-entry, kernel-exit, oracle-pass, and clean-shutdown
markers. A simulator footer or whole-boot cycle count is not evidence that the
kernel ran.

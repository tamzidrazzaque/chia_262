# Original portable TSVC versus TSVC-RVV: isolated s000 diagnostic

## Question

The earlier TSVC-RVV failures could come from its selector/reference harness,
its kernel implementation, or the platform. This diagnostic separates the
portable C kernel from the suite runtime. It does not yet show which path is
more reliable on Saturn because no hardware workload has launched.

## Source and semantic match

The portable benchmark archive came from the Internet Archive snapshot of the
Polaris/UIUC TSVC distribution. Its archive SHA-256 is
`16eab09e049c397c8f8f8ec1ac00df0e620c185b82c7549ea8e59de71506d785`; original
`tsc.c` SHA-256 is
`198f1dde8ef609f4404045980c1f748bd5a4f0fde786644ee0ef76f417aa238b`.

The original portable implementation at `s000` computes `X[i] = Y[i] + 1`
for 32,000 FP32 elements, repeated 20 times in this build. It initializes
`X[i]=1+i` and `Y[i]=2+i`. The pinned TSVC-RVV `s000` computes
`a[i] = b[i] + 1` for the same 32,000 elements and `BENCH_ITERS(2,1)` outer
iterations (20 with `TSVC_ITERATIONS=10`); its `s000` initializer sets
`a[i]=1+i` and `b[i]=2+i`. Thus operation, input values, extent, and iteration
count match; the output arrays have different names. Both produce `3+i`.

The isolated portable-C extraction keeps only the original kernel function,
its required initialization, and the original no-op `dummy` semantics. It
does not link the selector, other TSVC kernels, or `_ref` functions, and it
contains no explicit RVV intrinsic. Its performance harness adds progress
markers and a full-array oracle outside the measured body, and uses a bounded
`ntimes=10` rather than the original long benchmark count. The source and
license are retained at
[`tsvc_original_s000_v1`](../../microbench/compiler_kernels_c/tsvc_original_s000_v1/)
and the fixed bundle contract is
[`tsvc-original-s000-v1.json`](../../microbench/generic_c_lane_v1/tsvc-original-s000-v1.json).

## Compiler roles and local correctness

| Role | Compilation | Static code | Full-array QEMU result |
|---|---|---|---|
| Scalar | Stock GCC, loop and SLP vectorization disabled | No RVV instructions | Pass; FNV-1a `72cd2ffe2c0e38af` |
| Auto-vectorized | Stock Rocket-tuned GCC, normal vectorizer | RVV load/add/store | Pass; same FNV |
| Saturn-tuned | Saturn tune | Byte-identical to stock role | Same ELF; do not count as another run |

Exact ELF SHA-256 values are in the fixed manifest. The scalar source contains
ordinary C and has no explicit intrinsic reference. This is a genuinely
scalar-only executable for this test. QEMU is correctness screening only; its
cycle counts are not performance evidence.

## FireSim outcome and interpretation

The standalone original-source s000 guest was constructed from the accepted,
hash-locked Linux base and completed guarded infrasetup on worker 1. The exact
stage was `tsvc-original-s000-worker1-sample008-ff0ccc8e0`, workload
`saturn-generic-c-328bd805f400015874d70df9`, image
`328bd805f400015874d70df98352fbe32661d450bed615bb854bf7334c96af7d`. Its
plan SHA-256 is `8e24e8525f52575ad27401a4f8d3f53099a1a770251f2b6c2e5134dd04023fbc`.
The bundle manifest and both role ELF hashes are unchanged from the local
QEMU-valid contract above. The accepted bootbinary hash remained
`dbdf30cae7e8c88d3242c24a97591582686a0dbcc985b8b9cf34a72739673eb8`.

One guarded `runworkload` attempt was dispatched, then stopped using the
job-bound failure helper after it found exactly one matching accepted driver
and conclusive panic evidence. The saved UART is 15,968 bytes with SHA-256
`30a7f76fd76f991e9ec7d1936a8807308a878771ee52554b409da27349650b34`; the
failure receipt is `5880ab994ac5905d8469bd29478e1796bc3b9436769e1812c8a1cfb2fab7fa89`.
The compressed two-file evidence archive is
`ee96fa2973521869a19ce5e097818f3a2efa037cc4285b91e74cf92dac43bcb0`; its
members were extracted to a temporary private directory and both member hashes
matched the preserved originals. The FireSim manager log SHA-256 is
`6a9e499508544a6dc602e9a455898390c8f4691382f1a722a71a93bd9980b85a`.
These private files remain under the exact manager stage and run directory;
raw UART/log data are not committed.

The UART reached a Linux panic at approximately 0.368 seconds guest uptime.
It contains no `launching firemarshal workload`, `TSVC_ORIGINAL_PROGRESS`, or
benchmark-entry marker. The task completion receipt binds the exact stage and
has return code 1; no guest result or timing rows exist. A fresh read-only
postflight passed: worker 1 is idle, reservation released, accepted AGFI,
driver and SDK match, and 8,104,792,064 bytes were free. No second worker was
used.

The saved trap detail places the failure in Linux, not the benchmark: PID 60
(`rcS`) reports `Oops - illegal instruction`, EPC at
`do_raw_spin_unlock+0x88`, `badaddr=0x00000000000f0007`, cause 2, followed by
the `Fatal exception in interrupt` panic. The kernel had mounted and
remounted the FireSim block root (`EXT4-fs ... re-mounted`) just before the
trap. FireMarshal's workload launch and the benchmark's progress markers had
not appeared.

I compared the ext4 contents of this failed s000 rootfs against a previously
successful generic-C DIV/REM sample. Both images are 1 GiB and use the same
accepted bootbinary. These boot-path files are byte-identical in both images:
`/etc/inittab` SHA
`ad46146b6dd32b47213e5327f1bb2f962ef838a4b707ef7445fa2dbc9019b44f`,
`/etc/init.d/rcS` SHA
`1b8fd9159bda96d3355fa9a3aa4dbc160725184c88ee78bbfed30a15ebb9e466`,
`/etc/init.d/S10mdev` SHA
`f9253a25567b80579c278a65c8cb447e326bf53d285ba47daaa55297194df599`,
`/etc/init.d/S99run` SHA
`4ebce06409a204b18a77aea22a91a5f8c1ab3e9273275f1ce352a36197f4c098`,
and `/bin/busybox` SHA
`ebd61bbbbaf8b4b0db25c6714d775bccf8538a403bd82291921e69689ba8ea52`.
The generic runner and bundle manifest differ as expected
because they contain different workloads. Thus changed init-script or BusyBox
bytes do not explain this failure. The images ran on different workers and
have different full-rootfs hashes; worker-specific versus intermittent
kernel/FireSim behavior remains unresolved.

This result **does not show that portable TSVC works better than TSVC-RVV**,
and it does not implicate the portable s000 body: the guest failed before
either role entered `main`. It does establish that the current common Linux /
generic-C boot path can fail before workload launch, even with standalone
ordinary C and no explicit RVV reference. Consequently, the prior TSVC-RVV
timeouts/correctness concerns cannot be attributed solely to its multi-kernel
selector on the basis of this test. The root cause of this Linux boot panic
remains an independent platform-reliability issue; this benchmark attempt is
consumed and will not be retried.

There is also a guest-construction confound: this s000 image used the
contract's `locked-rootfs-overlay-v1` builder, not the inherited normal
FireMarshal image path used by earlier successful generic-C work. The panic
cannot yet be generalized to every generic-C guest. The right comparison is a
file-level rootfs/overlay/startup diff against the exact successful guest,
before deciding whether a fresh, reviewed construction path is worth testing.

Keep TSVC-RVV as the standardized suite for now. Continue the original
portable-C route as a cleaner compiler diagnostic, beginning with local
validation and additional original kernels; do not claim target evaluation or
replace the standardized suite until a guest reaches the workload markers and
comparable kernels complete correctly on Saturn.

## Reproduction and private artifacts

- Fixed contract and source hashes:
  [`tsvc-original-s000-v1.json`](../../microbench/generic_c_lane_v1/tsvc-original-s000-v1.json)
- Private archive and extraction: `/scratch/trazzaque/Corey/tsvc-original-download-20261204/`
- Private ELF/QEMU build evidence: `/scratch/trazzaque/Corey/tsvc-original-s000-build-20261204/`
- Private exact bundle: `/scratch/trazzaque/Corey/tsvc-original-s000-bundle-20261204/`
- Manager stage and receipts remain private; no raw UART or manager logs are
  committed.

# Original portable TSVC multi-kernel batch: local checkpoint

Date: 2026-12-05
Status: locally validated; worker-1 sample 1 completed but no role entered main, so no correctness or cycle result is valid.

## Why this batch exists

The original portable C TSVC path has shown both a successful s000 target run
and pre-workload Linux panics in other attempts. Earlier cross-worker attempts
used different guest rootfs images, so they do not establish whether failures
follow an image, worker, or boot environment. Repeating a one-kernel guest
would yield little information per boot. This fixed batch groups several
independent original-C kernels into one workload image while preserving
separate executables and oracles.

The batch contains only original portable C kernel bodies and the minimum
per-kernel support/driver code. It does not link the TSVC-RVV selector,
unrelated kernels, or explicit RVV reference intrinsics. Scalar roles use the
same RVV-capable ISA/ABI but disable GCC loop and SLP vectorization; stock roles
allow GCC auto-vectorization. The s112 Saturn-tuned role is retained to test
the compiler decision, but should only be compared with s112 stock. The three
kernels use different recorded GCC build identities, so do not aggregate
cycles or compare absolute cycles across kernels.

## Fixed executable set

| Kernel | Roles | Correctness oracle FNV-1a64 |
|---|---|---|
| s000 | scalar, stock | `72cd2ffe2c0e38af` |
| s111 | scalar, stock | `d77eb7b9980f04fc` |
| s112 | scalar, stock, Saturn | `33a276f986fd51c8` |

All seven ELF SHA-256 identities and compiler/source/flag bindings are in
[`tsvc-original-portable-batch-v1.json`](../../microbench/generic_c_lane_v1/tsvc-original-portable-batch-v1.json).
The private bundle at
`/scratch/trazzaque/Corey/tsvc-original-portable-batch-v1-20261205/bundle`
passed the fixed-bundle verifier. Manifest SHA-256:
`6b2fac635bdc77ce034185466fadd328b7beafdb54ba2054b48234711e427f67`.

The guest runs each role as its own process, emits role/kernel-bound progress
markers around entry, initialization, kernel execution, full-array oracle,
and exit, and checks every output element after the measured region. The
validator rejects missing, extra, or reordered markers and any mismatched
oracle/hash. One role's failure invalidates the batch result; partial output
must still be preserved to identify where progress stopped. This pilot offers
one target invocation per role only. Its cycle values remain exploratory until
counter boundaries and repeatability are validated.

## Local validation

- The exact seven-ELF bundle passed `adapter.verify_bundle()`; all ELF hashes
  matched the fixed manifest.
- Python syntax checks passed for the adapter, locked-rootfs builder, and
  source-status verifier.
- All 79 tests in `microbench/generic_c_lane_v1/tests` passed.
- The previously recorded QEMU full-array oracle results for the seven exact
  ELF hashes are bound into the manifest. No QEMU cycle value is used as
  performance evidence.
- No compiler rebuild, FireMarshal operation, manager descriptor install,
  worker mutation, or hardware dispatch was performed for this new batch in
  this checkpoint.

## What the historical boot evidence establishes

| Attempt | Worker | Guest/rootfs identity | Outcome |
|---|---:|---|---|
| original s000 sample 001 | 2 | image `fd9d4e09…648841`; rootfs SHA `781d532a…a86d7` | Reached both scalar and stock user programs; both passed all 32,000 output checks and clean shutdown. |
| original s000 sample 008 | 1 | image `328bd805…96af7d`; rootfs SHA `e73bf8f6…c32a` | Linux illegal-instruction panic before runner entry. |
| original s000 sample 009 | 1 | image `fb999621…02a9`; rootfs SHA `f744b9cd…159a` | Image-only stage; no infrasetup or task; superseded by this batch. |
| original s111 sample 001 | 2 | image `50f57e52…e8b041`; rootfs SHA `555697b4…b0512` | Linux panic before workload entry. |
| original s112 sample 001 | 2 | image `3ec5ec50…a8899`; rootfs SHA `953d9498…a6bb265` | Linux panic before workload entry. |
| original s112 sample 002 | 1 | image `abd1901b…d73c`; rootfs SHA `90c71b66…0ebc3d5` | Linux panic before workload entry. |

These results show that the failure is not limited to TSVC-RVV and that
ordinary portable C can execute on at least one boot. They do **not** show that
failures are deterministic, image-specific, or worker-specific: the exact same
guest rootfs has not yet been run on both workers. The cross-worker s112
failures share a pre-workload panic signature but have different rootfs
hashes. Therefore no causal conclusion should be drawn from them.

## Next bounded experiment

1. Refresh the manager's isolated adapter/verifier package from the reviewed
   canonical commit and verify its hashes.
2. Run fresh read-only preflight on each worker. Resolve the exact stale
   descriptor source-status entry only from its existing stage receipt and
   preserve exact-ID/path validation.
3. Create one fresh batch stage and build its workload image through the
   already reviewed locked-rootfs overlay path. Do not rebuild the base image,
   trigger helpers, compiler, bootbinary, driver, or FPGA image.
4. Verify the image/rootfs hashes and accepted bootbinary binding. If possible
   without weakening worker binding, run this **same exact rootfs hash** once
   on each worker under independent fresh leases. Otherwise record precisely
   which stage identity prevents a same-image comparison.
5. Monitor guest workload-entry markers and actual guest health, not simulator
   heartbeat or log growth. Preserve pre-workload failures and stop that
   attempt through the existing exact-task cleanup. Do not retry the same
   failed stage.
6. Interpret each kernel's cycle rows only if all required roles complete the
   full-array oracle and clean shutdown. Report per-kernel outcomes; do not
   combine cycles across kernels or claim final performance from one role
   sample.

The previous s000 sample009 image-only stage remains preserved and must not be
dispatched. Raw manager, UART, and worker receipts remain private on the
manager/scratch. This report contains only sanitized IDs and hashes.

## Worker-1 batch attempt (sample 1)

The fixed seven-ELF batch was staged from commit `b19313422` and executed once
on worker 1, image ID `861e198b60c3c40e2436cdcee1704bf5aa9410cb584ea7e0a4fb928e1a76795b`.
The image rootfs SHA-256 is
`0b96ab92b89fef7df40a9748eefc0dfb9ea28f57d0d6cae1ae1bf7e8bbac681e`; the
accepted base rootfs and bootbinary are unchanged at
`593aacae4f8e056c45f80e2cf66a4784a4dd84d3ee67eafb2331efa5b9c4ee5c` and
`dbdf30cae7e8c88d3242c24a97591582686a0dbcc985b8b9cf34a72739673eb8`.
All seven manifest-bound ELF hashes were copied and checked by the guest
runner. FireSim and Linux completed normally, the RVV gate passed with
VLEN=256, and the guest reached the generic-C runner.

Each role emitted `SATURN_ROLE_BEGIN` and then `SATURN_ROLE_END|...|status=126`.
No role emitted a TSVC `main-entry` marker, stdout/stderr was empty, and no
target-cycle records were produced. The fixed validator rejects the batch
(`portable TSVC batch progress differs from contract`; result validation also
rejects the nonzero role statuses). The simulator's 4,741,269,227-cycle
whole-boot counter is context only and is not benchmark progress. Therefore
this batch is execution-harness failure evidence, not TSVC correctness or
performance evidence.

The failure is strongly consistent with the standalone progress setup. The exact s000
scalar ELF (`5cb3478e…a513aee`) is byte-identical to the s000 scalar ELF that
passed on worker 2 in sample 1. Its hash was checked after guest copy, and the
runner applied mode 0500 before invocation. The hash-bound driver source
returns 126 immediately if `progress_init()` cannot open the configured
`SATURN_PROGRESS_DEVICE`; the batch runner supplies `/dev/console`. The
absence of `main-entry` markers and empty output are consistent with this
early return. `exec` failure remains a narrower alternative because the
performance runner does not emit an `exec`-success marker. The raw attempt did
not capture `errno` or prove runtime device-node state, so the exact failing
syscall remains to be verified.

The successful worker-2 s000 image and failed worker-1 batch image are not the
same guest image: their rootfs hashes differ. They do share the exact accepted
base-rootfs and bootbinary hashes, and extracted `/etc/inittab`, `/etc/fstab`,
`/etc/init.d/rcS`, `S10mdev`, `S99run`, and `/bin/busybox` match byte-for-byte.
Both ext4 images have the same UUID and their on-disk `/dev` directory contains
only the same standard proc-fd links and empty `pts`/`shm` directories; there
is no static `/dev/console` node. The guest may create device nodes at runtime,
which was not captured. This narrows the difference to the image overlay or
runtime environment, but does not yet decide image versus worker. The prior
s000 success on worker 2 and this failure on worker 1 are suggestive, not a
matched-image cross-worker test.

Private raw evidence is preserved under scratch archive
`tsvc-original-batch-run001-failure-20261205/evidence.tar.gz`, SHA-256
`c6baee51829f18baf1fc1b1ae32e16b49d0e11ee911dd1594d4ef392227588ed`.
Both workers passed a fresh read-only idle postflight afterward. Worker 1 had
3,725,664,256 bytes free; worker 2 had 2,273,435,648 bytes free. No image,
driver, or FPGA artifact changed after the batch.

Next, capture a fixed runner diagnostic for progress-channel path and `errno`,
then establish a guarded way to execute one byte-identical prepared guest on
both workers. Do not infer that the original Linux panics are solved by this
status-126 finding; those are separate pre-workload failure evidence.

## Status-126 progress-channel follow-up

The status-126 path is now narrowed to the instrumentation gate in the exact
standalone `driver.c`: `main()` returns 126 when `progress_init()` returns
nonzero, and `progress_init()` requires `SATURN_PROGRESS_DEVICE` and a
successful `open(path, O_WRONLY | O_APPEND)`. The consumed batch set that path
to `/dev/console`. All seven roles reached the shell's role-begin marker and
then ended with 126, with empty program stdout/stderr and no C main-entry
marker. This is consistent with progress initialization failure but does not
prove it; the old binary did not print `errno`, and its guest did not record
runtime `/dev/console` metadata. Exec failure was also not independently
excluded by that attempt.

The generic-C runner now probes `/dev/console` without making it a prerequisite,
records its runtime type/mode/owner/writability and append-open outcome in
UART, and sets `SATURN_PROGRESS_DEVICE=/proc/self/fd/2` for the original
portable-C batch. The C markers are captured through inherited stderr and
relayed to UART after each process, while benchmark stdout remains separately
captured. The shell's `/dev/console` probe refuses to create a missing device
node. This avoids an instrumentation-only early exit and permits distinguishing
an entry marker from an `exec` failure. Since the previous ELF itself only
returns success/failure and does not expose numeric `errno`, the probe records
the shell's exact error text; it does not claim a numeric errno for the old C
call.

Local verification: the exact existing s000 scalar ELF ran under QEMU with
`SATURN_PROGRESS_DEVICE=/proc/self/fd/2`, exited 0, emitted all six ordered
progress markers, and passed the full-array oracle. The reported QEMU cycle
value is not timing evidence. All 79 generic-C tests pass, including generated
runner syntax and the fallback/probe assertions. No compiler, kernel object,
or ELF was rebuilt for this local validation.

## Worker-2 batch attempt (sample 2)

The exact existing seven-ELF bundle was run once on worker 2 through a fresh
stage and the corrected progress transport. The workload manifest remained
`6b2fac635bdc77ce034185466fadd328b7beafdb54ba2054b48234711e427f67`; all
seven copied ELF hashes matched. The image was
`2f988c458dcef7ccb287ec41517c8a409be672a580ed9b3da8514360d817b5f2`, with
rootfs SHA-256
`6576e0ddf5340936c3dc61c83fa976aaabf7d9ea5a315e3d3cd3914a8014887e`. The
accepted base rootfs, bootbinary, AGFI, and driver matched the platform lock;
no compiler, benchmark ELF, trigger helper, base image, driver or FPGA image
was rebuilt.

All seven roles emitted `main-entry`, `init-complete`, `kernel-start`,
`kernel-complete`, `oracle-pass`, and `main-complete`; statuses were zero, all
full-array hashes matched, and Linux shut down cleanly. The RVV probe passed at
VLEN=256. For every role, the runtime probe found `/dev/console` as a writable
0660 character device owned by root:root and its append-open succeeded. The
runner's configured `/proc/self/fd/2` channel also opened successfully as fd 9.
The batch therefore validates the inherited-stderr workaround and proves that
all seven exact portable-C executables reached and completed their work on
this boot.

The saved target cycles are one sample in fixed role order: s000 scalar
8,808,868 / stock 1,002,815; s111 scalar 5,607,731 / stock 2,327,943; s112
scalar 14,104,318 / stock 4,060,294 / Saturn 4,065,926. The validator
explicitly sets `timing_valid=false` because this is one invocation per role,
role order is fixed, and cycle-counter measurement semantics and repeatability
remain uncertified. These values are exploratory and do not support a
performance claim. The 5,116,160,282 whole-boot count is not workload timing.

This successful run does not recover the exact cause of the prior status-126
attempt. On this later guest, `/dev/console` was present and openable; the
older attempt captured neither that runtime state nor its C `open()` return
and errno, and did not independently rule out exec failure. The fallback
removes `/dev/console` as a required dependency for progress, which is the
practical fix, while the historical cause remains unresolved.

The sanitized per-role record is
[`original-portable-tsvc-batch-worker2-sample002-20261205.json`](original-portable-tsvc-batch-worker2-sample002-20261205.json).
Raw evidence is privately archived at
`/scratch/trazzaque/Corey/tsvc-original-batch-run002-worker2-20261205/evidence.tar.gz`
(SHA-256
`648243279a2745184271596f052c878dce115d214f63a97572340166023acebd`).
The saved postflight found worker 2 idle with 10,925,527,040 bytes free. This
receipt is historical; obtain fresh per-worker admission before any next task.

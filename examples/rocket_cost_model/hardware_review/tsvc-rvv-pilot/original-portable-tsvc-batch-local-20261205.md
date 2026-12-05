# Original portable TSVC multi-kernel batch: local checkpoint

Date: 2026-12-05
Status: locally validated; no new target task dispatched.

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

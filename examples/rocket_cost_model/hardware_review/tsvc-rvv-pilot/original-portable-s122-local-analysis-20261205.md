# Original portable TSVC s122 local screen (2026-12-05)

This is a standalone extraction of the original portable C TSVC `s122` kernel,
not a full standardized TSVC run. It uses the original `n1=1,n3=1` arguments,
`LEN=32000`, initialization (`a[i]=1`, `b[i]=1/(i+1)^2`), loop body, and dummy
call. The harness scales the original repetition count to ten and checks every
output element against an independent oracle after the timed region. No TSVC
selector or explicit RVV intrinsic is linked into the scalar role.

The fixed contracts are
[`tsvc-original-s122-v1.json`](../../microbench/generic_c_lane_v1/tsvc-original-s122-v1.json)
and
[`tsvc-original-portable-batch-v2.json`](../../microbench/generic_c_lane_v1/tsvc-original-portable-batch-v2.json).
The new batch has ten fixed ELFs: the existing s000/s111/s112 roles plus
scalar, stock, and Saturn s122. The bundle has not yet been restaged on a
worker. The staged progress channel is inherited stderr; the batch contract
now records the runner's `/proc/self/fd/2` channel, matching its script. The
s122 support code writes directly to `STDERR_FILENO` and does not open a device.

## Local correctness and provenance

All three s122 ELFs passed the independent full-array oracle under QEMU. Each
returned zero and produced FNV-1a `b0d10c9641df0f09`. The recorded QEMU cycle
values are not timing evidence. The same QEMU and build identities, ELF hashes,
source hashes, flags, and per-role result hashes are in the fixed s122
manifest. The original upstream archive hash is
`16eab09e049c397c8f8f8ec1ac00df0e620c185b82c7549ea8e59de71506d785`.

| Role | ELF SHA-256 | Kernel RVV? | QEMU full-array oracle |
|---|---|---:|---:|
| Scalar-only | `40582dc3dfc12f1901ef8b7d5b2c9b0fc8ca136db61a5c9f18fcd987a48fc209` | No | Pass |
| Stock GCC | `cd3ae1a6eaf8ab5de48a93af65c11977eb099a5ace82935c2535914ab0f118c4` | Yes | Pass |
| Saturn tune | `1120e4035d09ce2a7f260a168a78985b75b27ebd9c9eafc3da63b8befb29d37f` | Yes | Pass |

The compiler is the recorded custom GCC 15.1.0 build (`xgcc` SHA
`f30b4f4567a6fd9720b265c1650da81b2b555cf382ae27f38588eb63797e761c`, `cc1`
SHA `08fc3e5934bf67665a9eaa40ada9dd61ee386da9a10ab25683f8adadab67cf88`).
This is an artifact-bound local build record, not a claim that the dirty source
checkout is a clean reproducible GCC source revision.

## Compiler decision and generated code

The scalar kernel function contains no RVV instructions. Both stock and Saturn
GCC auto-vectorize the loop using scalable vectors. Thus s122 is not a
scalar-versus-vector profitability-boundary difference for these builds.
There is, however, a code-generation difference worth testing: the selected
code contains vector setup paths using `e32,m1` and `e32,mf2`; the reverse
indexed `b` access is lowered with `vid.v`, `vrsub.vx`, and `vrgather.vv`,
followed by `vfadd.vv` and vector load/store operations. The stock `mf2` path
contains two vector-body sequences in its loop region, while Saturn's contains
one; both retain a scalar cleanup path. The static instruction summary and
kernel-function disassembly hashes are in the fixed manifest.

This difference could reflect tune-sensitive unrolling/code layout, not an
improved cost decision. It predicts no direction for performance. A target
pilot should report cycles separately for each role, correctness, and exact
ELF identity; a repeated and balanced comparison is still required before a
performance conclusion.

## Readiness and limitations

- The current generic-C adapter tests pass locally (89 tests at this
  checkpoint); the fixed batch manifest and bundle must be synchronized and
  reverified after this progress-channel metadata edit.
- Both workers previously passed read-only preflight, but those receipts have
  expired. No stage, image construction, or task dispatch has been started for
  batch v2. Obtain fresh preflight before staging or dispatch.
- The local batch comprises four diagnostic kernels and ten roles, not the
  planned 10–20-kernel matrix. It is intentionally exploratory and includes
  prior-used kernels; do not call them held out.
- `rdcycle` semantics and independent-boot repeatability remain uncertified.
  QEMU validates behavior and code generation, not performance.

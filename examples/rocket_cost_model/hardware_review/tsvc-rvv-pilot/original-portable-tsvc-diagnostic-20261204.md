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

## FireSim status and concrete blocker

The workload is staged under the reviewed generic-C lane, and worker 1 passed
fresh read-only preflight with the accepted AGFI and driver. No image or task
was constructed or dispatched. Worker 2's isolated source lock failed source-
status validation before the live worker was queried.

The normal FireMarshal graph marks the accepted `br-base.img` for rebuild
because seven old file dependencies were removed from its build record. The
target's file list includes the removed base init scripts, network files,
BusyBox page, and trigger helpers. `host-init.sh`'s `make -q -C trigger` is
currently a no-op, but the rootfs target itself is not up to date. Running the
normal `marshal build -I` command would therefore rewrite the accepted base
image. That action is blocked; it is not a TSVC or compiler failure.

The next safe step is a narrow, reviewed FireMarshal image-only path whose
graph copies the hash-locked accepted rootfs to a new workload-specific image
and applies only this stage's overlay. Tests must prove that the accepted
rootfs is only an input dependency and never a target, and that no base,
trigger, compiler, Linux, driver, SDK, or FPGA build action is reachable.
Use a fresh stage identity for that construction mode, verify its resulting
image against the accepted bootbinary, and then obtain a fresh worker preflight
before one paired scalar/auto-vectorized pilot.

Until that pilot completes, the evidence supports using original portable C
as a simpler diagnostic route, but does not justify replacing TSVC-RVV as the
standardized evaluation suite. Preserve the TSVC-RVV investigation in
parallel.

## Reproduction and private artifacts

- Fixed contract and source hashes:
  [`tsvc-original-s000-v1.json`](../../microbench/generic_c_lane_v1/tsvc-original-s000-v1.json)
- Private archive and extraction: `/scratch/trazzaque/Corey/tsvc-original-download-20261204/`
- Private ELF/QEMU build evidence: `/scratch/trazzaque/Corey/tsvc-original-s000-build-20261204/`
- Private exact bundle: `/scratch/trazzaque/Corey/tsvc-original-s000-bundle-20261204/`
- Manager stage and receipts remain private; no raw UART or manager logs are
  committed.

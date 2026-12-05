# Original portable TSVC versus TSVC-RVV: isolated s000 diagnostic

## Question

The earlier TSVC-RVV failures could come from its selector/reference harness,
its kernel implementation, or the platform. This diagnostic separates the
portable C kernel from the suite runtime. A first worker-1 attempt panicked
before launch; a distinct worker-2 attempt later completed the standalone
portable s000 workload. The worker-2 result establishes that this original
kernel can execute on the accepted platform, but one completed run does not
establish that the original full-suite harness is more reliable.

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

### Separate worker-2 execution

A new unique worker-2 sample then ran the same frozen two-ELF bundle through
the locked-rootfs-overlay path. The stage passed stage/image verification,
guarded infrasetup, fresh preflight, and guarded `runworkload`; postflight
confirmed the worker idle and reservation released. Exact identities and
validated results are in
[`original-portable-s000-target-20261204.json`](original-portable-s000-target-20261204.json).
Raw evidence remains private at
`/scratch/trazzaque/Corey/tsvc-original-s000-worker2-sample001-20261204/raw/artifacts.tar.gz`
(SHA-256
`455a9f4d6dd2b6ef21bdf97cdbb8a62a4a71914aab69cd1f49d4658b9f4a6bc9`).

Both the genuinely scalar-only ELF (no RVV instructions) and stock GCC's
auto-vectorized ELF reached `main`, completed the original s000 loop, passed
the full-array oracle with FNV-1a `72cd2ffe2c0e38af`, and exited cleanly. The
single recorded workload `rdcycle` values were 8,833,093 scalar and 1,051,292
stock auto-vectorized. Progress markers bracketed each role; the full-array
oracle followed the measured section. These are exploratory only: there was
one sample per role in fixed scalar-then-stock order, and cycle semantics and
repeatability remain unvalidated. The 4,079,696,777 whole-boot cycles are
context, not an application performance metric.

The worker-1 failure and worker-2 success used different workers/stages and
different full rootfs images, despite byte-identical startup scripts and
BusyBox. This is consistent with variable platform/boot outcomes but does not
identify a cause. The worker-1 panic still occurred before kernel entry;
worker-2 shows the ordinary-C s000 kernel can run correctly on Saturn. There
is no matched TSVC-RVV s000 target execution, so the evidence does not isolate
a TSVC-RVV source or selector defect.

There is also a guest-construction confound: this s000 image used the
contract's `locked-rootfs-overlay-v1` builder, not the inherited normal
FireMarshal image path used by earlier successful generic-C work. The panic
cannot yet be generalized to every generic-C guest. The right comparison is a
file-level rootfs/overlay/startup diff against the exact successful guest,
before deciding whether a fresh, reviewed construction path is worth testing.

Keep TSVC-RVV as the standardized suite for now. Continue the original
portable-C route as a cleaner compiler diagnostic and test additional kernels.
Do not replace the standardized suite until more corresponding kernels have
comparable target results and harness/input differences are understood.

## Second original-C kernel: s111 local screening

The next standalone extraction is original portable TSVC `s111`, with no
runtime selector, unrelated kernel bodies, or explicit RVV references. It
retains the original odd-index operation `a[i] = a[i - 1] + b[i]`, the
`init("s111 ")` values, the no-op `dummy`, `LEN=32000`, and 20 outer passes.
The pinned TSVC-RVV s111 function has matching initialization and loop
semantics; its source identity is recorded alongside the original function in
the fixed contract. As with s000, the scalar executable disables loop and SLP
vectorization while keeping ordinary C source. Oracle checks cover all 32,000
output elements after the timing boundary.

Both scalar and stock-autovectorized s111 executables pass the full-array QEMU
oracle (`d77eb7b9980f04fc`). Saturn tune emits a byte-identical ELF to stock,
so it is an alias and not a third execution role. Static disassembly confirms
zero RVV instructions in scalar ELF
`87ac187d7a561b0097cf5bb29ab87ff678a86795537915d33403b547df5ea556`; stock
ELF `63b52755cc5c568a6a9fd5d7cc6df2fc641f3674d84118a1267dea09f176bf7c`
uses `vsetvli e32,m1`, `vlseg2e32.v`, `vfadd.vv`, and `vsse32.v` for the odd
store pattern. QEMU cycle output is ignored. This is a useful, distinct
compiler-generated decision from s000, but this kernel has not yet executed
on target and no speedup is claimed.

The exact fixed contract is
[`tsvc-original-s111-v1.json`](../../microbench/generic_c_lane_v1/tsvc-original-s111-v1.json),
and its isolated source/license is
[`tsvc_original_s111_v1`](../../microbench/compiler_kernels_c/tsvc_original_s111_v1/).
The private local bundle manifest SHA-256 is
`d70f82b1e27c4cc7d8df3b1238ae62269170ff1b8abbb165ceae067d45661bdb`.
The source and QEMU transcript/build identities are captured in that manifest;
the private bundle is under
`/scratch/trazzaque/Corey/tsvc-original-s111-bundle-20261204/`.

### s111 target attempt (Dec 5, 2026): invalid before workload entry

The exact s111 bundle was staged as a fresh worker-2 sample and passed the
locked-rootfs image verifier. Its base rootfs hash stayed
`593aacae…b9c4ee5c`; the new task image hash is
`555697b4…b4f0493dbb0512`, and the accepted bootbinary remained
`dbdf30ca…39673eb8`. The accepted AGFI, driver, SDK and shell also matched
their locks. No toolchain, base image, trigger helper, driver or FPGA rebuild
was requested.

One `runworkload` attempt started and FireSim later reported simulator-level
`PASSED` after 3,548,434,052 whole-boot cycles. That is not a successful guest
result: the UART records an illegal-instruction fatal exception in
`do_raw_spin_unlock+0x88` at 0.368 seconds, with EPC `0xffffffff80060004`,
`badaddr=0x00000000000f0007`, and `cause=2`. The watchdog captured the fatal
UART and raised `GuestFailure`. There is no `TSVC_ORIGINAL_PROGRESS` marker,
no user `main` entry, no full-array oracle, and no workload-cycle row. The
manager adapter's zero return code only reflects the FireSim command exit;
guest health and required progress markers take precedence. This is not an
s111 correctness failure and does not distinguish portable TSVC from
TSVC-RVV.

Worker-2 postflight confirmed idle, no reservation, accepted hardware identity
unchanged, and 4,462,071,808 free bytes. For headroom, three obsolete 1-GiB
top-level guest images were removed only after exact SHA-256 matches against
retained manager backups. The active s111 image and all raw evidence remained
untouched. The private cleanup receipt is in the manager stage and has SHA-256
`ccc1996e…1df499a`.

The complete private evidence archive is
`/scratch/trazzaque/Corey/tsvc-original-s111-worker2-sample001-failure-20261205/raw/s111-failure-evidence-complete.tar.gz`
(SHA-256
`2760613d06b634cf5177da2cf6b562268ceb8be01cc19971d10ad4a147379cbd`). It
contains the watchdog and FireMarshal UARTs, manager/FireSim logs, start and
completion receipts, plan, image receipt, preflight, verifier receipt, and
space-cleanup receipt. The sanitized record is
[`original-portable-s111-target-20261205.json`](original-portable-s111-target-20261205.json).
This exact stage is consumed. Continue with a different kernel and a fresh
stage; do not retry s111 under this identity.

## Reproduction and private artifacts

- Fixed contract and source hashes:
  [`tsvc-original-s000-v1.json`](../../microbench/generic_c_lane_v1/tsvc-original-s000-v1.json)
- Private archive and extraction: `/scratch/trazzaque/Corey/tsvc-original-download-20261204/`
- Private ELF/QEMU build evidence: `/scratch/trazzaque/Corey/tsvc-original-s000-build-20261204/`
- Private exact bundle: `/scratch/trazzaque/Corey/tsvc-original-s000-bundle-20261204/`
- Private s111 panic archive:
  `/scratch/trazzaque/Corey/tsvc-original-s111-worker2-sample001-failure-20261205/raw/s111-failure-evidence-complete.tar.gz`
- Manager stage and receipts remain private; no raw UART or manager logs are
  committed.

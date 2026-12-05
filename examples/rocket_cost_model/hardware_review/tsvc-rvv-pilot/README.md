# TSVC-RVV Saturn pilot

The first seven-role standalone original-portable-C batch completed on worker
2 using inherited stderr for progress. See
[`original-portable-tsvc-batch-worker2-sample002-20261205.json`](original-portable-tsvc-batch-worker2-sample002-20261205.json)
for sanitized per-role correctness/cycle records and limitations, and
[`original-portable-tsvc-batch-local-20261205.md`](original-portable-tsvc-batch-local-20261205.md)
for the status-126 diagnosis and harness history. The single-sample cycles are
exploratory only; timing validity remains false.

The upstream checkout is [`nthu-pllab/tsvc_rvv`](https://github.com/nthu-pllab/tsvc_rvv)
at `70718d5eaf03e8112be95d1f7439f81278f13881`. Upstream source, its
UIUC/Polaris license, patched source, role ELFs, and raw build/run artifacts
remain outside this repository. This record covers a single `s116` admission
pilot, not the full suite.

## Fixed `s116` comparison

The private overlay produces five test roles from four unique static RV64 ELF
files. The intrinsic role shares the Saturn ELF and selects `s116_ref`.

| Role | Selector | ELF SHA-256 | Local codegen |
|---|---|---|---|
| Scalar | `s116` | `e3b5bac8ffedda83f7a689ca3202d457463cbb11e291d00b880182b7060ca206` | Scalar |
| Stock GCC | `s116` | `a10e0b0590cd3ef67095867e695565b21616622dd7ffb44d55210065f21733d2` | Scalar |
| Saturn GCC | `s116` | `308aab787c97675b6681e740abc728d01c73831f325ea1144eb63806748393c7` | Scalar |
| Profitability bypass | `s116` | `4d404f6a85ce48507f50d0f1d7f58a739e23c4546e58089d4a657dbe3d1adf5d` | e32,m1 SLP, VL4 plus scalar tail |
| RVV reference | `s116_ref` | same Saturn ELF | e32,m8 dynamic AVL |

The older `local-codegen.json` in this directory is a separate `s000`/`s1111`
screen with different ELF hashes. It is not provenance for the `s116` role
bundle above; use the bundle manifest and private `s116` pilot records for
those identities.

Compiler: GCC 15.1.0; xgcc `db7a73f2d023831dd5d6f3661a2a3104aaa2be473266e90df59d0ad72334b9a8`,
cc1 `89211d35b499bf2f43af609b7ad75c4b6135690579a8244572ef27c4e72879b0`.
Common target flags include `-O3 -ffast-math -march=rv64gcv_zvbb -mabi=lp64d
-mrvv-vector-bits=scalable -DUSE_CYCLE -DPREFAULT -DTSVC_ITERATIONS=10`.
The build also uses a private diagnostic-input macro that gives the FP32 array
nontrivial deterministic values before timing.

Stock and Saturn make the same scalar decision for `s116`; the bypass role is
the only compiler-generated variant that changes the implementation. The
intrinsic is a separate explicit-vector reference, not evidence of a compiler
cost-model decision. Thus this pilot separates capability from profitability:
GCC can emit vector code when profitability is bypassed, but stock and Saturn
both choose scalar for this loop.

## Correctness and measurement protocol

The bundle manifest is
[`generic_c_lane_v1/tsvc-s116-cycle-v1.json`](../../microbench/generic_c_lane_v1/tsvc-s116-cycle-v1.json).
It fixes the role order, argv, four unique ELF hashes, exact target, and one
`s116` row per process. Each role runs in a fresh process with the same custom
seed. The private overlay replaces the weak all-ones `s116` input with a
deterministic nontrivial FP32 pattern and hashes all 32,000 array elements
after the timed region. The adapter requires exact output-hash agreement
across all five roles, a finite checksum, one positive cycle delta, exact ELF
identity, clean process status, and clean guest shutdown.

The counter bracket includes the kernel body, loop control and TSVC dummy
calls; initialization, checksum and full-array hash run outside it. The ending
`fence rw,rw` is included. `rdcycle` semantics are still not independently
certified, and this is one target trial per role, so any successful pilot is
exploratory only.

**Status:** four role ELFs compile; static ELF and manifest checks pass; local
codegen is recorded. No RISC-V runtime emulator is installed in the coordinator
environment, so the nontrivial-input outputs have not been runtime-validated.
The hashes provide cross-role differential checking, not an independent
known-answer oracle. Exact-ID preflight, the deduplicated stage, and guest image
verification passed. The one guarded FireSim attempt panicked during early
Linux initialization before the runner launch marker. No selector ran, so no
TSVC output hashes or target-cycle measurements exist. The watchdog stopped
the exact driver; postflight found the worker idle and protected platform
hashes unchanged. This is a pre-workload boot failure and does not implicate
the kernel, compiler, or ELF. Keep raw UART and manager logs private.

### `s2102` request-cost sensitivity screen

A fresh local GCC compile against the current upstream overlay found a useful
profitability boundary in the inner `j` loop of `s2102` (`aa[j][i] = 0`,
FP32, 256 iterations, 1024-byte stride). With indexed setup=1 and direct
strided issue=0 held fixed, direct-strided request cost 0 emits `vsse32.v`;
cost 1 and cost 2 retain scalar `sw` stores. The corresponding vector body
costs are 1, 9, and 17 against scalar iteration cost 1 and estimated VF 8.
At request cost 0, GCC reports a profitability threshold of 7. The detailed
machine-readable record is
[`s2102-cost-sensitivity.json`](s2102-cost-sensitivity.json).
The issue coefficient is independently observable: at request=0, issue=1
raises body cost from 1 to 2 and the threshold from 7 to 8 without changing
the object; issue=7 raises body cost to 8 and crosses the VF=8 rejection
boundary, yielding scalar code.
On the matched role builds, scalar, stock GCC, and Saturn request-cost=1 all
use scalar stores; the profitability-bypass build emits a strided vector
store. The coefficient=0 compile confirms the normal cost model can move this
decision without disabling legality or changing the ISA.

This is a locally reproduced compiler decision, not a performance result.
Cost 0 is an intentionally aggressive sensitivity endpoint, not a justified
hardware coefficient. The prior stride-176 FireSim result measured the x1
strided-vector variant as slower than the scalar-identical-x2 executable in
one boot. Validate correctness and measure `s2102` before using this boundary
to make a cost-model recommendation. Upstream also provides `s2102_ref`, which
clears rows contiguously and writes the diagonal with a strided RVV store. It
reorders the source algorithm, so treat it as a separate legal alternative and
verify its full-array checksum before comparing performance; do not assume the
intrinsic version is optimal for Saturn.

### Follow-up admission attempt

The original `s116` guarded attempt failed during early Linux initialization
before the workload launched. A separate fresh stage/sample passed bundle,
stage, image, and fresh platform verification; however, guarded `infrasetup`
failed before FireSim task dispatch because the manager command sourced
`sourceme-manager.sh` from the wrong working directory. That left the FireSim
Python environment inactive and raised `ModuleNotFoundError` for
`mypy_boto3_ec2`. The worker was idle afterward. This attempt produced no
TSVC output or target cycles and does not count as workload evidence. Keep the
consumed stage and its receipt; do not retry it in place or bypass the guard.
The already-installed correction is to source the script from the pinned
`chipyard-saturn-19a07f6/sims/firesim` directory; any new attempt requires a
fresh stage and fresh exact-ID preflight.

### December 2 retry-02 status

The retry-02 environment sourcing succeeded, but guarded `infrasetup` stopped
before FireSim dispatch. The installed FireSim workload descriptor was invalid
JSON: after its closing object it contained the two literal bytes `\` and `n`
(rather than a newline). The strict descriptor check rejected it with
`JSONDecodeError: Extra data`; no FireSim task, guest workload, correctness
hash, or target-cycle row was produced. The pinned FireMarshal installer
serializes this descriptor with `json.dump` and does not append this suffix,
so the post-generation writer remains unidentified. Keep the descriptor and
failed-stage evidence; do not weaken JSON validation or edit this consumed
stage in place.

A live read-only preflight after the failure passed for the TSVC worker: idle,
accepted image/driver/SDK, and about 9.9 GB free; no manager-side FireSim,
FireMarshal, or QEMU process was running. A fresh sample is required for any
further attempt. Its exact generated descriptor ID is now included in the
bounded historical-source allowlist so a subsequent stage can validate the
existing generated files without admitting arbitrary workload names.

## Next gates

1. Continue local TSVC screening and inspect any existing emulator available
   for executing the exact ELF bundle; do not infer target performance from it.
2. The consumed pilot cannot be retried in place. A new attempt requires a
   fresh guarded stage/sample, exact-ID preflight, and worker-idle confirmation.
   Limit this to one retry; if early Linux boot fails again, stop hardware
   attempts and report that TSVC timing remains unavailable.
3. If the pilot launches, retain per-role correctness and cycle failures
   separately, then validate output hashes, clean shutdown, and postflight.
4. Only after a valid pilot, screen more TSVC kernels. Reserve `s242` and a
   memory kernel as held-out cases; keep custom FP64/integer kernels as
   complementary tests.


### December 2 retry-03 status and fresh s2102 assembly replay

The fresh retry-03 sample-3 stage passed exact bundle/image validation, image
verification, protected-component hash checks, fresh worker preflight, and
FireMarshal `infrasetup`. The guarded FireSim `runworkload` is currently still
active on its reserved worker; the manager process holds the worker lease and
continues to append log output. No completion receipt or per-role cycles are
available yet. This is a running attempt, not a success. It supersedes the
older “one retry” wording above; do not interrupt or reuse this consumed stage.
The other compatible worker passed an idle preflight, but the old NAB x2
candidate is not admitted for hardware: official `runcpu` validation and the
manager intake/target-cycle receipts are missing.

A fresh compile-only replay of `s2102` used the exact current upstream source
and existing GCC binary, with six cases: stock Rocket; Saturn request cost
0/1/2 at issue cost 0; and request cost 0 at issue cost 1/7. It reproduces
the table in `s2102-cost-sensitivity.json`: request 0 crosses to `vsse32.v`,
request 1 and 2 retain scalar `sw`; issue 1 raises cost/threshold but leaves
this function's assembly byte-identical to request 0/issue 0; issue 7 reaches
the scalar decision and matches request 1/issue 0. Stock remains scalar. The
strided vector sequence uses e32,m1 to configure and e8,mf4 for the large
stride, then emits one `vsse32.v`; the diagonal FP store remains scalar.
The raw compiler dumps are preserved on scratch and hashed by the external
manifest. Failed preliminary compiles made before adding the required
`-DSIMULATOR` define are explicitly excluded from that manifest. A later local
QEMU checksum check ran the existing scalar, stock, Saturn and bypass role
ELFs under VLEN256 with seed 17. All four exited 0 and returned the expected
`s2102` checksum 256; exact ELF, emulator, command, stdout and stderr hashes
are in [`s2102-qemu-checksum-receipt.json`](s2102-qemu-checksum-receipt.json).
This is checksum-level functional screening, not per-element comparison,
request-cost-0 ELF validation, target correctness or performance. These ELFs
were compiled with `-DUSE_CYCLE`, and disassembly confirms their benchmark
bracket reads `rdcycle`; the printed `InstCount` label is stale. QEMU-emulated
cycle values are not FireSim performance evidence. No s2102 target cycles have
been measured; request cost 0 remains a sensitivity endpoint, not a
recommendation.

### Request-cost-zero candidate validation

A separately named request-cost-zero executable was built in a fresh copy of
the overlay, leaving the shared pilot tree and its fixed role ELFs untouched.
The build used the existing GCC 15.1 driver/frontend and existing source; no
compiler rebuild was needed. The candidate's `s2102` function contains one
`vsse32.v` in the 1024-byte-stride loop, while stock and normal Saturn retain
scalar stores. Its checksum is 256 under QEMU with seed 17. Artifact identity,
compile flags, exact QEMU argv, exit code and output hashes are in
[`s2102-request0-local-validation.json`](s2102-request0-local-validation.json).

This makes the request-cost-zero profile locally correctness-ready for the
next gate, but it remains an intentionally aggressive endpoint: the
preliminary stride-176 target data found scalar faster than vector at two
short trips. The high-information target comparison is one scalar-code
executable against this distinct request-zero `vsse32.v` executable, with
matched selector/input/correctness and workload-cycle collection. This tests
the decision on s2102; it does not calibrate a universal coefficient. Do not
schedule separate target runs for profiles whose function/ELF aliases an
already represented role.

### s2102 nonzero-input full-matrix oracle

Before target admission, the pair was rebuilt in an isolated copy with the
same deterministic, nonzero 256x256 input matrix for both roles. Initialization
finishes before `BENCH_START`. After `BENCH_STOP`, the runner hashes all
65,536 FP32 output elements in row-major order. An independent calculation for
the required identity matrix gives FNV-1a `acd96c78c2c8fb25`; both scalar
control and request-cost-zero QEMU runs match that hash and sum=256. The
post-timing full-array check does not alter the measured instruction sequence:
each rebuilt role's normalized timed sequence, including both `rdcycle`
instructions, matches its prior role. The new ELF hashes and build/QEMU
provenance are recorded in
[`s2102-nonzero-full-matrix-oracle-validation.json`](s2102-nonzero-full-matrix-oracle-validation.json).

The rebuilt ELF pair supersedes the initial zero-input binaries for target
work. Its fixed two-role contract is
[`tsvc-s2102-cycle-v1.json`](../microbench/generic_c_lane_v1/tsvc-s2102-cycle-v1.json)
(SHA-256 `495078dbda03f0ce0bde35c6da880ba1fb8684666a0bfbcf3f2af4dcc2892225`).
This validates correctness under QEMU only; the first F2 run remains an
exploratory target pilot, and the hardware `rdcycle` values are not yet
independently calibrated.

### Full-TU stock / Saturn / bypass compiler screen

Using the same pinned GCC binary, exact patched upstream source, flags and role
builds as the fixed `s116` bundle, I rebuilt stock Rocket, Saturn tune, and
profitability-bypass executables in an isolated scratch copy. Their ELF hashes
match the already-admitted role binaries byte for byte. Across the complete
source translation unit, stock and Saturn have identical sets of 109 source
locations reported as vectorized. Bypass adds two locations: `s2102`'s inner
1024-byte-stride FP32 zero-store loop (line 2261) and the four-element `test`
reduction helper used by `s31111` (line 2328). It also changes `s116` into a
vector/SPL body despite the loop-carried dependence; inspect the exact assembly
and correctness gate rather than interpreting its vector count as a win.

The generated `s2102` function contains no vector instructions in stock or
Saturn and emits one `vsse32.v` under bypass. At the `test` helper, stock and
Saturn already emit RVV using e32,mf2 with VL=2 and two loads; bypass changes to
e32,m1 with VL=4, one load, extra vector initialization/copy/setup, and a
reduction. Thus this short-reduction case is a code-shape change, not simply
“scalar versus vector.” These source/assembly facts nominate `s2102` as a
memory-cost boundary and `s31111` as a short-trip reduction boundary.
The four existing `s2102` role ELFs have checksum-level QEMU evidence as
described above, but no target correctness or performance evidence. The machine-readable
summary is [`full-tu-screen-summary.json`](full-tu-screen-summary.json); large
vectorizer dumps and ELF files remain on scratch under
`/scratch/trazzaque/tsvc-kernel-screen-20261202/`; their SHA-256 manifest is
`2d0d6a8891e227d0b5ff0dab741ad0d6e720d94a4e489ab33f8358c02322a878`.

### s31111 reduction correctness oracle

The original pilot's printed TSVC checksum only sums the unchanged input array;
it did not verify the reduction result passed to the no-op `dummy()` sink. A
separate diagnostic source epoch now uses deterministic exact dyadic values
for the 32 consumed FP32 elements. After `BENCH_STOP`, it performs a volatile
sequential scalar reference sum, bit-compares the result to the last timed
reduction, and hashes all 32 input elements. Scalar, stock, Saturn, bypass,
and the `s31111_ref` intrinsic selector all pass under QEMU with result bits
`0x4205e000`, expected sum `33.46875`, and input FNV64
`a7e1574711afa3a1`. Each execution prints two identical oracle records because
`PREFAULT` runs one warm-up invocation before the measured call.

The full receipt, including source/compiler/QEMU/ELF hashes, is
[`s31111-diagnostic-qemu-oracle.json`](s31111-diagnostic-qemu-oracle.json).
The Saturn and intrinsic selectors share one ELF, so they are not separate
compiler artifacts. These QEMU results establish functional behavior only;
the displayed QEMU `rdcycle` values are not target timings. This kernel is a
secondary reduction candidate, not a substitute for the s2102 memory pilot.

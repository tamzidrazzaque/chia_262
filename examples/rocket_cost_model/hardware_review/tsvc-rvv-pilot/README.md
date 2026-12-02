# TSVC-RVV Saturn pilot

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
environment, so the nontrivial-input hashes have not yet been compared by
runtime execution. The result hashes provide cross-role differential checking,
not an independent known-answer oracle. Earlier formal preflight passed with
the exact retained generic-C descriptor. A clean manager worktree received the
private bundle, but offline staging found a duplicate-copy bug because the
intrinsic role aliases the Saturn ELF. The incomplete private stage is
preserved; it has no plan or workload descriptor. No image build or FireSim
task has been dispatched. A deduplicating stage fix is committed separately
before creating a new stage and running exact-ID preflight.

## Next gates

1. Independently verify bundle member allowlist, hashes, selectors, command
   generation and output parser; run available runtime correctness checks.
2. Re-run formal read-only preflight using the exact retained descriptor ID
   plus the newly staged workload ID. Do not delete generated descriptors or
   broaden the source allowlist.
3. Only after those gates pass, dispatch one five-role pilot batch on an
   exclusively reserved compatible worker, preserve failures per role, and
   verify clean shutdown/postflight.
4. Use results to screen more TSVC kernels. Reserve `s242` and a memory kernel
   as held-out cases before calibration; keep custom FP64/integer kernels as
   complementary tests.

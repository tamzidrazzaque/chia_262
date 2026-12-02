# Saturn cost-model coordination

This file is the single coordination record for Saturn cost-model work. Update
it when the source-of-truth branch, active experiment, worker assignment, or
handoff changes. Resuming agents should read it before editing or launching a
run.

## Source of truth

- Canonical branch: `codex/saturn-cost-model-implementation`
- Primary worktree: `/tmp/saturn-canonical` (created from the published
  canonical branch on 2026-12-01; the earlier path named below is not
  registered in this checkout)
- Canonical HEAD at reconciliation: `3c44eb9` (published on `origin/codex/saturn-cost-model-implementation` before the current status update)
- Remote status at worktree creation: `origin/codex/saturn-cost-model-implementation`
  equaled canonical HEAD. Commit and push new reviewed work from this worktree.
- Published predecessor: `origin/research/rocket-vector-cost-model` at
  `3a24cb3` is 32 commits behind canonical. The local branch in
  `/scratch/trazzaque/Corey` is at `5b023ff` and 70 commits behind canonical;
  it has unrelated/unreviewed dirty edits. Preserve them in place. Commit
  `ee15df5` exists in
  canonical history and is exactly 38 commits behind HEAD, but has no
  registered worktree. Do not merge or overwrite the stale scratch tree
  wholesale. Preserve it as an audit snapshot.
- `publish-saturn-hardware-review` at `4f069b2` is 62 commits behind and an
  ancestor of canonical HEAD, not a separate source of newer committed changes. Its untracked
  `publish-batch-*.json` files remain preserved in its worktree; all 46 paths
  they reference are already present in canonical. Do not treat the batch
  files as source artifacts.
- `/tmp/saturn-targeted-current` is a detached reference worktree at
  `3a24cb3`, with an untracked `compiler_kernels_c` directory. It is not a
  canonical edit location. The earlier codegen note there is superseded by the
  hash-bound target screen now in canonical; retain the checkout until reviewed
  and do not copy its stale compiler outputs.
- `/tmp/tsvc-rvv-integration` is an independent, clean upstream TSVC-RVV clone
  at `70718d5`; `/tmp/tsvc-rvv-saturn-pilot` is a private, non-Git overlay
  containing selected role builds and a narrowly patched intrinsic reference.
  Both remain outside the canonical repository; only sanitized hashes and
  codegen findings are recorded here.
- `/tmp/firesim-b2211da` is a detached FireSim source checkout at `b2211da3`,
  with no dirty files. It is not a Saturn application worktree.
- `/tmp/gcc-memory-model-v1/minisrc` is not a Git worktree. The existing GCC
  build is shared experimental infrastructure and is not copied into Git.
- `/scratch/trazzaque/chia_262` is a separate clone on
  `research/boom-informed-cost-model`, with only untracked BOOM experiment
  outputs. It is not part of the Saturn worktree set and was left untouched.

Do not reset, force-checkout, delete a worktree, or remove experiment artifacts
as part of routine coordination. Use the primary worktree for new source
changes; retain build directories only when they hold provenance or results
needed by an active experiment.

Only the registered worktrees listed by `git worktree list` were verified in
this session. Previously reported paths that are not registered remain
untouched; re-audit them before future consolidation.

## Experiment status

| Workstream | Status | Next gate |
|---|---|---|
| Memory C autovectorization kernels | Local correctness passed: 60/60 runtime-count cases and 4/4 fixed-trip checkers. The matched profile-interface GCC screen passed QEMU for scalar, Rocket, Saturn x1, issue-only and x2. At stride 176, x1 selects RVV at N=8/16; Rocket at N=16; x2 remains scalar; issue-only is byte-identical to Rocket. Only three distinct ELFs exist. The single FireSim run produced 35/35 valid rows each for scalar and Saturn x1; Rocket failed at N=16, trial 5, so its partial data are excluded. Sanitized measurements show x1 median raw cycles/call about 2.79x scalar at N=8 and 2.20x at N=16, one boot only. | Preserve the candidate slowdown as preliminary evidence; use it to guide the next cost sensitivity experiment. Counter semantics and cross-run reproducibility remain open. |
| Memory cost profile | Three bounded profile coefficients are available through one reusable rebuilt GCC driver/frontend. Existing configured GCC 15.1 tree was incrementally rebuilt; profile tests pass 6/6. Independent review verified charge sites, tune gates, patch and postimage hashes. Same-compiler cost trace and assembly show x1 N=8 vector cost 18 vs scalar iteration cost 3; x2 vector cost 34 and stays scalar. These are GCC cost units, not cycles. | Complete stride-176 target pilot; do not dispatch duplicate issue-only or x2 ELFs. |
| TSVC direct-strided sensitivity | Fresh GCC 15.1 `-fdump-tree-vect-details` screens on exact overlay source show `s2102`'s inner FP32 store loop (256 iterations, 1024-byte stride) crosses a codegen boundary when only `riscv-saturn-direct-strided-request-cost` changes: 0 emits `vsse32.v` at vector body cost 1 / scalar iteration 1 / VF8 / threshold 7; 1 costs 9 and remains scalar; 2 costs 17 and remains scalar. Object hashes and assembly evidence are in `hardware_review/tsvc-rvv-pilot/s2102-cost-sensitivity.json`. Cost 0 is a sensitivity endpoint, not a recommendation; no runtime correctness or cycles yet. | Add `s2102` as a TSVC target candidate only after the exact `s116` runtime/counter lane is operational. Its measurement should compare scalar, stock, Saturn profiles, profitability bypass and an audited intrinsic when semantics permit. |
| FP/memory hand-written characterization | Existing direct-assembly measurements are already recorded. Do not repeat equivalent microbenchmarks. Their cycles describe the recorded hot microbenchmarks, not GCC cost units or whole applications. | Reuse measurements to choose targeted compiler-generated cases. |
| Data-movement C kernels | QEMU correctness passed; stock Rocket/Saturn generated code is identical for the current C kernels. They do not exercise register-only slide/gather operations. | Keep as negative-control evidence; use existing assembly results for slide/gather unless a C compiler decision can be shown to differ. |
| Arithmetic C kernels | Corrected the division checker/reference mismatch and stale divide claim. All 18 scalar/Rocket/Saturn screen binaries passed QEMU at VLEN256; N=128 remains held out. Rocket/Saturn code is identical for the arithmetic trip-count sweep. | Keep as a null calibration screen; no cycles. |
| Compiler-kernel mixed suite | Corrected C division check passes QEMU. A matched existing GCC emits different reduction loops: Rocket uses scalable runtime AVL; Saturn uses fixed `e64,m1` AVL=2. GCC trace reports the first Saturn two-lane candidate is not profitable (`vector cost 4 / scalar cost 2 >= VF 2`), then emits a fixed-width SLP fallback. Scalar control now disables loop-to-`memcpy` formation. | Use the new seven-trial, 2,048-call target-cycle probe once the minimal generic intake is independently reviewed. |
| NAB/MCF application feedback | MCF audit found the prior unalign-cost perturbation produced an ELF identical to its matched no-op build. Its historical cycle deltas are confounded by compiler epoch and are not evidence of a cost-model win. | Keep those results labeled exploratory/no-op. Resume application evaluation only for a hash-bound candidate with an actual codegen change and valid workload-cycle receipt. |
| NAB x2 admission | Exact x2 ELF and QEMU correctness exist, but official `runcpu`/manager admission is incomplete; concurrent shared SPEC builds and a full licensed-toolchain filesystem were the reported gates. | Recheck shared build/storage state before any official validation. Do not rebuild or substitute the candidate ELF. |
| FireSim | v006 infrasetup and one guarded workload run completed on the accepted Saturn image. The RVV probe passed at VLEN256; UART had one successful completion and clean shutdown; postflight is idle. Scalar and Saturn x1 each passed 35 rows. Rocket failed at N=16 trial 5 with status 2 and only 33 rows, so the overall three-role comparison is marked failed and Rocket partial rows are excluded. A later read-only audit of private raw evidence found only the harness's combined correctness/counter failure and a PASS banner in stdout; there is no explicit mismatch, so a specific Rocket correctness failure is not established. Raw logs remain private; sanitized summaries are in `hardware_review/characterization/stride176-compiler-v1/`. | Do not retry the Rocket case. Keep passing target timing preliminary because cycle-counter semantics are not independently certified. Proceed with the TSVC compatibility pilot when its measurement boundary is audited. |
| TSVC-RVV `s116` pilot | The private overlay builds five fixed role invocations from four static ELF files. Stock and Saturn keep `s116` scalar; bypass emits a distinct SLP vector sequence; intrinsic uses the Saturn ELF with `s116_ref`. Bundle hashes, selectors, output parser and alias-deduplicating stage were verified. Original guest construction/image checks passed; its guarded run panicked in early Linux init before launch. A fresh retry stage passed bundle, stage, image, and platform checks, but guarded infrasetup then failed before FireSim dispatch because the manager sourced `sourceme-manager.sh` outside `sims/firesim`; this left its installed Python env inactive and lacked `mypy_boto3_ec2`. Both attempts have no TSVC output/timing; the worker is idle. Neither failure implicates TSVC/compiler. The correct already-installed manager environment and working directory were verified read-only. | Preserve both failed samples. Continue only through a new stage/sample and exact-ID preflight, using the pinned `sims/firesim` cwd before sourcing; no package/toolchain/platform rebuild or guard bypass. Keep hardware work bounded and return to local/codegen work if a properly sourced normal preflight/infrasetup still fails. |
| FireSim admission (read-only check, 2026-12-02) | The 470 untracked paths were 234 existing SPEC descriptor/README pairs plus one retained generic-C descriptor/README pair. Their exact SPEC IDs are pinned in `saturn_spec/spec_workload_allowlist.json` (SHA-256 `f38f73a79ea6ce7027cc4444ede6a9c835f7b7122047598f1e1cbedc53619759`). The source-status check admits only those exact SPEC IDs, the exact retained generic-C ID, explicitly supplied stage IDs, and only JSON descriptor/README files. Formal stage-specific preflight passed with the exact retained and TSVC stage IDs: worker idle, accepted image/driver/SDK/shell, about 12.14 GB free. One guest build passed image verification. The single guarded run then failed before the workload launch marker with a Linux kernel panic; no TSVC output/cycle evidence exists. Watchdog stopped the exact driver and idle postflight passed. | Preserve the failed attempt. Do not repeat the same consumed task; only a fresh, guarded sample after current preflight can retry. Avoid expanded boot debugging. |
| Profiling | Existing profiles still do not establish dynamic hotness for affected NAB regions. | Use separate diagnostic binaries only when a concrete candidate/application question justifies profiling; preserve performance binaries. |
| CHIA feedback | The detailed final `RVVM1SI` N=8 trace resolves the issue-only boundary: vector body cost/threshold is Rocket 10/12, Saturn x1 18/8, issue-only 20/15; scalar iteration cost is 3. Issue-only is scalar at N=8 and vector at N=16. The body-only ratio missed GCC's prologue/outside threshold calculation. CHIA proposed coefficient 1 as a local sensitivity; predicted performance remains unknown. A workflow audit found numeric CHIA feedback already consumes completed cycle receipts, but the structural proposer is a one-shot V3-seeded proposal and does not ingest its previous proposal outcome. | Preserve the 28-parameter numeric search as baseline. The next structural-loop increment should accept only a reviewed, hash-bound prior proposal plus an evaluation packet (patch/build hashes, complete GCC trace/threshold, codegen/ELF delta, correctness, parent/baseline cycles and limitations), then require CHIA to judge its prediction and justify the next hypothesis. Do not call the existing proposal flow autonomous optimization. |
| Canonical regression tests | `299 passed` excluding `test_zstd_guest_archive.py` (environment lacked `ray`); focused profile/generic tests pass, including a stride-176 execution-receipt test. | Preserve the missing-`ray` limitation; do not install a dependency just for this pass. |

## Workload transition

SPEC2017 results and private artifacts remain preserved, but MCF/NAB are no
longer the primary calibration workloads. The next primary-workload candidate
is upstream TSVC-RVV at commit
`70718d5eaf03e8112be95d1f7439f81278f13881`. Upstream remains untouched and no
source is vendored in Git. An isolated private overlay built static Linux
scalar, stock, Saturn, and bypass role ELFs with the incremental GCC;
intrinsic references reuse Saturn. Four 10-iteration role ELFs are now built
and hash-bound in a private bundle; stock and Saturn keep `s116` scalar, while
the bypass role emits an SLP vector block. The explicit `s116_ref` uses the
Saturn ELF. Its dynamic VL loop is patched privately. The nontrivial-input
full-array hash and fixed timing contract are implemented and static bundle
checks pass. The first guarded run panicked in early Linux init before the
runner launch marker. A new sample passed bundle/stage/image verification and
fresh preflight, but guarded infrasetup failed before FireSim dispatch because
`sourceme-manager.sh` was invoked outside `sims/firesim`; the installed Python
environment was not activated and `mypy_boto3_ec2` could not import. The worker
was idle afterward. Neither attempt produced TSVC output or cycle data. A
read-only check confirmed the dependency is already installed and the script
works when sourced from the pinned `sims/firesim` directory. The consumed
stage is preserved; the adapter admits only its exact ID plus the current
stage, so subsequent work requires a new fresh stage and exact-ID preflight.

Use matched roles: scalar, stock GCC, Saturn-tuned GCC, profitability-bypass
control, and individually audited RVV intrinsic reference. Bypass affects the
profitability veto, not legality. Do not assume intrinsic references are
Saturn-optimal; upstream `s000_ref` and `s4115_ref` contain clear
uninitialized-`vl` loop-increment behavior. Preserve upstream untouched and
repair only a private copy if using those kernels. TSVC covers FP32, LMUL1/2/4/8
and fixed sizes; custom C kernels remain necessary for FP64, integer, stride and
short-trip boundaries. Freeze `s242` plus one memory kernel as held-out tests.
Full transition details are in `SATURN_COST_MODEL_PLAN.md`.

The local TSVC shortlist remains narrow. Keep `s116` as the first
cost-discrimination candidate: GCC rejects loop vectorization for dependence;
stock/Saturn reject SLP at cost 19 vs scalar 9; bypass emits e32,m1 SLP at
VL4 plus a scalar fifth update. `s000` (contiguous FP32 add) and `s1111`
(FP arithmetic with stride-2 output) are positive/control kernels, but their
existing stock/Saturn/bypass codegen is identical. Fresh hash-bound screening
also found a direct-strided request-cost boundary in `s2102`: setting that
coefficient to 0 changes the 256-trip, 1024-byte-stride FP32 inner loop from
scalar stores to `vsse32.v`; coefficients 1 and 2 keep it scalar. Cost 0 is
not yet hardware-justified, especially given the preliminary slowdown at
stride 176. See the machine-readable screen in the TSVC pilot directory. The
older `local-codegen.json` documents s000/s1111, not the s116 bundle. Keep
`s116` as the first runtime/counter validation; if that lane works, measure
the s2102 sensitivity as an additional decision-discrimination workload.

## Agent assignments

Assignments are logical ownership, not permission for overlapping edits. Only
the hardware coordinator may dispatch tasks or alter worker state.

- Coordinator (`/root`): integrate work, maintain this file, review provenance,
  run focused validation, commit and push completed milestones.
- Memory (`/root/strided_cost_impl`, completed): owns the isolated memory C
  suite; no more edits unless a new same-compiler result is available.
- Arithmetic (`/root/arithmetic_kernels`, completed): added trip-count sweep,
  corrected division reference and RVV documentation; local QEMU validation.
- Data movement (`/root/data_movement_kernels`, completed): existing negative
  codegen comparison; do not repeat hardware runs without a distinct C binary.
- Calibration (`/root/calibration_config`, completed): profile package naming,
  schema and patch checks are complete; no GCC or hardware run was performed.
- Application (`/root/mcf_evidence`, completed): MCF provenance audit; no
  application run until a candidate changes generated code.
- Worktree reconciliation (`/root/worktree_audit`, completed): dirty scratch
  adaptive edits are superseded by newer canonical versions. The parked RTL
  probe patch and extra boot-causal evidence exist only in the stale scratch
  tree; preserve them there and do not resume RTL work as part of this campaign.
- Reduction measurement (`/root/reduction_cycle_harness`, completed): added a
  bounded `rdcycle` harness and QEMU correctness screen; no dispatch.
- CHIA review (`/root/chia_dirty_review`, completed): confirmed both sanitizer
  fixes and 26 focused tests; no remaining issue.
- Hardware (`/root/firesim_coordinator`, completed): extended and verified the
  generic C lane, then ran one v006 stride-176 task. It preserved the Rocket
  role failure, validated the scalar and Saturn x1 rows, and verified clean
  shutdown and worker-idle postflight. No retry was performed.
- TSVC-RVV (`/root/tsvc_rvv_integration`, completed local build preparation):
  audited upstream and built four role ELFs. Correctness remains pending; the
  coordinator added exact-output-hash instrumentation and the fixed adapter.
- Hardware readiness (`/root/firesim_coordinator_next`, completed read-only):
  audited all 470 generated descriptor paths and passed formal preflight with
  the one exact retained generic ID. No state changed and no task was
  dispatched.
- CHIA evidence review (`/root/chia_memory_feedback`, completed): confirmed
  the existing proposal-only interface and need to include matched compiler
  evidence alongside the stride-176 target record.
- CHIA proposal review (`/root/chia_proposal_review`, completed first review):
  correctly flagged missing detailed coefficient-1 threshold evidence. A
  second review could not resume due collaboration storage exhaustion. The
  corrected proposal is schema-validated but remains a sensitivity, not an
  approved generalized coefficient.
- Hardware coordinator: before dispatch, refresh the reviewed preflight, verify
  worker exclusivity, admitted hashes and capacity, and preserve all receipts.

When an agent resumes after compaction, it must read this file, check current
`git status`, and report its exact files and hashes before starting any build
or hardware task. Do not let parallel agents share a compiler build directory,
SPEC output root, or FireSim worker.

## Immediate pending tasks

1. Preserve the completed same-compiler profile GCC boundary screen and exact
   N=1/2/4/8/16 results, including the reconciled N=8 profitability thresholds.
2. Preserve the partial stride-176 target result and Rocket failure separately;
   do not rerun without a new falsifiable hypothesis.
3. Record the consumed TSVC pilot as a pre-workload Linux boot failure. It
   generated no correctness hashes or target-cycle rows; do not call manager
   exit status a workload pass.
4. Continue TSVC kernel screening, correctness-contract review, and compiler
   diagnostics locally. Only the hardware coordinator may attempt a fresh
   guarded pilot, after exact-ID preflight; stop after one retry if boot fails
   again.
5. Independently review CHIA's corrected issue-cost sensitivity and record
   exact compile argv/profile hashes before implementing a parameter change.
6. Keep TSVC as the intended next calibration workload, but do not promote it
   until target correctness and per-kernel cycle measurement pass. Reserve
   held-out kernels before calibration begins.
7. Commit and push reviewed source, tests, profile definitions, summaries, and
   sanitized results. Never add licensed SPEC artifacts or raw private manager
   logs.

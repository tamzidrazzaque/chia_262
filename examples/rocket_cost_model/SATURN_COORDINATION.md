# Saturn cost-model coordination

This file is the single coordination record for Saturn cost-model work. Update
it when the source-of-truth branch, active experiment, worker assignment, or
handoff changes. Resuming agents should read it before editing or launching a
run. Standing research and engineering guidance is in
[`SATURN_RESEARCH_CHARTER.md`](SATURN_RESEARCH_CHARTER.md); read it on every
resume. This file is live execution state; `SATURN_COST_MODEL_PLAN.md` is the
technical roadmap.

## Source of truth

- Canonical branch: `codex/saturn-cost-model-implementation`
- Primary worktree: `/tmp/saturn-canonical` (created from the published
  canonical branch on 2026-12-01; the earlier path named below is not
  registered in this checkout)
- Canonical HEAD before this status update: `ad96ac4` on `origin/codex/saturn-cost-model-implementation`; worker 2 is idle after s2102 timeout, and s31111 image construction is blocked by the missing Buildroot base artifact.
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
| Memory C autovectorization kernels | Local correctness passed: 60/60 runtime-count cases and 4/4 fixed-trip checkers; matched profile-interface QEMU checks passed for scalar, Rocket, Saturn x1, issue-only and x2. The prior accepted-target sample has complete scalar/x1 rows and remains the only usable comparison. New worker-2 sample 7 is separate: scalar passed 35/35; Rocket exited 132 with no rows; x1 exited 2 after 27/35 at N=8 trial 6. All sample-7 non-scalar timings are excluded because the aggregate failed; the runner cannot distinguish bad output from a zero cycle delta. See `hardware_review/characterization/stride176-compiler-v1/worker2-sample-7-partial-result.json`. | Retain sample 7 as a failed attempt, separate from the prior preliminary result. Do not retry through the current fixed three-role adapter without a new admitted contract. Counter semantics and cross-run reproducibility remain open. |
| Memory cost profile | Three bounded profile coefficients are available through one reusable rebuilt GCC driver/frontend. Existing configured GCC 15.1 tree was incrementally rebuilt; profile tests pass 6/6. Independent review verified charge sites, tune gates, patch and postimage hashes. A fresh compile-only grid shows independent sensitivity: issue increments add 2 body units; request increments add 16 at `cnunits=8`; issue 1 flips N=8 to scalar while preserving N=16 vector, and request 2 scalarizes both. All newly compiled kernel objects match prior QEMU-passed profile objects by SHA-256. Cost units are not cycles. The prior complete scalar/x1 FireSim sample remains preliminary; sample 7 is incomplete. | Use the grid as compiler-decision evidence only; no new ELF was run and there are no new target timings. Keep sample 7 excluded from candidate comparisons. |
| TSVC direct-strided sensitivity | Exact s2102 FP32 store trace changes scalar at request=1 to `vsse32.v` at request=0 (body cost 9→1, VF8). Both matched roles pass QEMU with nonzero full-matrix oracle (sum=256, FNV `acd96c78c2c8fb25`); source/oracle receipt SHA `908d0803…57d91de`, fixed manifest SHA `495078db…2892225`. A compile-only cross-pattern sweep now confirms issue +1 adds one body-cost unit per operation and request +1 adds 8 per operation: the two-op stride-176 loop changes +2/+16, while the contiguous negative control is invariant. Issue-only scalarizes stride176 N=8 only; request+1 rejects vectorization at N=8/32/256; N=64 remains held out. Record `hardware_review/characterization/direct-strided-cost-sensitivity-20261202/result.json` SHA `0787f58e…8f05da`. No executable/correctness or target timing from that sweep. | The exact s2102 pair has now passed stage verification and fresh preflight; one worker-2 pilot is authorized. Treat the sweep as cost/codegen evidence only and request=0 as a sensitivity endpoint, not a general recommendation. |
| CHIA structural proposal | A proposal-only call ran through the existing manager runtime with the hash-bound coefficient grid, RTL/GCC evidence and s2102 limitations. `proposals/structural-followup-20261202t073657z-23123b82.json` has SHA-256 `28395d7472fe1d6a99733cbd456906d60c0e5fbd5a2efd00d22480ff4b360a85`. CHIA suggests issue=1/request=2 as an experiment to delay short-trip direct-strided vectorization. The request term moves GCC body cost much more strongly than issue in the measured grid; its performance prediction relies on one complete, fixed-order stride-176 target comparison. The repeat's vector roles failed. Under request=2, s2102's one-store body is also predicted to stay scalar at its 256-iteration loop, so this profile is not guaranteed to preserve long-trip vectorization across patterns. | Treat this as a CHIA hypothesis, not an implemented or validated model. Compare its prediction with the stronger-oracle s2102 result and send that outcome back to CHIA. Test issue-only, request-only and pattern-aware alternatives on multiple access patterns and a held-out trip count before generalizing. |
| FP/memory hand-written characterization | Existing direct-assembly measurements are already recorded. Do not repeat equivalent microbenchmarks. Their cycles describe the recorded hot microbenchmarks, not GCC cost units or whole applications. | Reuse measurements to choose targeted compiler-generated cases. |
| Data-movement C kernels | QEMU correctness passed; stock Rocket/Saturn generated code is identical for the current C kernels. They do not exercise register-only slide/gather operations. | Keep as negative-control evidence; use existing assembly results for slide/gather unless a C compiler decision can be shown to differ. |
| TSVC `s31111` reduction control | A diagnostic source epoch checks the computed 32-element reduction against a volatile sequential scalar sum after BENCH_STOP and hashes all inputs. Scalar, stock, Saturn, bypass and intrinsic-selector pass QEMU with result bits `0x4205e000`, input FNV `a7e1574711afa3a1`; receipt `hardware_review/tsvc-rvv-pilot/s31111-diagnostic-qemu-oracle.json` (SHA-256 `66289855…71b51af`). The fixed generic-C contract now accepts five logical roles backed by four unique ELFs, checks both PREFAULT/measured oracle records, timing-row validity and cross-role full-array checksum consistency. Focused adapter suite: 19 tests pass. Private bundle SHA-256 `5978acbee9a3045f4ce938916155d8328d0880220068908a791ac12b8f83d247`; manifest SHA-256 `a5e16f3fc891b93200aa671ce3b9101de8872573cd02824342bdf3bc91d48de3`. QEMU cycles remain excluded. | Stage only after s2102's authorized pilot and worker availability; measure distinct codegen roles only, not the intrinsic alias as a duplicate ELF. |
| Broader TSVC codegen screen | Existing `s1112` artifacts differ in static function size (stock 202 vs Saturn 176 instructions), but the steady m1 loop is identical and the changed tail is dormant at VLEN256/LEN=32000. `s112` has a live seven-element tail and a cost-estimate difference, but its dominant loop is also identical; no runtime-correctness receipts exist for either case. Direct-strided coefficient changes do not affect these contiguous kernels. | Do not reserve standalone hardware slots. Keep s1112 as a static-count caution and s112 as a future expected-width/tail diagnostic if batched. Detailed screen and limits are in `SATURN_COST_MODEL_PLAN.md`. |
| Arithmetic C kernels | Corrected the division checker/reference mismatch and stale divide claim. All 18 scalar/Rocket/Saturn screen binaries passed QEMU at VLEN256; N=128 remains held out. Rocket/Saturn code is identical for the arithmetic trip-count sweep. | Keep as a null calibration screen; no cycles. |
| Compiler-kernel mixed suite | Corrected C division check passes QEMU. A matched existing GCC emits different reduction loops: Rocket uses scalable runtime AVL; Saturn uses fixed `e64,m1` AVL=2. GCC trace reports the first Saturn two-lane candidate is not profitable (`vector cost 4 / scalar cost 2 >= VF 2`), then emits a fixed-width SLP fallback. Scalar control now disables loop-to-`memcpy` formation. | Use the new seven-trial, 2,048-call target-cycle probe once the minimal generic intake is independently reviewed. |
| NAB/MCF application feedback | MCF audit found the prior unalign-cost perturbation produced an ELF identical to its matched no-op build. Its historical cycle deltas are confounded by compiler epoch and are not evidence of a cost-model win. | Keep those results labeled exploratory/no-op. Resume application evaluation only for a hash-bound candidate with an actual codegen change and valid workload-cycle receipt. |
| NAB x2 admission | Exact x2 ELF and QEMU correctness exist, but official `runcpu`/manager admission is incomplete; concurrent shared SPEC builds and a full licensed-toolchain filesystem were the reported gates. | Recheck shared build/storage state before any official validation. Do not rebuild or substitute the candidate ELF. |
| FireSim | Worker 1 remains blocked at source-status preflight due to unrelated untracked workload descriptors; no changes made there. Worker 2 s2102 sample 3 timed out with no recoverable workload result; exact-driver stop and idle postflight passed. A fresh worker-2 linked worktree with all five accepted pins clean, plus a private source shadow at `fbb948c`, is verified. New stage `s31111-cycle-v1-sample-001` passed `verify_stage`; image ID begins `c4894e92`. Guarded FireMarshal stopped before image construction because its task graph requests `br.bb66.img` via `buildBaseImage`; the accepted tree has no exact artifact or receipt, and the reviewed guard has no allow path. Worker 2 remains idle. | Preserve the stage and failed gate log. Do not alter/bypass the guard or substitute another base image. Continue with local candidate screening; target dispatch requires an existing exact artifact or a separately reviewed build path. |
| TSVC-RVV `s116` pilot | Retry-03 sample-3 panicked before workload launch and was stopped. UART archive is at `/home/ubuntu/cs262_compiler/saturn-spec-lane/failed-guest-archives/tsvc-s116-retry-03-sample-3-worker1/`; UART SHA `7cd073ca78a4202ffbb25ee06136408dd70bb0fdf4db6e49d91f6c0c0ce9c3e6`; failure receipt SHA `b6fd043226f2ba107dbe07bf3c2e8a1dbf2670cbc84af14fd646df2453aaa946`. Post-stop remote check found no matching PID and worker idle. A later manager `returncode: 0` completion receipt does not override the archived panic evidence. | Preserve the failed attempt. Do not retry or investigate the RTL failure in this campaign. |
| TSVC-RVV `s2102` | Sample 3 reached the 30-minute bound with the exact FireSim driver still active. UART shows Linux initialization, `/init`, and guest `S99run`'s `launching firemarshal workload` message, emitted immediately before it attempts `/firemarshal.sh`. The generic runner does not print a startup marker to UART: it records identity/probe data in the guest filesystem and redirects per-role output to files. Therefore the quiet UART cannot establish whether `run.sh` started. No role output/checksum, collection/PASS/FAIL, job-exit, or target-cycle evidence was recovered before stop. The reviewed diagnostic stop archived UART at `/home/ubuntu/cs262_compiler/saturn-spec-lane/failed-guest-archives/tsvc-s2102-cycle-v1-sample-003-worker2-timeout-20261202` (UART SHA-256 `d8f0124e83072d8582b6f476298b5382d5d0a5a09663e9e50fedd0ec40bb6012`; failure receipt SHA-256 `b20bf8f45fa2e51c48e4f06733914251d15683cedf38dfd057eaa03b455347af`). The manager later returned code 0, but its completion receipt (`8891c2f8bc3ba88bbcd510aee58a02cb92a05cc8f37a2a033cb45a0d7acbd7ae`) contains no workload results and does not override the timeout. Worker 2 exact-driver absence and idle postflight passed; accepted AGFI/driver/shell/SDK verified. | Preserve as a bounded timeout with outcome unknown at the guest runner boundary; no performance or correctness rows, no retry. Use s31111 only after its own admission and correctness gates pass. |
| TSVC-RVV `s31111` | Separate diagnostic source epoch passes the post-timing reduction oracle for scalar, stock, Saturn, bypass and intrinsic selector under QEMU. No target timing yet; Saturn/intrinsic selector share an ELF. Worker 1 has no safe admitted source path. Worker-2 stage passes `verify_stage`, but guest image construction is blocked because the pinned FireMarshal recipe requests missing `br.bb66.img`; the exact build action is prohibited by the reviewed guard, and no exact prior artifact exists. No image, installed descriptor, or worker task was created. | Preserve the stage and failure receipt. Do not relax the guard or substitute another base image. Continue local/compiler analysis; resume hardware only if an exact accepted artifact or separately reviewed safe build path becomes available. |
| FireSim admission (read-only check, 2026-12-02) | The 470 untracked paths were 234 existing SPEC descriptor/README pairs plus one retained generic-C descriptor/README pair. Their exact SPEC IDs are pinned in `saturn_spec/spec_workload_allowlist.json` (SHA-256 `f38f73a79ea6ce7027cc4444ede6a9c835f7b7122047598f1e1cbedc53619759`). The source-status check admits only those exact SPEC IDs, the exact retained generic-C ID, explicitly supplied stage IDs, and only JSON descriptor/README files. Formal stage-specific preflight passed with the exact retained and TSVC stage IDs: worker idle, accepted image/driver/SDK/shell, about 12.14 GB free. One guest build passed image verification. The single guarded run then failed before the workload launch marker with a Linux kernel panic; no TSVC output/cycle evidence exists. Watchdog stopped the exact driver and idle postflight passed. | Preserve the failed attempt. Do not repeat the same consumed task; only a fresh, guarded sample after current preflight can retry. Avoid expanded boot debugging. |
| Profiling | Existing profiles still do not establish dynamic hotness for affected NAB regions. | Use separate diagnostic binaries only when a concrete candidate/application question justifies profiling; preserve performance binaries. |
| CHIA feedback | The detailed final `RVVM1SI` N=8 trace resolves the issue-only boundary: vector body cost/threshold is Rocket 10/12, Saturn x1 18/8, issue-only 20/15; scalar iteration cost is 3. Issue-only is scalar at N=8 and vector at N=16. CHIA's issue=1/request=2 remains an unvalidated profile proposal. Its s2102 target sample timed out before guest workload execution and contributes no performance feedback. A workflow audit found numeric feedback can consume completed cycle receipts, but the structural proposer is a one-shot V3-seeded proposal and does not ingest its previous outcome. Independent analysis identified phase/live-lane-aware reduction-plan costing as a separate structural hypothesis from s31111 assembly/GCC records. A critical-cost audit found the reduction-scaling omission applies to V4 only; the later V5 hook excludes reduction statements, and the current memory-profile compiler used for s2102/s31111 has no group-streaming hook. Preserve V5's exclusion if combining models. The reduction hypothesis remains unimplemented, target-untested, and not yet a CHIA-generated proposal. | Preserve the 28-parameter numerical search as a baseline. Do not feed the s2102 timeout as cost/performance evidence. First obtain s31111 hardware results if its worker-2 fresh rootfs/preflight path succeeds; then use its evidence for reduction-cost alternatives. Select a separate memory kernel for target feedback. Record whether a proposal is manual, CHIA-generated, or jointly revised. |
| TSVC `s114` direct-strided candidate | Sanitized screen [`s114-direct-strided-codegen-screen.json`](hardware_review/tsvc-rvv-pilot/s114-direct-strided-codegen-screen.json) binds source/compiler provenance and private VECT/assembly hashes. With direct-strided request cost 1–3, the selected loop uses `vlse32.v` (1024-byte stride), `vle32.v`, `vfadd.vv`, `vse32.v`; request=4 crosses GCC profitability and emits scalar loads/add/store (cost 36 vs scalar 4 at VF8). Explicit `s114_ref` exists, but no QEMU correctness or target result. | Candidate for correctness validation and later hardware evaluation; do not assume request=4 scalar code is faster. Keep held-out cases separate. |
| CHIA feedback | The detailed final `RVVM1SI` N=8 trace resolves the issue-only boundary: vector body cost/threshold is Rocket 10/12, Saturn x1 18/8, issue-only 20/15; scalar iteration cost is 3. Issue-only is scalar at N=8 and vector at N=16. CHIA's issue=1/request=2 remains an unvalidated profile proposal. Its s2102 target sample timed out without recoverable workload results and contributes no performance feedback. A workflow audit found numeric feedback can consume completed cycle receipts, but the structural proposer is a one-shot V3-seeded proposal and does not ingest its previous outcome. Independent analysis identified phase/live-lane-aware reduction-plan costing as a separate structural hypothesis from s31111 assembly/GCC records. A critical-cost audit found the reduction-scaling omission applies to V4 only; the later V5 hook excludes reduction statements, and the current memory-profile compiler used for s2102/s31111 has no group-streaming hook. Preserve V5's exclusion if combining models. The reduction hypothesis remains unimplemented, target-untested, and not yet a CHIA-generated proposal. | Preserve the 28-parameter numerical search as a baseline. Do not feed s2102 as performance evidence. Use s114's distinct decision boundary for local correctness/codegen validation, and consider it for target timing only after the image-build gate is resolved. Record whether a proposal is manual, CHIA-generated, or jointly revised. |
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

The local TSVC shortlist remains narrow. `s116` was the first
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
older `local-codegen.json` documents s000/s1111, not the s116 bundle. The
s116 runtime attempt is stopped after its pre-workload kernel panic; do not
retry it. The one s2102 target sample also timed out before workload execution;
retain it as a failed, non-reproducibility event with no timing rows and do not
retry. Assess s31111 on worker 1 after independent admission checks.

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
- s2102 lane implementation (`/root/nabx2_admission`, complete): the fixed
  two-role scalar/request0 contract and tests are ready; no staging/dispatch.
- CHIA evidence/proposal (`/root/chia_end2end_path`, completed): assembled
  hash-bound evidence and completed a proposal-only call through the manager's
  existing runtime. The sanitized proposal is saved in `proposals/`; no patch,
  build, queue edit, or worker operation resulted.
- Cost-model alternatives (`/root/integer_division_candidate`, completed):
  proposed pattern-aware memory demand, startup-amortized active work, and
  separate SIMD versus iterative arithmetic costs, with falsifiable screens
  and generalization risks. Use as hypotheses, not accepted model changes.
- Hardware ownership: `/root/nabx2_admission` is the designated FireSim
  coordinator for the one authorized s2102 pilot. It stopped s116 using
  reviewed exact-task cleanup and verified worker 1 idle. It established a
  clean linked worker-2 worktree at the accepted pins, staged fresh sample 3
  after sample 2 was consumed by pre-dispatch failures, and passed exact
  pin/source, stage/image and fresh-preflight gates. It is now running only the
  scalar/request0 pilot; no further task may be queued until result and
  postflight review.

When an agent resumes after compaction, it must read this file, check current
`git status`, and report its exact files and hashes before starting any build
or hardware task. Do not let parallel agents share a compiler build directory,
SPEC output root, or FireSim worker.

## Immediate pending tasks

1. Preserve the stopped s116 task evidence and worker-1 idle postflight. Do not
   retry or investigate the RTL failure.
2. Preserve consumed sample 2 and its pre-dispatch failures; keep generated
   runtime-file hashes with the receipts. Fresh sample 3 passed strict
   source/stage/image verification and idle preflight; infrasetup succeeded and
   its sole guarded runworkload is active.
3. Validate scalar/request0 output and cycle results, then verify worker idle
   postflight. Reject partial/failed cycles and preserve the attempt; do not
   enqueue another task until the pilot is reviewed.
4. Treat the completed CHIA proposal as a falsifiable hypothesis, not a
   recommendation. Compare issue-only, request-only and pattern-conditioned
   alternatives across stride-176, s2102, and a held-out access/trip case.
   After valid target results, feed the outcome to CHIA for a revised proposal.
   The proposal→implementation→hardware→feedback loop remains incomplete
   until a proposed change is implemented, measured, and revised from the
   result.
5. Continue local TSVC screening across memory, reductions/data movement and
   arithmetic; keep `s242` plus at least one memory kernel held out. Measure
   only distinct, correctness-ready code and do not infer performance from
   QEMU instruction counts or RVV counts.
6. Return to NAB only after a kernel-level model change demonstrates useful,
   hash-bound hardware feedback; preserve historical runs as separate epochs.
7. Commit and push reviewed source, tests, model proposals, compiler traces,
   and sanitized result records. Keep licensed data, raw manager logs, ELFs and
   raw assembly outside Git.

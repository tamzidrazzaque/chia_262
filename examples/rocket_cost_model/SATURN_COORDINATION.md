# Saturn cost-model coordination

This file is the single coordination record for Saturn cost-model work. Update
it when the source-of-truth branch, active experiment, worker assignment, or
handoff changes. Resuming agents should read it before editing or launching a
run.

## Source of truth

- Canonical branch: `codex/saturn-cost-model-implementation`
- Primary worktree: `/tmp/saturn-cost-model-impl`
- Canonical HEAD: `77c33514639fbe04b2fd9cced85e1bf3c0ee4c33`
- Remote status at reconciliation: `origin/codex/saturn-cost-model-implementation`
  equals canonical HEAD; the experiment updates currently in progress are
  uncommitted in the primary worktree.
- Published predecessor: `origin/research/rocket-vector-cost-model` at
  `3a24cb3` is 28 commits behind canonical. The local branch in
  `/scratch/trazzaque/Corey` is at `5b023ff` and 66 commits behind canonical;
  it has unrelated/unreviewed dirty edits. Commit `ee15df5` exists in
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

## Experiment status

| Workstream | Status | Next gate |
|---|---|---|
| Memory C autovectorization kernels | Local correctness passed: 60/60 runtime-count cases and 4/4 fixed-trip checkers. The matched profile-interface GCC screen passed QEMU for scalar, Rocket, Saturn x1, issue-only and x2. At stride 176, x1 selects RVV at N=8/16; Rocket at N=16; x2 remains scalar; issue-only is byte-identical to Rocket. Only three distinct ELFs exist. The single FireSim run produced 35/35 valid rows each for scalar and Saturn x1; Rocket failed at N=16, trial 5, so its partial data are excluded. Sanitized measurements show x1 median raw cycles/call about 2.79x scalar at N=8 and 2.20x at N=16, one boot only. | Preserve the candidate slowdown as preliminary evidence; use it to guide the next cost sensitivity experiment. Counter semantics and cross-run reproducibility remain open. |
| Memory cost profile | Three bounded profile coefficients are available through one reusable rebuilt GCC driver/frontend. Existing configured GCC 15.1 tree was incrementally rebuilt; profile tests pass 6/6. Independent review verified charge sites, tune gates, patch and postimage hashes. Same-compiler cost trace and assembly show x1 N=8 vector cost 18 vs scalar iteration cost 3; x2 vector cost 34 and stays scalar. These are GCC cost units, not cycles. | Complete stride-176 target pilot; do not dispatch duplicate issue-only or x2 ELFs. |
| FP/memory hand-written characterization | Existing direct-assembly measurements are already recorded. Do not repeat equivalent microbenchmarks. Their cycles describe the recorded hot microbenchmarks, not GCC cost units or whole applications. | Reuse measurements to choose targeted compiler-generated cases. |
| Data-movement C kernels | QEMU correctness passed; stock Rocket/Saturn generated code is identical for the current C kernels. They do not exercise register-only slide/gather operations. | Keep as negative-control evidence; use existing assembly results for slide/gather unless a C compiler decision can be shown to differ. |
| Arithmetic C kernels | Corrected the division checker/reference mismatch and stale divide claim. All 18 scalar/Rocket/Saturn screen binaries passed QEMU at VLEN256; N=128 remains held out. Rocket/Saturn code is identical for the arithmetic trip-count sweep. | Keep as a null calibration screen; no cycles. |
| Compiler-kernel mixed suite | Corrected C division check passes QEMU. A matched existing GCC emits different reduction loops: Rocket uses scalable runtime AVL; Saturn uses fixed `e64,m1` AVL=2. GCC trace reports the first Saturn two-lane candidate is not profitable (`vector cost 4 / scalar cost 2 >= VF 2`), then emits a fixed-width SLP fallback. Scalar control now disables loop-to-`memcpy` formation. | Use the new seven-trial, 2,048-call target-cycle probe once the minimal generic intake is independently reviewed. |
| NAB/MCF application feedback | MCF audit found the prior unalign-cost perturbation produced an ELF identical to its matched no-op build. Its historical cycle deltas are confounded by compiler epoch and are not evidence of a cost-model win. | Keep those results labeled exploratory/no-op. Resume application evaluation only for a hash-bound candidate with an actual codegen change and valid workload-cycle receipt. |
| NAB x2 admission | Exact x2 ELF and QEMU correctness exist, but official `runcpu`/manager admission is incomplete; concurrent shared SPEC builds and a full licensed-toolchain filesystem were the reported gates. | Recheck shared build/storage state before any official validation. Do not rebuild or substitute the candidate ELF. |
| FireSim | v006 infrasetup and one guarded workload run completed on the accepted Saturn image. The RVV probe passed at VLEN256; UART had one successful completion and clean shutdown; postflight is idle. Scalar and Saturn x1 each passed 35 rows. Rocket failed at N=16 trial 5 with status 2 and only 33 rows, so the overall three-role comparison is marked failed and Rocket partial rows are excluded. Raw logs remain private; sanitized summaries are in `hardware_review/characterization/stride176-compiler-v1/`. | Do not retry the Rocket case. Keep passing target timing preliminary because cycle-counter semantics are not independently certified. Proceed with the TSVC compatibility pilot when its measurement boundary is audited. |
| Profiling | Existing workload profiles are not sufficient to assert dynamic hotness for MCF regions. | Use separate diagnostic binaries only when a concrete candidate/application question justifies profiling; preserve performance binaries. |
| CHIA feedback | Review caught and fixed two missed integration gates: preparation's reference-output digest is now narrowly allowlisted only as a 64-hex hash, and proposal context is sanitized before model submission. Independent review confirmed both fixes; focused recovery/feedback tests pass. | Commit and preserve this integration as prior-work feedback machinery. |
| Canonical regression tests | `299 passed` excluding `test_zstd_guest_archive.py` (environment lacked `ray`); focused profile/generic tests pass, including a stride-176 execution-receipt test. | Preserve the missing-`ray` limitation; do not install a dependency just for this pass. |

## Workload transition

SPEC2017 results and private artifacts remain preserved, but MCF/NAB are no
longer the primary calibration workloads. The next primary-workload candidate
is upstream TSVC-RVV at commit
`70718d5eaf03e8112be95d1f7439f81278f13881`. Upstream remains untouched and no
source is vendored in Git. An isolated private overlay built static Linux
scalar, stock, Saturn, and bypass role ELFs with the incremental GCC;
intrinsic references reuse Saturn. Three selected refs have a private
`vl`-increment fix. For `s000`/`s1111`, stock, Saturn, and bypass emit identical
vectorized C loops; scalar emits non-vector code. The explicit references use
e32,m8 while compiler-generated loops use e32,m1. ABI/disassembly checks pass,
but runtime selection, counter output, and correctness are still unverified.
Do not move CHIA calibration until accepted-image cycle readback,
timing-boundary audit, per-kernel correctness, and clean shutdown pass.

Use matched roles: scalar, stock GCC, Saturn-tuned GCC, profitability-bypass
control, and individually audited RVV intrinsic reference. Bypass affects the
profitability veto, not legality. Do not assume intrinsic references are
Saturn-optimal; upstream `s000_ref` and `s4115_ref` contain clear
uninitialized-`vl` loop-increment behavior. Preserve upstream untouched and
repair only a private copy if using those kernels. TSVC covers FP32, LMUL1/2/4/8
and fixed sizes; custom C kernels remain necessary for FP64, integer, stride and
short-trip boundaries. Freeze `s242` plus one memory kernel as held-out tests.
Full transition details are in `SATURN_COST_MODEL_PLAN.md`.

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
- TSVC-RVV (`/root/tsvc_rvv_integration`, completed local pilot preparation):
  audited upstream, built four role ELFs, and compared C loops with intrinsic
  references in a private overlay. No runtime or hardware execution yet. See
  `hardware_review/tsvc-rvv-pilot/` and the workload-transition section.
- Hardware coordinator: before dispatch, refresh the reviewed preflight, verify
  worker exclusivity, admitted hashes and capacity, and preserve all receipts.

When an agent resumes after compaction, it must read this file, check current
`git status`, and report its exact files and hashes before starting any build
or hardware task. Do not let parallel agents share a compiler build directory,
SPEC output root, or FireSim worker.

## Immediate pending tasks

1. Preserve the completed same-compiler profile GCC boundary screen and exact
   N=1/2/4/8/16 results.
2. Preserve the partial stride-176 target result and Rocket failure separately;
   do not rerun without a new falsifiable hypothesis.
3. Establish TSVC's accepted Linux ABI and cycle-counter smoke tests, audit
   per-kernel timing boundaries, then run a small pilot and held-out set.
4. Keep TSVC secondary until its compatibility/cycle gate passes; then make it
   the primary CHIA calibration workload.
5. Commit and push reviewed source, tests, profile definitions, summaries, and
   sanitized results. Never add licensed SPEC artifacts or raw private manager
   logs.

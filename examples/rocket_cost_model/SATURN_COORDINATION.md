# Saturn cost-model coordination

This file is the single coordination record for Saturn cost-model work. Update
it when the source-of-truth branch, active experiment, worker assignment, or
handoff changes. Resuming agents should read it before editing or launching a
run. Standing research and engineering guidance is in
[`SATURN_RESEARCH_CHARTER.md`](SATURN_RESEARCH_CHARTER.md); read it on every
resume. This file is live execution state; `SATURN_COST_MODEL_PLAN.md` is the
technical roadmap.

## Source of truth

### Active checkpoint (Dec 2, 2026)

- This checkpoint started from canonical commit `607b344` (`docs(saturn): refresh coordination checkpoint`), published on `origin/codex/saturn-cost-model-implementation`. The current compiler-trace additions are the uncommitted work being recorded here.
- The authorized fresh s2102 sample-4 runner stage was prepared offline with the exact sample-3 scalar/request0 ELF hashes and a runner-only observability change. Its focused source-copy tests pass 20/20 (27 subtests); generated shell passes `sh -n`; other workload runners are unchanged. The single guarded image-build attempt stopped before image creation or dispatch because FireMarshal requested `br.a7a9.img` via prohibited `buildBaseImage`. Private failure receipt SHA-256 `0f6176bf74004d263203d1afcbf5805ef292a1c67587398cdc361aa962fb90b1`. Stage verification passed; accepted source pins and protected base hashes remained unchanged. Worker 2 post-build read-only preflight passed idle with no reservation, accepted AGFI/driver/shell/SDK, and 46.25 GB free (receipt SHA-256 `abb3312fe80d27889d5dccaa01b8cb724cb4508ec98c5620dd5a7db3558e5c94`). Do not alter the guard, substitute a base image, or retry. Preserve sample 3 separately.
- A current-profile compile-trace reproduction of the CHIA reduction proposal is now recorded in [`reduction-cost-repro-current-profile.json`](hardware_review/characterization/reduction-cost-repro-current-profile.json). For `reduce_sum` the current compiler reports body 3, scalar iteration 2, estimated VF2, no fold-left body record; the scalable candidate initially passes, before later fixed-width SLP/VLS selection. The historical 4/2/VF2 trace was not reproduced and its cause remains unknown. Decline the proposed 4→3 cost for this case; this is not a result for TSVC s31111.
- Worker 1 admission mismatch is resolved through an already-existing isolated clean source copy, not by changing the shared checkout. The shared checkout's 482 untracked paths are exactly the 234 pinned SPEC descriptor/README pairs and seven generic-C pairs; all source pins are otherwise clean. The isolated worker-1 source lock passes fresh preflight at the accepted pins; worker 1 is idle, no reservation is held, and 7.74 GB is free. There is no worker-1-bound stage or image ready to run. Keep the shared source checkout untouched and stage any future job through the isolated lane.
- A hash-bound CHIA follow-up evidence packet is in [`chia-followup-context-v2.json`](hardware_review/characterization/chia-followup-20261202/chia-followup-context-v2.json) and [`proposal-evidence-v2.json`](hardware_review/characterization/chia-followup-20261202/proposal-evidence-v2.json). After receiving the reduction trace falsification and s2102 boundary (without target-performance claims), CHIA proposed active-lane request costing (`saturn-struct-20261202t114112z-f8595722`). Independent review [`proposal-review-v2.json`](hardware_review/characterization/chia-followup-20261202/proposal-review-v2.json) rejected it as not actionable because no GCC trace demonstrates a proven active-lane bound below `cnunits` or reaches a cost consumer. No compiler patch/build/task resulted. This is a CHIA proposal → compiler-evidence feedback → reviewed rejection, not a performance feedback loop; s2102 has no target cycles.
- A pinned-source audit now makes the reachability limitation concrete: direct-strided load/store cost sites in GCC pass `vect_nunits_for_cost(vectype)` as the request record count, and the RISC-V hook receives no remaining trip count or active VL. See [`active-lane-request-cost-consumer-audit-20261202.json`](hardware_review/characterization/active-lane-request-cost-consumer-audit-20261202.json). A future model needs an explicitly designed vectorizer-level loop/phase input or aggregate formulation; it is not a coefficient-only change.
- The exact TSVC s31111 diagnostic-source trace is now captured in [`s31111-current-profile-cost-trace-20261202.json`](hardware_review/characterization/s31111-current-profile-cost-trace-20261202.json). Its four-iteration `test` reduction loop has body 3/scalar 2 but minimum profitability threshold 6 (and a VF2 fallback threshold 8), so loop vectorization rejects it; reduction cost is inside=0/prologue=1/epilogue=2, with no fold-left body charge. Later inline/BB SLP emits the hot body as eight e32,m1 loads, seven vector adds and one reduction per outer iteration. Matched Rocket and Saturn s31111 instruction streams are identical (115 instructions after local-label normalization), so this is a codegen null result, not a timing result. The worker-1 source is admitted, but its FireMarshal submodule is uninitialized and has no `br.bb66.img`; no exact image exists there.
- No new FireSim workload task or performance measurement was produced in this checkpoint. s116 and stride-176 retries remain closed. s31111 remains blocked by its separate missing exact base-image/guard gate.

- Canonical branch: `codex/saturn-cost-model-implementation`
- Primary worktree: `/tmp/saturn-canonical` (created from the published
  canonical branch on 2026-12-01; the earlier path named below is not
  registered in this checkout)
- Before this checkpoint HEAD was `065f7de`; it was subsequently committed/pushed as `4cbad0c`. See the active checkpoint above for the latest s2102 and reduction-trace state. Historical worker-1 source-status and worker-2 preflight snapshots below should not be treated as current availability without the designated coordinator's latest postflight.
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
| TSVC direct-strided sensitivity | Exact s2102 FP32 store trace changes scalar at request=1 to `vsse32.v` at request=0 (body cost 9→1, VF8). Both matched roles pass QEMU with nonzero full-matrix oracle (sum=256, FNV `acd96c78c2c8fb25`); source/oracle receipt SHA `908d0803…57d91de`, fixed manifest SHA `495078db…2892225`. A compile-only cross-pattern sweep confirms issue +1 adds one body-cost unit per operation and request +1 adds 8 per operation: the two-op stride-176 loop changes +2/+16, while the contiguous negative control is invariant. Issue-only scalarizes stride176 N=8 only; request+1 rejects vectorization at N=8/32/256; N=64 remains held out. Record `hardware_review/characterization/direct-strided-cost-sensitivity-20261202/result.json` SHA `0787f58e…8f05da`. No executable/correctness or target timing from that sweep. | Preserve this as cost/codegen sensitivity only. The authorized s2102 pilot later timed out before any workload result; do not treat it as a candidate performance comparison or reuse its authorization. |
| CHIA structural proposal | The earlier CHIA issue=1/request=2 proposal was based on the stride-176 target result and predicted a delayed short-trip vectorization boundary. Its repeat had failed vector roles, and the later s2102 attempt timed out before guest workload output; neither provides candidate performance feedback. | Keep issue=1/request=2 as an unvalidated hypothesis only. Do not feed the s2102 timeout as a candidate result. A future proposal should receive the full current model and prototype context and distinguish itself from existing parameters. |
| FP/memory hand-written characterization | Existing direct-assembly measurements are already recorded. Do not repeat equivalent microbenchmarks. Their cycles describe the recorded hot microbenchmarks, not GCC cost units or whole applications. | Reuse measurements to choose targeted compiler-generated cases. |
| Data-movement C kernels | QEMU correctness passed; stock Rocket/Saturn generated code is identical for the current C kernels. They do not exercise register-only slide/gather operations. | Keep as negative-control evidence; use existing assembly results for slide/gather unless a C compiler decision can be shown to differ. |
| TSVC `s31111` reduction control | Scalar, stock, Saturn, bypass and intrinsic-selector passed the exact QEMU oracle (sum bits `0x4205e000`, input FNV `a7e1574711afa3a1`; receipt SHA `66289855…71b51af`). The current diagnostic-source trace [`s31111-current-profile-cost-trace-20261202.json`](hardware_review/characterization/s31111-current-profile-cost-trace-20261202.json) shows the four-iteration `test` reduction loop is unprofitable: VF4 body/prologue/epilogue/scalar costs 3/4/4/2, minimum trip count 6; the VF2 fallback threshold is 8. The reduction record is inside=0, prologue=1, epilogue=2, with no fold-left body charge. Later inlining/BB SLP emits the hot s31111 body with eight e32,m1 loads, seven vector adds, and one reduction per outer iteration. Rocket and Saturn code are identical after local-label normalization (115 instructions); this is not timing evidence. Worker 1's isolated source is admitted, but its FireMarshal submodule is uninitialized and lacks the exact `br.bb66.img`; the s31111 stage remains worker-2-bound, and that build is blocked by the reviewed guard. | Preserve correctness and codegen as a negative model case. Do not implement a loop-reduction charge from the unreachable body record or weaken the image guard. Revisit only with a reachable SLP-cost question or an exact permitted guest-build path. |
| Broader TSVC codegen screen | Existing `s1112` artifacts differ in static function size (stock 202 vs Saturn 176 instructions), but the steady m1 loop is identical and the changed tail is dormant at VLEN256/LEN=32000. `s112` has a live seven-element tail and a cost-estimate difference, but its dominant loop is also identical; no runtime-correctness receipts exist for either case. Direct-strided coefficient changes do not affect these contiguous kernels. | Do not reserve standalone hardware slots. Keep s1112 as a static-count caution and s112 as a future expected-width/tail diagnostic if batched. Detailed screen and limits are in `SATURN_COST_MODEL_PLAN.md`. |
| Arithmetic C kernels | Corrected the division checker/reference mismatch and stale divide claim. All 18 scalar/Rocket/Saturn screen binaries passed QEMU at VLEN256; N=128 remains held out. Rocket/Saturn code is identical for the arithmetic trip-count sweep. | Keep as a null calibration screen; no cycles. |
| Compiler-kernel mixed suite | Corrected C division check passes QEMU. A matched existing GCC emits different reduction loops: Rocket uses scalable runtime AVL; Saturn uses fixed `e64,m1` AVL=2. GCC trace reports the first Saturn two-lane candidate is not profitable (`vector cost 4 / scalar cost 2 >= VF 2`), then emits a fixed-width SLP fallback. Scalar control now disables loop-to-`memcpy` formation. | Use the new seven-trial, 2,048-call target-cycle probe once the minimal generic intake is independently reviewed. |
| NAB/MCF application feedback | MCF audit found the prior unalign-cost perturbation produced an ELF identical to its matched no-op build. Its historical cycle deltas are confounded by compiler epoch and are not evidence of a cost-model win. | Keep those results labeled exploratory/no-op. Resume application evaluation only for a hash-bound candidate with an actual codegen change and valid workload-cycle receipt. |
| NAB x2 admission | Exact x2 ELF and QEMU correctness exist, but official `runcpu`/manager admission is incomplete; concurrent shared SPEC builds and a full licensed-toolchain filesystem were the reported gates. | Recheck shared build/storage state before any official validation. Do not rebuild or substitute the candidate ELF. |
| FireSim | Worker 1 now passes read-only admission through an existing isolated clean source copy at accepted pins (lock SHA `53de3b6e…`; isolated-copy receipt SHA `6cdf95d0…`; fresh idle preflight passed at 11:51 UTC). Its shared checkout remains inadmissible because two of the seven generated generic-C descriptor IDs are outside the fixed allowlist; leave that checkout untouched. Worker 1 is idle with 7.74 GB free and no reservation, but has no stage/image ready. Worker 2 source lock (`platform-lock-worker2-s31111-sample001-v2.json`, SHA `cf02c794…`) passed preflight and remains idle with 46.25 GB free. The single authorized s2102 sample-4 image-build attempt stopped before image creation because FireMarshal requested prohibited `br.a7a9.img` `buildBaseImage` (failure receipt SHA `0f6176bf…`); postflight passed idle/no reservation (SHA `abb3312f…`). No descriptor install, infrasetup, runworkload, or performance result. s31111 remains separately blocked by missing exact `br.bb66.img`; no worker task was dispatched. | Hardware coordinator retains exclusive dispatch authority. Do not change the guard, substitute a base image, or retry s2102/s116. Worker 1 is available for a future admitted generic-C task after a stage/image is prepared; worker 2 remains available only for a separately permitted guest-build path. |
| TSVC-RVV `s116` pilot | Retry-03 sample-3 panicked before workload launch and was stopped. UART archive is at `/home/ubuntu/cs262_compiler/saturn-spec-lane/failed-guest-archives/tsvc-s116-retry-03-sample-3-worker1/`; UART SHA `7cd073ca78a4202ffbb25ee06136408dd70bb0fdf4db6e49d91f6c0c0ce9c3e6`; failure receipt SHA `b6fd043226f2ba107dbe07bf3c2e8a1dbf2670cbc84af14fd646df2453aaa946`. Post-stop remote check found no matching PID and worker idle. A later manager `returncode: 0` completion receipt does not override the archived panic evidence. | Preserve the failed attempt. Do not retry or investigate the RTL failure in this campaign. |
| TSVC-RVV `s2102` | Sample 3 reached the 30-minute bound with the exact driver active. UART shows Linux init and S99run dispatch immediately before its attempt to run `/firemarshal.sh`; the generic runner does not emit a UART startup marker. No per-role output/checksum, result row or target-cycle evidence was recovered, so guest-runner start remains unknown. The exact attempt was stopped and idle postflight passed. Private archive: `/home/ubuntu/cs262_compiler/saturn-spec-lane/failed-guest-archives/tsvc-s2102-cycle-v1-sample-003-worker2-timeout-20261202` (UART SHA-256 `d8f0124e83072d8582b6f476298b5382d5d0a5a09663e9e50fedd0ec40bb6012`; failure receipt SHA-256 `b20bf8f45fa2e51c48e4f06733914251d15683cedf38dfd057eaa03b455347af`). Manager rc=0 is not workload evidence. The existing request=1 parent and request=0 candidate pass the nonzero full-matrix QEMU oracle; request=0 emits `vsse32.v` while request=1 remains scalar. | Previous sample remains a timeout, not a result. One new bounded comparison is authorized by the Dec 2 user direction if the existing exact stage/image and per-role collection path pass fresh gates. Hardware coordinator is checking this now. If the new attempt has the same opaque timeout, stop. |
| TSVC-RVV `s31111` | Separate diagnostic source epoch passes the post-timing reduction oracle for scalar, stock, Saturn, bypass and intrinsic selector under QEMU. No target timing yet; Saturn/intrinsic selector share an ELF. Worker 1 now has a clean admitted generic-C source path, but no worker-1-bound stage/image is ready. The worker-2 stage passes `verify_stage`, but guest image construction is blocked because the pinned FireMarshal recipe requests missing `br.bb66.img`; the exact build action is prohibited by the reviewed guard, and no exact prior artifact exists. No image, installed descriptor, or worker task was created. | Preserve the stage and failure receipt. Do not relax the guard or substitute another base image. Continue local/compiler analysis; resume hardware only if an exact accepted artifact or separately reviewed safe build path becomes available. |
| FireSim admission (read-only check, 2026-12-02) | The 470 untracked paths were 234 existing SPEC descriptor/README pairs plus one retained generic-C descriptor/README pair. Their exact SPEC IDs are pinned in `saturn_spec/spec_workload_allowlist.json` (SHA-256 `f38f73a79ea6ce7027cc4444ede6a9c835f7b7122047598f1e1cbedc53619759`). The source-status check admits only those exact SPEC IDs, the exact retained generic-C ID, explicitly supplied stage IDs, and only JSON descriptor/README files. Formal stage-specific preflight passed with the exact retained and TSVC stage IDs: worker idle, accepted image/driver/SDK/shell, about 12.14 GB free. One guest build passed image verification. The single guarded run then failed before the workload launch marker with a Linux kernel panic; no TSVC output/cycle evidence exists. Watchdog stopped the exact driver and idle postflight passed. | Preserve the failed attempt. Do not repeat the same consumed task; only a fresh, guarded sample after current preflight can retry. Avoid expanded boot debugging. |
| Profiling | Existing profiles still do not establish dynamic hotness for affected NAB regions. | Use separate diagnostic binaries only when a concrete candidate/application question justifies profiling; preserve performance binaries. |
| CHIA feedback | The detailed final `RVVM1SI` N=8 trace resolves the issue-only boundary: vector body cost/threshold is Rocket 10/12, Saturn x1 18/8, issue-only 20/15; scalar iteration cost is 3. Issue-only is scalar at N=8 and vector at N=16. CHIA's issue=1/request=2 remains an unvalidated profile proposal. Its s2102 target sample timed out before guest workload execution and contributes no performance feedback. A workflow audit found numeric feedback can consume completed cycle receipts, but the structural proposer is a one-shot V3-seeded proposal and does not ingest its previous outcome. Independent analysis identified phase/live-lane-aware reduction-plan costing as a separate structural hypothesis from s31111 assembly/GCC records. A critical-cost audit found the reduction-scaling omission applies to V4 only; the later V5 hook excludes reduction statements, and the current memory-profile compiler used for s2102/s31111 has no group-streaming hook. Preserve V5's exclusion if combining models. The reduction hypothesis remains unimplemented, target-untested, and not yet a CHIA-generated proposal. | Preserve the 28-parameter numerical search as a baseline. Do not feed the s2102 timeout as cost/performance evidence. s31111 hardware execution is currently blocked by the missing exact base image and reviewed build guard. Continue local reduction/model work; target follow-up needs a permitted image path and fresh preflight. Select a distinct correctness-ready memory kernel only after that gate changes. Record whether a proposal is manual, CHIA-generated, or jointly revised. |
| TSVC `s114` direct-strided candidate | A separate post-`BENCH_STOP` diagnostic build validates scalar, stock GCC, Saturn request=1 and request=4 against `s114_ref` over all 65,536 `aa` FP32 elements for seed 17; all role/reference FNV-1a hashes match `d749dbf1df3a9309`. Receipt [`s114-qemu-full-array-correctness.json`](hardware_review/tsvc-rvv-pilot/s114-qemu-full-array-correctness.json), SHA-256 `00a76af123ed603d03f8194f53f970c9ca702858caaf451b68e7b80e7f44cce1`. Scalar TSVC aggregate sum is 49316.2109 while vector-enabled roles report 49316.3828; disassembly shows `sum2d` itself changes from scalar to vector reduction while the full `aa` output bits match. Use FNV, not equal aggregate sums, for cross-role correctness. No target timing. | A target comparison is high-information but currently blocked by fresh rootfs construction: s2102's rootfs/overlay cannot be reused and exact `br.bb66.img` is absent; the existing guard has no `buildBaseImage` allow path. Do not alter the guard or substitute another base image. |
| CHIA s114 structural proposal | CHIA proposal-only call `saturn-struct-20261202t104237z-012babdb` consumed the hash-bound s114 compiler/QEMU summary and three prior memory-characterization records. Output SHA-256 `b637eae740fa13c1d6414567335b8b078fa5a11a41fdc9bf00ef053a72433bb2`; schema validation passed. CHIA proposed a fixed vector-route term plus estimated-element request demand for supported direct-strided loads; performance direction was explicitly unknown. Independent review maps these directly to the existing per-vector-body issue record and `cnunits` request records, which replace the scalar-lane surrogate on the guarded native direct-strided path. Relative to its declared V3 parent this would be a structural addition, but the same structure is already in the project prototype. The evidence manifest omitted that prototype, so this is a rediscovery under incomplete context, not a new candidate. “Active elements” means estimated compiler lanes here, not runtime VL or mask population. | Do not implement or count it as a new CHIA optimization. Before the next proposal, provide the active candidate and reusable-parameter records and require CHIA to compare against existing mechanisms. A new proposal must identify a distinct reachable cost consumer or predict a different GCC decision without double-charging existing categories. No target timing exists; the image gate remains blocked. |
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

No subagents are active as of this update. Recent completed work integrated
here includes `/root/tsvc_codegen_scan` (s114 full-array QEMU receipt),
`/root/chia_feedback_next` (proposal-only CHIA call), and
`/root/s114_microarch_review` (independent novelty/code-path review).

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
- Hardware ownership: `/root/nabx2_admission` was the designated FireSim
  coordinator. It stopped s116 through reviewed exact-task cleanup, ran the
  bounded s2102 sample that timed out before recoverable guest workload
  results, and verified idle postflight. The s31111 image build stopped at the
  missing exact `br.bb66.img` guard. No task is currently recorded as active,
  but worker availability was not refreshed in this update; the previous
  pilot authorization is consumed and must not be reused. Any new dispatch
  requires fresh exact preflight and an admissible image path.

When an agent resumes after compaction, it must read this file, check current
`git status`, and report its exact files and hashes before starting any build
or hardware task. Do not let parallel agents share a compiler build directory,
SPEC output root, or FireSim worker.

## Current assignments and immediate pending tasks

- Coordinator (`/root`): compiler/artifact receipt checks, integrate CHIA and
  screening reviews, maintain roadmap/coordination, and publish reviewed
  sanitized milestones.
- Hardware coordinator (`/root/nabx2_admission`, active): owns worker 1 and 2
  state, investigates a clean isolated worker-1 source path, and may run the
  single newly authorized s2102 comparison only after exact artifact,
  collection, and fresh preflight gates pass. No other agent may dispatch.
- Reduction trace reproduction (`/root/reduction_trace_repro`, active):
  read-only compile diagnostic to reproduce the mixed-reduction aggregate
  cost with the exact current profile compiler; no GCC rebuild or hardware.
- CHIA proposal follow-up (`/root/chia_feedback_next`, complete): produced
  schema-valid proposal `saturn-struct-20261202t112516z-29142f8f`
  (SHA-256 `70d4865a…e8a9023`), a conditional reduction-phase hypothesis.
  Its hash-verified independent review is
  `hardware_review/characterization/chia-followup-20261202/independent-review.json`.
  It is novel versus memory costing, but not a measured-feedback
  iteration because the preceding direct-strided proposal was rejected before
  implementation/performance evaluation. Independent reviewer verified its
  cited hashes and flagged that the mixed-reduction xgcc (`1acb8400…ae2b3`)
  differs from the current profile compiler (`db7a73f2…34b9a8`) and that the
  aggregate four-unit cost has not been attributed to a fold-left record.
  Treat its `4→3` perturbation as diagnostic only; hardware direction is
  unknown and lowering the cost has no hardware rationale yet.
- Compiler screen and alternative-model review: completed this update. Existing
  TSVC scans identify no new ready-made hot-loop candidate; s1112/s112 steady
  loops are unchanged. Reduction-plan costing is the strongest distinct local
  structural hypothesis, now proposed by CHIA but not implemented or timed.
- s2102 observability: coordinator confirmed the old image is bound to sample 3
  and emits only a final collection marker. A runner-only change can add
  per-role markers without altering timed ELFs/boundaries. The coordinator is
  checking two focused test edge cases in a fresh private source copy; no
  rootfs build or task dispatch has started. Exact `br-base.img` and accepted
  bootbinary are present; only the existing guarded s2102 path may build the
  new overlay, with base/driver/AGFI unchanged.

No FireSim task is currently active. Keep the former s116/s2102 attempts and
their raw receipts private and separate from any new sample.

1. Keep s116 stopped and closed. Preserve its panic evidence; do not retry or
   investigate its RTL failure in this campaign.
2. Preserve s2102 sample 3 as a timeout with guest-runner outcome unknown; it
   has no correctness/performance rows. The latest user direction authorizes
   one new sample using the same scalar/request0 ELFs and a separately staged
   runner-only progress/output change, but only if the existing guarded s2102
   br-base path supports it without a base-image build or fixed-artifact
   change, and fresh stage/image/preflight checks pass. If it repeats the
   opaque timeout, stop further s2102 attempts.
3. Keep s31111 locally validated but target-blocked. Do not modify
   `guarded-marshal.py`, build or substitute a FireMarshal base image, reuse
   s2102's overlay, or launch a task without a fresh exact platform/image gate.
4. s114's scalar, stock, Saturn request=1 and request=4 local builds all match
   `s114_ref` by the post-BENCH_STOP full-array FNV for seed 17. The built-in
   floating sum differs because `sum2d` uses different scalar/vector reduction
   code. Use `s114-qemu-full-array-correctness.json` as the oracle record.
5. CHIA proposal `saturn-struct-20261202t104237z-012babdb` has been reviewed.
   It rediscovers the project's existing issue/request split; its evidence
   manifest omitted that implementation. Preserve the proposal and critique
   as process evidence, but do not implement it as a duplicate or count it as
   an optimization loop. Include the existing candidate/interface in future
   CHIA context and require a novelty comparison.
6. Target s114 only if a permitted exact rootfs path becomes available; the
   existing generic-C stage needs a new fixed contract and cannot reuse the
   s2102 rootfs. Last recorded state has worker 1 and worker 2 idle, but no
   live preflight was performed for this update; refresh preflight before any
   hardware operation.
7. Continue local compiler analysis and kernel screening while hardware is
   blocked. For any new structural proposal, require a distinct GCC cost
   consumer and an explicit prediction beyond the existing issue/request
   terms. Preserve `s242` and a memory case as held-out; do not treat QEMU
   instruction counts, vectorization counts, or a proposal-only call as
   performance evidence.
8. Commit/push reviewed code and sanitized findings. Keep licensed source,
   private binary/raw assembly, raw manager logs and credentials outside Git.

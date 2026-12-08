# Execution checkpoint: first four-role comprehensive V2 target batch (2026-12-08)

### Balanced independent-boot repeat (sample001, 2026-12-08)

- Repeated the fixed four-role mixed batch on worker1 with the contract's
  reversed role order. The exact stock, numerical-only-28, V2-primary, and
  comprehensive-V2 ELFs were reused; no compiler rebuild occurred. The guest
  ran all six kernels, returned status 0 for every role, produced matching
  full-array output hash `0000000008112b61`, passed each role's 1x/2x/4x
  counter gate, and shut down cleanly. The strict adapter validator returned
  `correct-clean-shutdown`.
- This does **not** establish a meaningful suite performance gain. Normalized
  instruction hashes show only portable TSVC s112 differs between stock and
  the three model roles; the latter are identical to one another. Across the
  two order-balanced boots, the pooled raw s112 medians are 3,975,679 cycles
  (stock), 3,973,188 (numerical-only), 3,973,811 (V2 primary), and 3,976,065
  (comprehensive V2). Thus numerical-only is about 0.063% lower than stock,
  while comprehensive V2 is about 0.010% higher. The ranges overlap, and the
  comprehensive role has a retained high sample001 trial. Treat this as
  neutral/exploratory evidence, not a positive claim. Five unchanged kernels
  remain negative controls; no geometric mean is reported.
- Exact two-boot per-kernel raw samples, medians/ranges, counter gates, image
  and ELF identities, and measurement limitations are in
  [`comprehensive-structural-v2-threeway-target-two-boot-20261208.json`](hardware_review/characterization/comprehensive-structural-v2-threeway-target-two-boot-20261208.json),
  SHA-256 `bd237c62f343747fb436a06ee604ccfd49abaa30cf4bb5cc4f8a08121c2b0cc3`.
  The private sample001 manager archive, including the exact rootfs, guest
  results, UART, plan, and receipts, is
  `/scratch/trazzaque/Corey/comprehensive-v2-threeway-target-sample001-20261208/manager-evidence-private.tar.gz`,
  SHA-256 `1eabe3242bdfc266c219e7f626bfa205cd7804217b4d463143db38bd08c6d711`;
  archive integrity was checked. Worker1 postflight is idle with 11.25 GB free;
  worker2 is idle with only 4.02 GB free and was not dispatched.
- The first FireMarshal install stopped before mutation because the existing
  RISC-V toolchain bin directory was absent from `PATH`. Exposing that already
  installed toolchain fixed the precondition; no toolchain installation or
  rebuild occurred. Installation added only this sample's exact descriptor
  and README in worker1's pinned FireSim tree. The guarded image graph had one
  workload `makeImage` target, no task dependencies, and the accepted base
  rootfs as input only. Accepted rootfs and bootbinary hashes matched before
  and after construction.
- Next: include this repeat as neutral whole-model feedback in CHIA's next
  evidence snapshot. Prioritize the distinct, codegen-changing load-only and
  strided-store profiles from the round21 interaction screen; do not rerun
  these four roles again unless a later independent measurement question
  requires it. Keep worker2 idle until its storage margin is restored.

### Fresh admission follow-up (2026-12-08)

- A fresh read-only preflight found both source roots at their accepted commits
  and the worker2 platform idle, but worker1's pinned FireSim source-status
  check rejected one exact untracked generic descriptor. Bounded receipt lookup
  matched it to the already completed four-role V2 sample000 documented below;
  it is not a new active task. The three SPEC descriptors are covered by the
  exact generated application-stage allowlist. Added only
  `saturn-generic-c-ff3dd26be9ad8fff6844b64a` as retention-only source status,
  with a test rejecting adjacent IDs and any extra files. This permits future
  read-only preflight; it does not permit reusing the consumed stage.
- Fresh worker2 preflight passed idle with 4,020,097,024 bytes free. Worker1
  preflight stopped locally at the exact descriptor mismatch before its remote
  idle/capacity probe. No image, task, worker, or accepted platform artifact
  changed. A new worker1 preflight against the reviewed exact-ID change remains
  required. Do not use worker2 for a broad staging transfer at its current
  free-space level.

## CHIA whole-model feedback follow-up (2026-12-08)

- Replayed CHIA against the exact comprehensive V2 model/context snapshot, using
  its model-bound research registry v45 plus a hash-bound five-artifact evidence
  manifest containing the current four-role target batch, the two-boot N12
  result, and the contiguous-store proposal/review. The request completed with a
  schema-valid structural proposal, evidence-index validation, V2 context/hash
  binding, and duplicate classification against the pinned registry. Proposal
  ID is `saturn-proposal-20261208t052950z-0a553230` (SHA-256
  `9132a9b6815d88c9311f33291500a7d6a08a903b1fa67b3e70c004ed13463bfa`).
- CHIA returned a contiguous-store full-beat formulation. Review against the
  existing round17 proposal shows it restates the same formula, scope, and
  controls; it adds no new source patch or testable decision. The current latest
  registry v46 already records that mechanism under a different key, but the
  immutable V2 snapshot is pinned to v45. Treat this as a redundant proposal,
  not a new optimization iteration or a reason to repeat hardware. Preserve the
  proposal and review as a registry/duplicate-detection finding. A future model
  snapshot should bind the latest registry before another CHIA round.
- The four-role hardware batch remains the useful new feedback: five of six
  timed code bodies were byte-identical across stock, numerical-only, V2 primary
  and comprehensive V2; only s112 differed versus stock. Keep all cycles
  exploratory and do not report an aggregate speedup. The N12 DIV/REM result is
  a separate targeted two-boot result (4.57087x GM over stock on that case), not
  evidence of suite-wide generalization.
- Poster progress table (raw-cycle median; ratios are stock / candidate and are
  **exploratory one-boot ratios**, not attributable gains when normalized code
  is identical):

  | Workload | Stock | Numerical 28 | Comprehensive V2 | Stock / numerical | Stock / V2 | Code/correctness |
  |---|---:|---:|---:|---:|---:|---|
  | FP32 DIV N257 | 236,994 | 236,994 | 236,981 | 1.0000x | 1.0001x | Same timed body; pass |
  | Contiguous add/store N32 | 1,628 | 1,637 | 1,580 | 0.9945x | 1.0304x | Same timed body; pass |
  | Direct-strided store, stride 176, N24 | 5,168 | 5,131 | 5,043 | 1.0072x | 1.0248x | Same timed body; pass |
  | Indexed gather/add N64 | 20,249 | 20,189 | 20,194 | 1.0030x | 1.0027x | Same timed body; pass; one retained outlier |
  | FP reduction N64 | 2,872 | 2,841 | 2,902 | 1.0109x | 0.9897x | Same timed body; pass |
  | Portable TSVC s112 | 3,994,161 | 3,973,048 | 3,973,144 | 1.0053x | 1.0053x | Only stock-vs-model code change; pass; one boot |

  All six kernels passed full-array oracles and each role passed the target
  1x/2x/4x counter gate. The three model profiles produced identical timed
  instructions. These medians must not be aggregated into a performance claim:
  five rows are code-identical and s112 has only one independent boot. N12 is
  reported separately: Integrated V2 / stock geometric mean 4.57087x across 16
  DIV/REM mode/kernel groups in two same-worker boots with reversed role order;
  numerical-only / stock is 1.000001x. These remain exploratory because target
  `rdcycle` completion semantics are not certified.
- Next: mark the CHIA repeat explicitly, update the current model/evidence
  snapshot linkage to the latest registry in a new immutable context version,
  and select the next fixed-suite kernels by changed instruction streams. Seek a
  reversed-order repeat only for workloads where stock/numerical/integrated
  roles actually differ; do not rerun the identical six-body set for nominal
  coverage. Worker1/2 last passed idle postflight; refresh admission before any
  new hardware operation.
- Preserved the generated proposal at
  [`chia-comprehensive-v2-round18-whole-model-feedback-proposal-20261208.json`](hardware_review/characterization/chia-comprehensive-v2-round18-whole-model-feedback-proposal-20261208.json)
  and the explicit redundancy review at
  [`chia-comprehensive-v2-round18-proposal-review-20261208.json`](hardware_review/characterization/chia-comprehensive-v2-round18-proposal-review-20261208.json).
  The immutable supplemental manifest is
  [`comprehensive-v2-feedback-round17-evidence-manifest-20261208.json`](hardware_review/characterization/comprehensive-v2-feedback-round17-evidence-manifest-20261208.json),
  SHA-256 `065b853579609c264b13c78ed736900c5166365bd7184d84e44a3afba309f65c`.
  The latest append-only registry is v47, SHA-256
  `a8f1d46e88db7ef4f3223034f1e4d7697ec593dfe0881ee2c8512b1652ba299d`; it
  records this repeat as rejected/no implementation. The V2 proposer currently
  insists on its pinned v45 registry, which is historically correct but stale
  for novelty checking. Fix append-only registry advancement in a future model
  context rather than rewriting the V2 binding.

- The fixed `comprehensive-structural-v2-threeway-cycle-v1` bundle completed one
  Worker 1 FireSim boot. Stock, numerical-only-28, V2 primary, and comprehensive
  structural V2 all passed the target full-array oracle, each emitted 30 timing
  rows over six kernels, each passed its 1x/2x/4x counter gate, and the guest
  powered down cleanly. The exact run was `sample=0`, workload descriptor
  `saturn-generic-c-ff3dd26be9ad8fff6844b64a`, image
  `ff3dd26be9ad8fff6844b64a6d443acfbcdb77e1d29ebe6f0ae3a8ccd72de8d7`.
- ELF identities are bound in the report. Normalized kernel instruction hashes
  show the only stock-vs-model change in this batch is `kernel_tsvc_s112`;
  comprehensive V2 and V2 primary are identical across all six timed bodies.
  Five of six kernels are therefore negative controls for model attribution.
  The s112 median raw cycles were 3,994,161 for stock and 3,973,144 for the
  comprehensive model (about 0.53% lower in this one boot). This is exploratory
  only; target `rdcycle` completion semantics remain uncertified. Do not report
  the six-kernel aggregate as a model speedup because it mixes five unchanged
  code paths and a one-boot sample. The V2 primary comparison is a no-incremental
  codegen control for this workload.
- Per-role timing/scaling/correctness and all raw rows are in
  [`comprehensive-structural-v2-threeway-target-sample000-20261208.json`](hardware_review/characterization/comprehensive-structural-v2-threeway-target-sample000-20261208.json),
  SHA-256 `ae55dd6caa674a2e105fcf6cdbf22e61ef6404f5b9b7877a69eceb86d2bec902`.
  The verified private manager archive is under
  `/scratch/trazzaque/Corey/comprehensive-v2-threeway-target-sample000-20261208/`
  with SHA-256 `30c5a5d15a39774d1dff3e3050320b92d0f7dbd0390ba2200bc97bc282673caa`;
  UART SHA-256 is `a3e693d6a94ce2d01863cf085e34e8f37c771ad6178a8b422e13157512407e0c`.
- Fresh read-only postflight passed Worker 1 idle (15.63 GB free) and Worker 2
  idle (4.00 GB free). Worker 2 was not dispatched because the expected
  infrasetup copy would leave too little storage headroom. No other task is
  active. Next: retain this as one correctness-checked exploratory sample,
  reconcile stock/numerical/integrated changed-code cases into the fixed suite,
  and obtain a reversed-order independent boot on a worker with safe capacity
  before treating any cycle contrast as evidence of an improvement.

# Execution checkpoint: complete two-boot N12 stock/numerical/integrated comparison (2026-12-08)

- Completed sample002 on worker1 as a separate FireSim boot with the fixed three-role bundle and reversed outer role order (numerical-only 28 → Integrated V2 → stock). The exact stock/numerical/integrated ELF hashes matched sample001. All roles produced 80 rows, passed their per-role counter-scale checks and full-array post-oracles, and shut down cleanly. Fresh idle postflight passed (worker1 free 17.8 GB); worker2 was not used.
- The manager evidence archive was copied to scratch, tar integrity checked, and SHA-256 verified: `/scratch/trazzaque/Corey/n12-poster-reversed-sample002-20261208/sample002-manager-evidence.tar.gz`, `0e6167a2914a7d8865a6267e0b945c2548dcc913d07b2050e1afc31af8de7036` (15,898,456 bytes). The archived `poster-summary-sample002.json` SHA is `25812bf32254b75e68292e5a75ce8b6b05c68443cf03020bd760d10c700be321`; validation SHA is `5aa8639b9e60a4e676f396793e45f7d995e87c4d3c03fd051ae7f380176a6440`.
- Across 16 mode/kernel groups, taking the geometric mean of each group’s two independent-boot speedup ratios, Integrated V2/stock is 4.57087× (all 16 improved; range 1.86283×–9.79574×). Numerical-only/stock is 1.000001× GM and all groups are within 0.1% of unchanged. Both runs show the same compiler distinction: Integrated V2 scalarizes N12 DIV/REM; stock and numerical-only retain vector DIV/REM. Roles were ordered differently between boots.
- This is repeatability for one targeted DIV/REM family on one worker, not a mixed-suite result, cross-worker replication, nor certified performance claim: target `rdcycle` completion semantics remain unresolved. Raw cycles are primary; control-subtracted values remain diagnostic. The combined sanitized report is [`integer-divrem-n12-poster-threeway-two-boot-20261208.json`](hardware_review/characterization/integer-divrem-n12-poster-threeway-two-boot-20261208.json), SHA-256 `94368c136fe975fbcf98d7f9f01a0d18e9dc779ba71b13f909904df70a3ab3d9`.
- Next: freeze this N12 record as a completed targeted comparison. Use existing mixed-target evidence to define the fixed broader evaluation suite; prioritize changed-code, correctness-passing stock/numerical/integrated roles and do not rerun identical V2-primary roles. Use the all-implemented-mechanisms profile as an experimental integrated candidate only after profile and compiler identity validation; incorporate existing regressions (contiguous store service=4 and FP DIV element=8) as constraints, not promotions. Keep target measurement caveats visible.

# Execution checkpoint: comprehensive integrated V2 profile locally validated (2026-12-08)

- Added one frozen experimental whole-model profile with 36 independently configurable GCC cost controls: integer DIV/REM, ALU/multiply groups, operation-class FP costs, VLEN/DLEN execution groups, separate contiguous load/store full-beat service, direct-strided entry/issue and separate nonzero load/store requests, indexed setup, and segmented-load residual. It keeps the evidence-backed strided entry=8 hypothesis and DIV/REM element=4, but does not generalize store-request=0. Loop-control controls remain independently available but are zero here because the scalar-IV/balanced candidates regressed N23/N24. Unvalidated FP/ALU/service values are explicitly abstract GCC costs and experimental, not cycle conversions.
- Profile SHA-256 is `c62f0f497b0fbfe2ca21001928af9527daeb0f7f21763e7655275b5d6a5d6150`. Isolated compiler xgcc/cc1 hashes are `b5a44a6b3867c17e7b431dfa5456302e09cd5eb01baab4355854112d820d4022` / `3e058da2e2c7b2dd48220212e7364424cdfbe260342e56e4d8f6fee417c99929`. The mixed C batch compiled; a corrected instruction-stream comparison finds no kernel-body differences between V2 primary and comprehensive V2 across the six kernels. Stock differs only in portable s112; the historical numerical-only compiler matches the integrated code on these six kernel bodies. Full-beat service changes a contiguous-store cost record in the untimed `tsvc_s112_reset` initializer (1→5), not the measured stride-176 store; that kernel has distinct strided entry/issue/request records. All roles pass the QEMU full-array oracle; every QEMU counter-scale gate fails and suppresses timing. This is a negative compiler-decision result plus correctness evidence, not a performance conclusion.
- Tests: comprehensive-profile tests 18/18, generic-C lane tests 126/126, fixed four-role manifest and exact bundle validation passed, and `git diff --check` passed. Local validation record: [`comprehensive-structural-v2-local-validation-20261208.json`](hardware_review/characterization/comprehensive-structural-v2-local-validation-20261208.json), SHA-256 `15c5ee5911ebd0d03ef229e418673f9628f390fcbb40c31572c801d6463f3383`.
- Admission: Worker1 read-only preflight passed in the previous fresh receipt; refresh before dispatch. Worker2's prior preflight found one unrecognized retained descriptor, now identified as N12 sample002 that stopped before any workload due to low free space (no result/runworkload). A narrowly exact source-status retention ID and test are added; this is audit-only, not permission to reuse the consumed stage. Fresh preflight after publishing this fix is still required. No new image or target task has been created for this comprehensive profile.
- Next: push the fixed four-role comparison contract and source-retention admission change; then obtain fresh manager/worker preflight and evaluate the exact bundle on worker1 if stage/image guards and capacity pass. The bundle includes stock, numerical-only, V2 primary (secondary), and comprehensive V2 roles; duplicate kernel instruction streams are explicitly reported, and stock-vs-integrated differences are limited to s112 in this batch. Do not dispatch worker2 unless its constrained storage can safely support the stage. Keep the completed N12 comparison as targeted evidence, not broad suite coverage.

# Execution checkpoint: dual-worker V2 feedback and contiguous-service candidate (2026-12-07 23:30 UTC)

- The fixed `comprehensive-v2-mixed-cycle-v1` batch completed on both workers.
  Each worker ran seven roles (stock GCC, Saturn-parent and Integrated-V1
  settings replayed on the V2 compiler, V2 primary, all-mechanisms diagnostic,
  store-extra-beat=4, and FP-DIV-element=8) over six kernels: FP32 DIV N257,
  contiguous add/store N32, direct-strided store stride 176 N24, indexed gather
  N64, reduction N64, and portable TSVC s112. Both batches passed full-array
  correctness, target counter scaling gates, and clean shutdown. Role order was
  reversed between samples. Worker1/worker2 postflight confirms idle; receipts
  are `2e67c19c…9065a8f9` and `700d66e4…94608d3` respectively.
- Both workers used the accepted AGFI `agfi-012e92467d7d2149a`, VLEN=256,
  DLEN=128 and accepted bootbinary SHA-256
  `dbdf30cae7e8c88d3242c24a97591582686a0dbcc985b8b9cf34a72739673eb8`.
  Worker1 had about 24.8 GiB free after the run; worker2 had about 3.75 GiB.
  Keep worker2 image capacity constrained and serialize large copies. Private
  stage/result archives and hashes are recorded in the experiment receipts;
  raw UART and manager logs remain outside Git.
- The selected V2 primary's normalized instruction streams match external stock
  GCC in all six tested function bodies. The previous full portable-TSVC screen
  also found V2 primary and Saturn parent identical across 158 functions.
  Consequently this batch is not evidence of an incremental V2 gain over stock.
  The small observed cycle ratios are exploratory only: target `rdcycle`
  completion semantics remain uncertified, there are two samples, and s112 has
  one timing repetition. Keep all rows in
  `hardware_review/characterization/comprehensive-v2-mixed-target-results-20261207.json`;
  the compact CHIA evidence points at its raw-row summaries.
- Two distinct ablations regressed reproducibly on both workers: store
  extra-beat=4 changed N32 to e32,mf2 and roughly doubled vector instruction
  counts, with about 2.08–2.09x more target cycles than stock; FP-DIV element=8
  scalarized N257 and was about 1.27x slower. Do not promote either setting.
  The other tested mechanisms are near-neutral controls in this batch.
- CHIA round17 consumed the target outcomes and proposed a structural
  refinement (proposal SHA-256
  `5fac92d03b5485f711017b204cade4877c0c4359f0f4e692273ac068c974de7b`): keep
  GCC's per-vector-operation memory record as issue cost and add a separate
  per-physical-beat service term for all beats, including the first. Source
  review confirmed `riscv_builtin_vectorization_cost` returns aligned
  `vector_store` cost 1 per vector operation, then the Saturn cost hook adjusts
  it. The experimental term is restricted to ordinary contiguous accesses and
  is mutually exclusive with legacy extra-beat accounting. Coefficient 4 is a
  diagnostic GCC cost, not a measured cycle conversion.
- Added the candidate patch, two zero-default profile controls, a store-service
  diagnostic profile, independent profile validation, tests, and CHIA review.
  Source patch SHA-256 is `0fa9947cf23911e07a265066615c83f20627538997b925024552531ebecb4b92`.
  No compiler build or hardware run has yet used this patch. The initial CHIA
  output failed structured schema validation and was discarded as a proposal;
  one schema-repair request then produced the bound, registry-validated
  proposal above. Do not count the rejected draft as a CHIA round.
- Local V2 profile tests pass 15/15 and the model/source-manifest validator
  passes. Agent spawning was attempted once and failed because the Codex thread
  store could not read an old session file's metadata; continue directly and
  do not repeatedly retry that broken invocation.
- Next: build the patch in an isolated GCC source/build copy, verify zero-cost
  codegen equivalence, inspect N32 cost traces/width decisions and load/irregular
  negative controls, then run correctness and the fixed mixed suite. Only after
  those gates pass should a new worker preflight be taken. In parallel, screen
  for a V2-primary codegen-sensitive TSVC kernel; avoid spending another target
  batch on byte-identical roles. Return both the positive and negative outcomes
  to CHIA before asking it for another whole-model proposal.

# Execution checkpoint: fixed mixed V2 batch locally validated (2026-12-07 19:15 UTC)

- Added a fixed generic-C lane workload `comprehensive-v2-mixed-cycle-v1` with
  seven roles: external stock GCC, Saturn-parent profile replay on the V2
  compiler, Integrated-V1 settings replay on the V2 compiler, V2 primary,
  all-implemented diagnostic, contiguous-store extra-beat=4, and FP-divide
  element=8. Parent/V1 are profile replays, not historical compiler binaries;
  the historical 28-parameter compiler is not in this batch yet. Each variant
  contains five targeted ordinary-C kernels plus original portable TSVC s112.
- The s112 extraction preserves the original LEN=32000 initialization,
  descending `a[i+1]=a[i]+b[i]` traversal, 30 passes, and no-op dummy call.
  The runtime selector, unrelated TSVC functions, and explicit RVV references
  are absent. The modified standalone-harness scope and original archive
  license are included. All variants run an independent full-array pre/post
  oracle; a per-executable target counter gate suppresses rows when scaling
  fails. Cycle semantics remain uncertified and the protocol labels all rows
  exploratory.
- All seven QEMU runs passed the full-array checks. Their counter gates failed
  (QEMU cycles are not timing evidence), and the parser retained correctness
  while rejecting all QEMU timing rows. The exact private bundle is
  `/scratch/trazzaque/Corey/comprehensive-v2-mixed-bundle-r1-20261207/`;
  manifest SHA-256 `7dd2786e5b873db037cb2e92a250130896529ad49e2e8e8a1cdfb522f82d4cef`.
  Build transcripts, vectorizer dumps and role ELFs are under
  `/scratch/trazzaque/Corey/comprehensive-v2-mixed-build-r5-20261207/`.
- External stock GCC SHA-256 is
  `e46d71073c10417353a0718bff6bfadb818757b887da2622d353926a26700b0c`; V2
  xgcc/cc1 are `c2dbafb98defa206b34a1d6dff9745f4f230bb47e8acdb338e716dd83dc3caa4` /
  `db59dbb6b8d984e0c6d23db43fc99a0468ddb9e7ea1cbd4a0f34566a2c09e0b6`.
  The primary profile's machine-instruction text matches stock in all six
  tested kernel bodies. Diagnostic/store4/FPdiv8 ablations produce distinct
  code in relevant bodies, but they are not the primary integrated model.
  Therefore this fixed batch can test ablations and unchanged controls; it
  cannot establish a V2-over-stock improvement. Broaden compiler screening
  before using target time to rank the primary model.
- The fixed parser validates the complete correctness markers, exact counter
  scale inputs/checksums, raw/adjusted arithmetic, all 30 rows when the gate
  passes, and zero rows on a gate failure. Sample 1 reverses the seven-role
  order from sample 0. The workload is restricted to the reviewed leaf-only
  image overlay path. The generic-C lane suite passes 125/125 tests; bundle
  intake accepts the exact seven ELFs and the current checked-in source/profile
  hashes. No worker stage, image operation, reservation, or task was started.
- Prior dual-worker receipts from commit `a1599630b` are stale. Refresh formal
  read-only preflight after this checkpoint. Worker2 previously had only
  5.78 GiB free, so require an image-specific capacity check and serialize any
  large rootfs transfer. If fresh admission and capacity pass, use worker1 in
  sample 0 order and worker2 in sample 1 order; preserve per-role counter-gate
  failures and boot failures, and do not call QEMU timing valid.
- Next: (1) rerun generic lane tests and static manifest/bundle checks from the
  committed source; (2) refresh both preflights; (3) stage one bounded batch
  only if image capacity/action graph and worker checks pass; (4) in parallel,
  find a V2-primary compiler/codegen-sensitive TSVC kernel and bind the exact
  28-parameter executable if recoverable, since this batch's primary code is
  unchanged from stock; (5) feed any valid hardware rows and all negative
  outcomes into the next whole-model CHIA snapshot.

# Execution checkpoint: V2 experiment readiness and dual-worker admission (2026-12-07 18:45 UTC)

- Canonical branch `codex/saturn-cost-model-implementation` was clean at
  `e9ca916f2`; the comprehensive V2 compiler/profile work and CHIA round14
  review remain preserved. A narrowly scoped source-status fix was needed
  because worker2's pinned FireSim tree retained the consumed descriptor for
  the completed Integrated V1 N12 comparison. Its exact identity is
  `saturn-generic-c-4abc1958135733625a8da552`; the matching target record
  documents correctness, passing per-role counter gates, and 80 timing rows
  per role. Commit `a1599630b` adds only this descriptor/README to source-status
  retention and its focused test. It does not authorize stage reuse.
- Focused generic-C lane tests passed 122/122 before that commit. Both workers
  then passed fresh read-only formal preflight from a hash-verified temporary
  verifier package matching commit `a1599630b`; no image, task, reservation, or
  worker filesystem state was changed. Receipt hashes:
  worker1 `89ea4a80656bca9c542e310154d6ed51a3b993c28082346813d54982f7eac20f`,
  worker2 `70ee2f355db031587334df258123f65c812a008838786e11c9ae202cc35b5c52`.
  Full read-only receipts are privately preserved at
  `/scratch/trazzaque/Corey/worker-preflight-a1599630b-20261207/`. Each expires
  300 seconds after its check and must be refreshed immediately before any
  later task. Both worker IDs, accepted AGFI/driver and pinned sources matched.
  Worker1 had 28.84 GB free; worker2 had 5.78 GiB free, so require a strict
  image-specific capacity check and do not start an overlapping large sync.
- The failed first worker2 preflight identified only the above completed N12
  descriptor as unretained; the current exact-ID fix resolved it. No general
  allowlist or pin was weakened. The temporary manager verifier package is
  `/tmp/saturn-hw-preflight-a1599630b-20261207` and is not a canonical source
  checkout.
- Hardware evaluation is now the leading activity, but no new V2 target pair
  is staged yet. Existing FP-DIV parent and `fp_div_element=8` ELFs only have
  QEMU correctness evidence and lack the final timed harness; the contiguous
  store-extra-beat=4 evidence is compiler-local/QEMU, and V2 full-TSVC screens
  have not been target-correctness checked. Do not dispatch these as if ready.
  Next prepare one fixed, multi-kernel ordinary-C contract comparing external
  stock, V2 primary, diagnostic profile, and distinct store/FP ablations; bind
  all ELF/source hashes, add a per-kernel scale/completion gate and QEMU
  full-array oracle, then stage only after image-size and fresh per-worker
  preflight gates. Reuse the existing generic-C adapter and batch roles in one
  workload image where feasible. Keep the current two workers exclusive and
  avoid duplicate N12 runs.
- V2 remains experimental/unpromoted: 34 configurable controls; Integrated V1
  and Saturn parent remain frozen. CHIA round14 repeated the FP-DIV measurement
  request but made no coefficient choice; do not spend another proposal round
  on the same request until target feedback exists. The s114/s122 and kernel
  panic/TraceRV investigations remain parallel and are not prerequisites.
- A request to spawn a local audit agent failed because the Codex thread store
  could not read an old session file whose first record lacks session metadata.
  No new agent was created; continue directly rather than retrying the same
  broken spawn path.

# Execution checkpoint: comprehensive V2 build and segmented-load consumer screen (2026-12-07 17:36 UTC)

- The modular comprehensive V2 compiler has now rebuilt successfully with 34 explicit profile controls. GCC `xgcc` SHA-256 is `6a9c9a3ca93130979f1260f05a57a3eb91dcfc43fc9e4b10f1dbe955277731c7`; clean `cc1` SHA-256 is `497b9fd853eb681a3e6ac6ed0cf8332ce2fe6094a212e3b8ad611c146ec6def7`. Scratch source identity and changed-file hashes are in `candidates/saturn-comprehensive-v2/source-manifest.json`.
- Added a source-grounded NF2 segmented residual-service prototype. The first ordinary-C AoS probe emits `vlseg2e32.v`, but GCC's profitability trace charges two input field loads as separate `VMAT_CONTIGUOUS` records (`group_size=0`). The gated `VMAT_LOAD_STORE_LANES` load adjustment is not reached. Coefficient sweep 0/1/2/64 leaves normalized vectorizer cost trace, assembly, and ELF identical; the identical ELF passed full-array QEMU correctness. This is a cost-consumer reachability blocker, not evidence that segment-input traffic is free or that the RTL hypothesis is wrong. See registry v40, inventory v20, and the exact local screen JSON.
- A temporary diagnostic build also showed the only `VMAT_LOAD_STORE_LANES` group event in this probe is a separate `vector_store`; its grouped load path is not the one emitting the target `vlseg`. The temporary `SEGDBG` source edits were removed and the compiler was rebuilt cleanly. The debug-only logs and source backup remain in private scratch and are not part of the deliverable compiler.
- QEMU runs passed for coefficient 0 and 64 with `rv64,v=true,vlen=256,elen=64,zvbb=true`. No target timing, worker preflight, image build, or dispatch occurred. Do not promote the segmented term; connect pre-lowering group metadata to the actual load cost records and reconcile base-load/beat accounting before retesting.
- V2, registry/inventory lineage, and the new negative reachability record remain uncommitted in the working tree. V1 remains frozen. Next: rerun model/profile/proposer/generic-lane tests, validate manifests/snapshots, preserve a coherent checkpoint, then resume broader whole-model local screening and obtain fresh hardware admission separately.

# Execution checkpoint: comprehensive V2 feedback and matched TSVC screen (2026-12-07 16:43 UTC)

- Resume from canonical branch tip `687e42c5c` plus the current uncommitted
  V2 integration work. Integrated CHIA V1 is unchanged and frozen. The
  comprehensive V2 compiler remains experimental and unpromoted; its selected
  profile has explicit per-mechanism controls, while the separate
  `all-implemented-mechanisms-diagnostic` profile activates all currently
  implemented formulas for interaction and ablation tests.
- Completed CHIA round8 using the existing
  `/scratch/trazzaque/Corey/chia-proposer-runtime-20261203` Python environment
  and restored Codex login. The default system Python lacks `ray`; the existing
  venv is the working runtime. Round8 proposal
  `saturn-proposal-20261207t163946z-401ea532` is registry-validated: measure
  the already existing store-only extra-beat=4 candidate before any further
  numeric change. It claims no performance direction. Proposal SHA
  `c8b18660fd05360f4f6d2a03d7f29b187f4eb6b77dc02f7a62b3117f3706f773`.
- Round7 CHIA local feedback is retained in
  `chia-comprehensive-v2-round7-contiguous-store-proposal-20261207.json` and
  its hash-bound local outcome. On a matched complete-V2 portable TSVC
  compiler screen, only `contiguous_store_extra_beat` changed (0→4): normalized
  instruction streams differ in 13/158 functions; only 4 change opcode
  sequences; `s2102` is unchanged. Thus raw text-hash estimates that suggested
  dozens of differences were label noise. The full-TU screen has no QEMU or
  target execution; do not infer hotness or speedup. The independent probe
  factorial passed 16/16 QEMU full-array checks. Raw compiler artifacts remain
  private at `/scratch/trazzaque/Corey/v2-store-only-tsvc-screen-20261207/`.
- Added exact store-only profile
  `candidates/saturn-comprehensive-v2/profiles/contiguous-store-extra-beat-4.json`.
  Registry v37 and inventory v17 include the round7/round8 proposal chain and
  screen, without rewriting previous snapshots. The current immutable model
  context is `saturn-comprehensive-v2-context-round8-feedback-20261207.json`;
  its source and supplemental evidence bindings validate.
- Validation: comprehensive V2 profile tests 12/12; proposer tests 44/44;
  current V2 model/registry/inventory binding passes; hash-bound context checks
  pass; `git diff --check` passes. The reused GCC 15.1 `xgcc`/`cc1` hashes are
  `5b798cbf…dc09` / `75fe00df…e631`; this checkpoint did not rebuild GCC.
- Worker admission was **not refreshed this turn** and no task/image was
  dispatched. The latest preflight in the older checkpoint is expired. Before
  any target measurement, run the existing reviewed read-only preflight and
  verify both workers and disk space. The proposed store-only target pair is
  not yet staged as a batch.
- Next: (1) finish source, documentation, and hash-binding checks, then commit
  and push this coherent local checkpoint; (2) prepare a batch that distinguishes
  stock, V2 baseline, and store-only V2 only for non-aliased compiler outputs,
  with full-array oracles; (3) get fresh worker admission before staging; (4)
  continue V2 coverage for operation-class FP and physical-width cost records,
  while retaining unsupported segmented/reduction/spill/overlap components as
  explicit parent behavior; (5) return target results and invalid/failed runs
  to CHIA before choosing another coefficient.

# Resumption checkpoint: integrated-model evaluation and admission status (2026-12-06)

## Latest update: fresh admission recovered (2026-12-07 08:04 UTC)

- The accepted bootbinary is available again without rebuilding or replacing
  platform artifacts. A retained worker1 workload image contained the exact
  accepted `br-base-bin` digest (`dbdf30ca…9673eb8`, 20,962,080 bytes). It was
  read under the worker runtime lock into a new temporary manager path and
  verified. Existing manager paths and worker files were not overwritten.
- Fresh temporary platform-lock copies changed only
  `artifacts.base_bootbinary.path` to that exact-hash copy. The accepted digest,
  rootfs, AGFI, driver and all other platform fields remained fixed.
- Strict read-only preflight passed for both workers at 08:03 UTC: expected
  instance IDs, accepted AGFI/shell, driver digest, SDK revision, pinned source
  revisions/status, and idle check all passed. Worker1 had 28.85 GB free;
  worker2 had 8.40 GB free. Worker2's free-space gate must be checked against
  the exact next image before any setup. No image stage or task was started.
- The source-status gate found one unretained worker1 descriptor,
  `saturn-generic-c-d974489a0185ba24de0be1a6`, matching the recorded worker1
  DIV/REM N64 round35 pre-workload panic. Commit `4516f8bfb` adds only this exact
  consumed descriptor/README to source-status retention and tests that its
  adjacent ID remains rejected. It does not permit stage reuse or retry.
- Sanitized platform/receipt hashes and the exact gate outcome are recorded in
  [`fresh worker preflight`](hardware_review/characterization/worker-integrated-v1-readonly-preflight-20261207.json).
  The manager-side exact-hash artifact copy is temporary; the identical base
  bootbinary remains present in retained worker image files. No private raw
  guest artifacts were added to Git.
- Integrated CHIA V1 is still experimental and has no target performance
  result. The existing seven-ELF TSVC batch is scalar/stock/Saturn-parent, not
  a complete stock-versus-Integrated-V1 suite. The next hardware stage must use
  a distinct, correctness-ready stock-versus-integrated comparison with exact
  compiler provenance; retain the parent and per-mechanism ablations for
  attribution. Do not count admission or CHIA round6 as performance work.

## Current live checkpoint

- The final campaign question is a fixed mixed-suite comparison of Rocket-tuned
  stock GCC against one integrated, frozen Saturn CHIA configuration. The
  original Saturn parent and numerical-only-28 profile remain separate controls.
  Integrated CHIA V1 (`entry=8`, integer DIV/REM element cost `4`) is reproducible
  and modular, but remains experimental; no integrated target speedup is
  established. Its two coefficients are the only supported overrides. Do not
  enable speculative FP, reduction, width, segmented-memory, loop-control or
  spill changes merely to make the profile look comprehensive.
- CHIA round6 completed structured proposal generation, integrated-model and
  registry-v23 binding, and schema validation. It repeated the pending round3
  vector-versus-scalar comparison: DIV2's vector ELF is byte-identical to the
  existing entry8-ablation ELF, so it creates no distinct hardware pair or model
  revision. Its per-kernel scaling and alternating-order details are retained
  as protocol improvements, but this is not counted as an optimization
  iteration. The generated proposal, evidence manifest and review are under
  [`round6 resume`](hardware_review/characterization/chia-integrated-v1-round6-resume/).
  Registry-v24 and the live inventory-v4 record the duplicate to discourage
  rediscovery. Frozen V1 model, suite, inventory-v3 and historical registry
  snapshots remain unchanged.
- The 2026-12-06 bootbinary path audit is historical: those two manager paths
  contained the wrong digest, and the earlier status-only attempt did not
  establish worker identity. The fresh 2026-12-07 exact-copy and preflight
  outcome is recorded above. Never substitute the mismatching `83f55a08…0f4e66`
  file, alter the accepted image/driver, or rely on expired idle receipts.
  Historical evidence:
  [`accepted bootbinary copy audit`](hardware_review/characterization/worker-accepted-bootbinary-copy-audit-20261206.json)
  and [`round5 preflight`](hardware_review/characterization/worker-readonly-preflight-round5-20261207.json).
- Storage at this checkpoint: Home has about 19 GiB available; scratch has about
  77 GiB available (97% used). Keep raw results and builds on scratch, avoid
  copying build trees or images, and do not start large new builds until scratch
  has safe headroom. The local agent command host remains unavailable to the
  two completed review agents; no new agent process was started.
- Next actions: (1) prepare a distinct stock-versus-Integrated-V1 batch from
  exact compiler/source identities and pass its image-specific space gate;
  (2) prioritize that batched suite, not another byte-identical DIV retest;
  (3) use existing portable TSVC full-
  TU screens to select correctness-ready, compiler-sensitive kernels and keep
  calibration and reserved-generalization sets explicit; (4) feed the stock
  comparison and round6 duplicate outcome into CHIA, requiring it to propose a
  locally testable whole-model improvement or identify the exact missing
  evidence; (5) preserve s122, measurement, and boot-fault work as parallel
  diagnostics rather than gates on unrelated kernels.

# Checkpoint: Integrated CHIA V1 and N64 boot-fault comparison (2026-12-07)

## Current execution checkpoint: integrated stock comparison and CHIA round4 review

- Follow the user's final campaign direction: the primary performance question
  is whether one fixed integrated CHIA model beats unmodified stock GCC across
  a diverse mixed suite. Scalar-vs-vector speedups are diagnostic only. Keep
  Rocket-tuned external stock, Saturn parent, numerical-only-28, Integrated
  CHIA V1, and each candidate as distinct reference roles.
- New full-TU instruction-byte audit compared stock Rocket GCC, Saturn parent /
  Integrated V1, and the recovered numerical-only profile on the same portable
  TSVC source (158 externally visible functions). Stock vs Integrated V1 differs
  in six bodies: `s1112`, `s112`, `s114`, `s122`, `s332`, and `s482`; Integrated
  V1 is instruction-byte-identical to the Saturn parent in the prior screen.
  Stock vs numerical-only differs in three (`s1112`, `s114`, `s122`). This is
  codegen evidence only: no full-TU correctness or target timing is implied.
  `s122` remains correctness-sensitive; its separate scaled QEMU oracle passed
  for stock and numerical-only. Record:
  [`stock-vs-integrated codegen comparison`](hardware_review/characterization/integrated-v1-stock-vs-codegen-comparison-20261207.json).
  Objects/disassemblies are private under
  `/scratch/trazzaque/Corey/integrated-v1-stock-assembly-crosscheck-20261207`.
- CHIA round4 completed with valid structured output, integrated-model snapshot,
  supplemental manifest and registry-v21 validation. The proposed DIV element
  cost 4→0 with entry=8 is the already-built `entry8_ablation` profile and the
  exact mixed-kernel vector ELF already recorded in the interaction evaluation.
  Manual review therefore classifies it as a duplicate proposal/target-test
  request, not a new codegen iteration or performance result. The registry's
  reverse-parameter/profile duplicate gap is recorded in immutable registry
  v22 and inventory-v2. Proposal, manifest and review are preserved under
  [`round4`](hardware_review/characterization/chia-integrated-v1-round4-20261207/).
- Integrated CHIA V1 remains a frozen, coordinator-composed experimental
  profile: direct-strided entry=8 plus DIV/REM element=4, other mechanisms
  inherit the Saturn parent. It is not performance-promoted. The fixed suite-v2
  includes stock GCC, Saturn parent, numerical-only, V1 and scalar controls;
  QEMU is correctness-only. Use V1 as the initial integrated comparison
  configuration, while keeping parent as rollback and historical baseline.
- Hardware remains gated: prior fresh admission found the base bootbinary hash
  differed from the accepted lock, and idle receipts expired. No hardware was
  dispatched in this checkpoint. Refresh exact formal preflight before any
  task; do not rebind the accepted image or weaken guards. Home had about 19 GiB
  free and scratch about 83 GiB free at checkpoint; continue placing raw data on
  scratch and avoid compiler/build duplication.
- Next work: (1) use the existing distinct vector/scalar mixed-kernel ELFs only
  if fresh admission passes; (2) prioritize a batched, correctness-ready stock
  vs Integrated V1 target suite; (3) grow portable TSVC working coverage by
  reusing the standalone extractor and full-TU screens, not kernel-specific
  infrastructure; (4) make the next CHIA proposal explicitly consume the
  stock-vs-integrated record and round5 local result using registry-v23; (5) retain measurement,
  s122, and boot-fault investigations in parallel, without letting one kernel
  block the integrated evaluation.

## Integrated CHIA V1 round5: DIV element-cost boundary and stock comparison

- Round5 used the preserved CHIA proposer runtime and a fresh immutable evidence
  manifest with the frozen Integrated V1 context and registry-v22. Structured
  output, proposal schema, snapshot binding, manifest hashes and registry
  classification all passed. Proposal
  [`saturn-proposal-20261207t071400z-ffdec3ed`](hardware_review/characterization/chia-integrated-v1-round5-20261207/generated-proposal.json)
  refines round4's missed boundary: DIV element cost 4→2 at entry=8, predicting
  vectorization for the mixed N64 kernel. It correctly keeps performance
  direction unknown.
- The candidate was built with existing GCC binaries, not a compiler rebuild.
  Its trace matches the proposal: vector-body cost 91→59, entry prologue remains
  17, scalar iteration cost 9, reported profitability threshold 16, and the
  N=64 loop selects vector code. V1 cost=4 remains scalar. The DIV2 full ELF
  (`a513caa6…e879ac`) is byte-identical to the existing parent/entry8 vector
  ELF; its kernel instruction bytes are also identical to the stock and
  numerical-only controls. Stock GCC, numerical-only, DIV2, and the prior
  Integrated V1 scalar binary each pass the independent full-array QEMU oracle.
  QEMU cycles were discarded. This confirms the local profitability/codegen
  prediction, not hardware performance. Candidate profile, validation and
  review are under
  [`round5`](hardware_review/characterization/chia-integrated-v1-round5-20261207/);
  registry-v23 records the candidate and ELF alias.
- The new stock comparison makes the central tradeoff concrete: stock Rocket
  GCC vectorizes this loop; Integrated V1 with DIV element=4 scalarizes it;
  the DIV2 candidate restores code identical to stock. Stock and
  numerical-only have the same kernel instruction stream; their profitability
  traces differ in scalar iteration cost (9 vs 18). Only target cycles can
  determine which strategy is faster on this kernel.
- Fresh manager verifier code and acceptance records were hash-matched, but
  formal preflight stopped before connecting to either worker because the
  platform lock's base bootbinary path resolves to `83f55a08…0f4e66` rather
  than the accepted `dbdf30ca…9673eb8`. This reproduces the exact artifact gate;
  neither worker's current task state was queried. No worker operation or
  mutation occurred. See
  [`round5 preflight receipt`](hardware_review/characterization/worker-readonly-preflight-round5-20261207.json).
  Do not stage or dispatch until the exact accepted copy is located through the
  reviewed path and a fresh read-only preflight passes.
- CHIA round5 did use round4's duplicate feedback, but its cited evidence list
  omitted the new stock-vs-integrated codegen record even though that record was
  bound in the manifest. Future prompts should require each relevant artifact
  to be cited and explain how it changes the proposal, rather than treating
  manifest inclusion alone as evidence of model learning.
- Next: keep Integrated V1 frozen as the first unified comparison profile;
  compare stock, parent, numerical-only-28 and V1 on the same mixed suite.
  The local DIV2 candidate remains unpromoted until valid target measurements,
  per-kernel completion checks, repeated runs and broader regressions are
  resolved. Reuse the existing vector/scalar ELF pair only once admitted; do
  not rerun duplicate profiles.

## Resume checkpoint: numerical-only reference recovered (2026-12-07)

- The exact historical 28-parameter numerical-only compiler/profile was found
  in its existing scratch build, not rebuilt. Candidate ID
  `88a22f77095e368cb4e292665799f621f8023dcbb35d0825e4b79a32a617e2b0`; profile
  SHA-256 `b7074ce545ed9d080715e918e1f1d4156d94ddb99a8563d53dd203baa215fb0a`;
  cost diff SHA-256
  `b67882ed307c2e002ec8c34482fb785070781137ab9cd45bc8b70fb6b5b378d6`;
  candidate driver/cc1 SHA-256 `f2a0ad93872f29db08bf17472f2d9009880641fea9f5d4195ddb917679267537` /
  `0aff84990be8813141510d2a9f842c22ccdd8242e90973aa48a5f3b7e1d56987`. It
  was compared locally with stock GCC on the same original portable TSVC source
  SHA `d87fdcf902720c09f1191fd310f5b80e1c95a1fd48394d6cced7cd78ad01a8af` and
  the same Rocket-tuned flags. Three of 158 function bodies differ: `s1112`,
  `s114`, and `s122`. `s122` changes from 8 to 21 RVV mnemonics; the other two
  have different instruction streams with unchanged RVV mnemonic counts. The
  `.text` section grows by 158 bytes. This is codegen evidence only; correctness,
  dynamic execution, and performance are untested in this comparison. Exact
  hashes and changed-function instruction-stream digests are in
  [`numerical-only TSVC codegen comparison`](hardware_review/characterization/portable-tsvc-numerical-only-codegen-comparison-20261207.json);
  disassembly/object/dump files remain under private scratch at
  `/scratch/trazzaque/Corey/integrated-v1-tsvc-numerical-only-screen-20261207`.
- The recovered profile's effective Rocket-tune changes are scalar-to-vector
  cost 1→4 for both VLS and VLA, and generic scalar-store cost 1→4. The patch's
  explicit `generic_vector_cost` pointer is behaviorally equivalent to the
  `NULL` fallback in `get_vector_costs()`; do not count it as a third mechanism.
  The model inventory now has a new immutable suite-v2 manifest reflecting the
  recovered control. Suite v1 and the Integrated CHIA V1 context snapshot remain
  unchanged because their hashes are historical evidence.
  Suite-v2 SHA-256 is
  `14b02ebd60092c999e4063df42e62fac7f5f4ab05500ead93d2504f9917159a6`.
- Follow-up s122 diagnostic compiled the original full TSVC translation unit
  and called only `s122` with runtime `n1=1,n3=1`, preserving the model-sensitive
  non-specialized loop. The private copy changed only `iterations` from 100000
  to 10 and used an independent full-array bitwise oracle. Stock and numerical-
  only both passed QEMU (zero mismatches, same FNV64 `b0d10c9641df0f09`). Their
  s122 codegen contrast reproduced: 172/8 static instructions/RVV mnemonics
  versus 221/21. The earlier simplified extraction constant-specialized the
  bounds and emitted identical `.text`, so it did not preserve this decision
  boundary. This does not explain the prior Saturn target failure and is not
  timing evidence. Details are in
  [`s122 numerical-only QEMU check`](hardware_review/characterization/portable-tsvc-s122-numerical-only-qemu-correctness-20261207.json),
  SHA-256 `a327665361016ddb8cdfbc88de17b4dca2aeab92b41bd3afd7f6bd0a037ab53c`;
  all copied licensed sources and ELFs remain private on scratch.
- Integrated V1's five-profile full-TU TSVC screen remains a separate
  Saturn-parent comparison: all five outputs were identical, although entry8
  changed 44/717 cost analyses and DIV cost changed none. Thus the new
  numerical-only result is a useful distinct codegen control but does not yet
  show that Integrated V1 improves over numerical-only.
- Hardware admission is still blocked by the accepted bootbinary path mismatch
  (`83f55a08…0f4e66` present vs accepted `dbdf30ca…9673eb8`). Do not edit locks
  or dispatch against the mismatched image. Last valid worker-idle receipts
  have expired, so current worker availability is unknown until fresh formal
  preflight; no worker operation has been started in this checkpoint.
- Next: add correctness checks for the remaining changed bodies (`s1112`,
  `s114`), preserving runtime inputs that affect their cost decisions; prepare a
  matched four-model compiler/codegen matrix (stock, Saturn parent,
  numerical-only, Integrated V1); refresh formal worker admission only after
  the accepted bootbinary is restored by exact hash. Continue CHIA evidence-
  state and non-memory mechanism work while hardware remains blocked.

## Latest integrated-model iteration (2026-12-07)

- Using the round2 duplicate review as feedback and the new exact-parameter
  candidate guard, CHIA round3 proposed a bounded target comparison of the
  already distinct entry8-ablation vector ELF (DIV cost=0) against integrated
  V1's scalar ELF (DIV cost=4) on the mixed N64 kernel. This tests an existing
  V1 profitability decision; it does not change coefficients. The proposal
  passed schema, registry-v20, integrated-parent, and evidence binding checks
  and is retained for a future target run. Review and proposal are in
  `hardware_review/characterization/chia-integrated-v1-round3-20261207/`;
  registry v21 records it. Hardware use remains blocked by the accepted
  bootbinary SHA mismatch, so no stage or worker task exists.
- A second structured CHIA request used frozen V1, registry v19, and the
  complete-TSVC no-codegen screen. CHIA returned the same DIV element-cost
  4→3/N64 proposal already present in round1. Schema, registry, and hash
  validation passed, but manual review rejected it as a duplicate: the new
  TSVC no-reach result does not distinguish that pending N64 candidate. The
  exact draft and review are preserved in
  `hardware_review/characterization/chia-integrated-v1-round2-20261207/`;
  registry v20 records the rejection. This generation is not a new model
  optimization iteration.
- The proposer now exposes exact parameter signatures of still-proposed or
  pending registry candidates in the CHIA packet and instructs CHIA not to
  repeat one unless candidate-specific target evidence changes the hypothesis.
  The integrated-parent test binds registry v20 and checks the pending DIV
  4→3 signature. This addresses a concrete repetition failure; it does not
  replace human review of novelty or usefulness.
- The integrated full-TU TSVC screen compared five profiles and found one
  identical assembly hash for all of them. Entry8 changed 44 of 717 cost
  analyses in 10 loops without codegen changes; DIV element cost changed no
  cost records. It is a no-reach/compiler-sensitivity result, not runtime or
  performance evidence. The exact screen is
  `hardware_review/characterization/integrated-v1-portable-tsvc-fulltu-screen-20261207.json`.

- Added a hash-bound CHIA context snapshot for Integrated CHIA V1, including
  the frozen model, mechanism inventory, benchmark split, and initial plus
  mixed-kernel local evaluation. Snapshot SHA-256:
  `459ba29d1dcfb7f1a1110ab133eec1fbb53024e5b17595affeb979182cc3a1a6`.
- Extended the structural proposer so V1 can be the explicit parent model,
  recorded separately as `parent_model_id`. The historical V3 proposal is
  background provenance only. The tests verify exact model/snapshot binding.
- CHIA generated proposal
  `saturn-proposal-20261207t055212z-84e3fa2b`, a numeric refinement against
  V1: DIV/REM element cost 4→3. It predicts N64 u32 returns to VLA vector code
  while u64 remains scalar. Performance direction is unknown. Schema,
  registry v17 classification, duplicate/signature checks, and evidence
  binding passed. Proposal SHA-256:
  `e0cea88e75857e64fe665725e472bc32e0ff2aac3626f4dca06564649bc7b497`.
  Registry v18 records it as proposed, not accepted.
- CHIA's first draft omitted the registry entry matched by a curated
  direct-strided alias. It was preserved as rejected output; the prompt now
  requires every matched alias ID. Registry validation was not relaxed.
- Recompiled N64 parent/candidate with the existing parent GCC/cc1 build and
  exact integrated profile delta. Parent ELF SHA:
  `c4c4a499d7960d165c918842f488e040af3b15cff28f8e55a11f85b5e6dc3128`;
  candidate SHA:
  `238596b0b4bd8164db2b3b46d670a07a469d368ab9d60348ae0e07c3a44f9827`.
  Both are byte-identical to the previously built element4/element3 ELFs.
  Both pass QEMU pre/post full-array oracles, but both fail the QEMU
  counter-scaling gate. QEMU emits no timing rows; no target run occurred.
  The direct-strided entry component is not exercised by this DIV-only source.
  See `candidates/saturn-integrated-chia-v1-div3/profile.json` and
  `hardware_review/characterization/chia-integrated-v1-round1/`.
- Completed the mixed-kernel factorial with six profiles. Parent and entry8
  produce the same VLA vector ELF; div3-only, div4-only, integrated V1, and
  integrated V1-div3 all produce the same scalar ELF. All six pass the
  separate scalar full-array oracle in QEMU. Entry8 changes selected GCC
  strided-load prologue terms from 0 to 8 but leaves parent codegen unchanged.
  DIV3 lowers the integrated model's abstract vector cost (91→75 at the
  estimated VF8 attempt), yet remains unprofitable and has no emitted-code
  effect versus V1 in this combined loop. This is compiler sensitivity and
  correctness evidence only. See
  `hardware_review/characterization/chia-integrated-v1-round1/mixed-kernel-validation.json`;
  raw dumps, ELFs, and disassemblies remain on scratch.
- Integrated V1 full-TU portable-TSVC local screen now covers five profiles: parent, entry8 ablation, DIV4 ablation, Integrated V1, and V1-div3. All five assemblies are byte-identical (SHA-256 `5bc3abe9…895af3`); the result also reproduces the earlier Saturn-TU assembly hash. Entry8 changes 44/717 cost analysis blocks across 10 kernels, with no final code effect. DIV element-cost changes affect none of those 717 blocks. No target timing or runtime correctness was collected; do not spend hardware on these identical binaries. Exact compiler, source, cost transitions, and private raw-artifact locator are recorded in `hardware_review/characterization/integrated-v1-portable-tsvc-fulltu-screen-20261207.json` (SHA-256 `25d4394c…3cbafb95`). Registry v19 attaches this evidence to both mechanism records without changing frozen V1 or the prior v18 snapshot.
- Tests passed: 55 structural proposer/schema tests and 2 integrated-model
  validation tests. Read-only manager check confirmed the accepted FireSim
  driver hash, but fresh formal preflight stopped before probing either worker:
  both current platform locks resolve `base_bootbinary` to a file with SHA
  `83f55a08…0f4e66`, not the accepted `dbdf30ca…9673eb8`. Two known existing
  copies were also 83f55a; a third expected path was absent. No accepted file,
  worker, task, or hardware state was changed. Do not rebind to a mismatched
  binary or dispatch; locate a byte-identical accepted copy through the
  reviewed provenance path or stop at this gate. The isolated preflight package
  is preserved under `/tmp/preflight-integrated-v1-20261207-r2` on the manager,
  with its input hashes recorded privately on scratch.
- Next: keep the exact V1/div3 candidate profile and QEMU result frozen; refresh
  formal admission only after the accepted bootbinary path is restored by the
  reviewed exact-hash mechanism. Continue TSVC screening, measurement analysis,
  and model research meanwhile. Historical worker receipts remain expired.

### Independent review notes

- The measurement fence review reports that the pinned Rocket FENCE interlock
  waits for vector-backend busy, and Saturn integration includes vector
  execution and memory busy signals. This supports source-level ordering, not
  exact accepted-FPGA source identity or proof that every external transaction
  is covered. Keep that qualification on all cycle claims.
- The s122 reviewer could not inspect the archived mismatch because the code
  execution host is missing; no s122 artifacts or worker state were touched.
  A fresh subagent request also failed on malformed Dec 2 session metadata.
  Do not retry the broken host repeatedly; resume independent local tracks.

- The project now has a frozen, modular Integrated CHIA V1 evaluation profile
  at `candidates/saturn-integrated-chia-v1/`. It composes the existing
  direct-strided entry=8 and integer DIV/REM element=4 hypotheses with
  parent-compatible values for every other component. Entry-only and DIV-only
  ablations are explicit. The model inventory snapshots all 26 entries in
  registry v17 plus the broader architectural categories; the suite separates
  calibration, validation, and reserved generalization.
- V1 is coordinator-composed from earlier CHIA component proposals; the
  composite was not itself proposed or hardware-tested by CHIA. It remains
  experimental. The rolling baseline is still the exact Saturn parent.
- Reused factorial results: parent, entry-only, DIV-only and integrated local
  profiles passed their QEMU correctness checks on the tested direct-strided
  and DIV/REM kernels. The unrelated coefficient leaves each kernel ELF
  unchanged; the composite aliases the appropriate individual treatment on
  those separate kernels. The reduction sentinel is byte-identical. This
  validates local main effects on separate mechanisms but not by itself their
  interaction. A new mixed N64 loop now combines 176-byte-strided loads with
  unsigned DIV/REM: parent and entry8 retain VLA e32,m1 vector code; DIV-cost4
  and integrated V1 emit the same scalar ELF. The entry term still raises the
  vector prologue estimate 1→17, but DIV-cost4 independently raises body cost
  27→91 against scalar cost 9 and rejects vectorization. All four variants
  pass a full-array scalar oracle compiled separately with external stock GCC
  for RV64GC with loop/SLP vectorization disabled; no target timing was
  collected. This is one
  interaction case, not evidence of additive performance or generalization.
  Details and hashes are in
  [`Integrated V1 initial evaluation`](hardware_review/characterization/integrated-chia-v1-initial-evaluation-20261207.json).
  The mixed-loop record is
  [`here`](hardware_review/characterization/integrated-chia-v1-mixed-interaction-20261207.json).
- External stock GCC was now compiled locally on the exact direct-strided and
  DIV/REM sources with `-mtune=rocket`; driver/cc1 hashes are fixed in the V1
  model and the compiler reports `g1b306039a`. QEMU full-array correctness
  passed for direct-strided and for DIV/REM's post-oracle, but DIV/REM's QEMU
  counter gate failed, so no timing was used. The source tree's complete
  cleanliness remains unverified. This is a real binary-level stock codegen
  comparison, not target performance. Older full-suite TSVC Rocket/Saturn
  screen used the custom Saturn compiler under two tune flags and is not an
  original-stock comparison.
- The original 28-parameter numerical-only control is now explicit in the
  hierarchy and benchmark roles, but its exact historical coefficient vector
  and build provenance are not yet reconstructed as a matched portable-TSVC
  profile. Old SPEC binaries are not a substitute; no matched numerical-only
  TSVC result is claimed.
- The inventory now covers every entry in registry v17, the broader
  architectural mechanisms, and all 28 legacy GCC cost parameters with their
  source-audit links. The validator binds the audit index and checks all 28
  report files. V1 leaves those legacy values at parent defaults unless one
  of its two explicit new-profile parameters applies.
- Local V1 validation passed: two focused tests, model/profile parity,
  registry/legacy-audit coverage, evaluation/reference hashes, JSON parsing,
  and `git diff --check`. The emitted GCC parameters reproduce the frozen
  `integrated-chia-v1` profile exactly. The initial local screen confirms
  distinct generated code versus stock and parent on the N=8/N=16 stride-176
  boundary and DIV/REM kernels; correctness passed as detailed in the bound
  result record, while DIV/REM QEMU timing remains suppressed by its counter
  gate. No target result is available.
- N64 round35 ran once on each worker. Both guest images panicked in Linux
  before benchmark entry. The immediate fault is EPC at the second halfword of
  a 32-bit instruction in the accepted bootbinary; the initiating redirect or
  replay event is unresolved. These runs have zero usable DIV/REM rows. Both
  workers were safely stopped with the reviewed exact-task procedure, and
  read-only postflight passed: worker1 receipt SHA
  `539a2f909ed6db4639e8ece88579ef1cf0625674ac19f0cea6a921701ef1293a`, worker2
  receipt SHA `8bce9f7e52fcd9d2b957bd63a4aceaa9bb5211c1a4a4c176180c798412cea940`.
  These postflights show idle but do not admit new work; formal preflight must
  be refreshed before any dispatch.
- Research resumes on parallel tracks: integrated profile development and
  ablations; DIV/REM architecture and quotient classes; per-kernel cycle
  validation; FP/reduction/width/LMUL; loop control and memory; portable TSVC
  coverage; s122 correctness; and the kernel boot fault. The code-mode host is
  still unavailable, so do not repeatedly retry subagent creation.
- One subagent audit request failed because the shared thread-store could not
  parse an old session metadata file. Do not repeatedly invoke the same
  failing spawn path; continue locally until a safe host recovery is available.
- Next: recover the exact 28-parameter numerical-only vector and compile that
  profile on a matched portable-TSVC subset; extend CHIA's structured evidence
  context to consume Integrated V1 and its outcome without misrepresenting
  the coordinator-composed model as CHIA-authored. Prepare a mixed-mechanism
  local kernel to test interaction, then use fresh worker admission only for
  correctness-ready candidates with a valid guest path. The parent remains
  the rolling baseline; V1 is not promoted.

---

# Historical checkpoint: CHIA round35 recovered; parallel research frontier (2026-12-07)

- Refreshed worker admission after the prior receipts expired. The formal
  verifier found that `br-base-bin` at the platform lock's recorded path had
  changed from accepted digest `dbdf30ca…9673eb8` to
  `83f55a08…0f4e66`. A separate existing copy still matched the accepted
  digest exactly. Temporary lock copies changed only
  `artifacts.base_bootbinary.path` to that byte-identical file; neither the
  accepted file nor platform was modified. Fresh read-only preflight then
  passed both workers at 04:06:43–04:06:45 UTC; both were idle. Details are in
  [`worker preflight refresh`](hardware_review/characterization/worker-readonly-preflight-round35-refresh-20261207.json).
  These receipts expire after five minutes and admit no task; refresh them
  immediately before any stage or dispatch.
- The first preflight attempt mistakenly supplied old receipt JSON where
  platform-lock inputs were required and stopped before checking workers. A
  later transfer was interrupted by the manager shell's startup banner; no
  checkout or worker state changed. The verifier package was then transferred
  through stdin to manager `/tmp` and its source modules were hash-checked.
- After context recovery, `verify_bundle` and all 120 generic-C adapter tests
  pass; the N64 manifest and private bundle hashes remain unchanged. QEMU
  establishes correctness only: the broad scale gate fails for every role,
  so there are no QEMU timings. No N64 stage or task has been created.

- Retried the preserved DIV/REM round35 snapshot with the same `gpt-6-sol`
  high-reasoning backend after the user completed supported Codex device login.
  CHIA generated proposal `saturn-proposal-20261207t033837z-d51955bd`; its
  structured record passes `validate_record`, the registry classifier passed,
  and every supplemental evidence locator/revision matches the exact hashes in
  the immutable round35 manifest. The proposal is classified as a refinement
  of `arithmetic.integer_divrem.element_service_cost`, related to the prior N12,
  round33, and quotient-class records. It proposes only the diagnostic
  coefficient 0→3 boundary experiment: preserve vector u32 DIV/REM and scalarize
  u64 in the screened cases. Performance direction is explicitly unknown. This
  is one genuine CHIA proposal-generation step, not an implementation,
  correctness result, or hardware result.
- The proposal and sanitized execution receipt are in
  [`round35 retry`](hardware_review/characterization/chia-divrem-tripcount-round35-retry-20261207/).
  Proposal SHA-256 is `1aac74a115696f735254a93846b59370ccac3c3425dcbcc0218700e1d08a622e`;
  receipt SHA-256 is `3cb88bbbe06f1385f573a21ba610fc94929720f198100750f9eb1c5df715c4b2`.
  Registry v17 records the proposal and its new contract status while
  preserving v10 (the exact snapshot round35 consumed), v15, and v16.
- Current research tracks remain concurrent: (1) DIV/REM quotient classes and
  longer-trip target measurements; (2) per-kernel scale/completion and external
  cycle validation; (3) FP/reduction resource and profitability analysis;
  (4) VLEN/DLEN/LMUL and live-tail decisions; (5) s2102 scalar/vector control
  and its N23/N24 regressions; (6) contiguous/strided/indexed/segmented memory
  generalization; (7) portable TSVC screening and s122 correctness; and (8)
  registry/evidence-state maintenance plus future integrated ablations.
  Previously completed results remain in their historical checkpoint sections;
  none are being restarted here.
- A fresh read-only manager preflight using the current canonical verifier
  copies passed worker1 and worker2 at 2026-12-07 03:41 UTC. Both were idle with
  the accepted AGFI/driver/shell/SDK; free space was 31,044,239,360 bytes and
  10,592,321,536 bytes respectively. Sanitized receipt hashes are worker1
  `3601f900f8baaa76c82aade8c39c4b3fff7477acc56a8bac5521605e61889015` and
  worker2 `05cf039848563d693bfe0b5ec9bd29a4cb6ed1d15cca13f78ca455783008429c`.
  They expire after 300 seconds and admit no workload. The manager process scan
  showed no active FireSim/FireMarshal/rsync task. Refresh per-worker admission
  immediately before any future stage/task operation.
- The prepared N64 DIV/REM mode-crosswalk now has its own fixed generic-C
  contract, `integer-divrem-cost-sensitivity-n64-v1`, binding five unique
  existing ELFs at exact N=64: Rocket scalar, Saturn scalar, parent, element3,
  and element4. The Rocket-tune vector ELF is byte-identical to parent in this
  patched compiler and is omitted as a duplicate. QEMU full-array oracles pass
  for all five; each fails QEMU's broad 1x/2x scalar counter-work check and
  correctly emits no timing rows. Local bundle intake passed, and all 120
  generic-C adapter tests pass. Exact manifest SHA-256 is
  `e59808bd128bb87deb91e6cfed8dc02d5b4ca29d8dba73fb3a292aea129567fc`; private
  bundle SHA-256 is `df8fd0840fa7eff81241ba67e00112b8c8a9b66bcb580154b48296aca4a4e2f6`.
  The harness has a global per-ELF counter-work gate plus each kernel's fence,
  result readback, and full-array post-oracle; it does not yet perform an
  independent per-kernel scale test. Any passing target rows are exploratory
  pending that stronger gate, order-balanced repeats, and independent boots.
  See the fixed-contract validation record and generic-C README.
- Recovery validation on 2026-12-07 rechecked the exact local manifest and
  private tar hashes, reran `verify_bundle`, and passed the complete 120-test
  generic-C adapter suite. No hardware stage or task was created for N64. The
  prior worker receipts are stale; refresh admission before any stage. The
  QEMU global scale-gate failures are preserved as correctness-only results,
  and any later target rows remain exploratory until per-kernel scaling is
  validated.
- Subagent spawning remains unavailable: the collaboration host rejected a
  new task because a historical Dec 2 session file lacks valid session
  metadata. No session/history file was modified. Continue the independent
  reviews locally rather than repeatedly retrying that broken spawn path.
- The contract and local checks were committed and pushed as `809151f1e`.
  The subsequent hardware outcome is recorded in the later round35 checkpoint
  below. Keep the QEMU scale failures visible and do not claim per-kernel-
  certified timing. In parallel, continue source-to-consumer work on
  FP/reductions, width/tails, loop control, memory and the s122 diagnostic; keep
  its consumed panic stage closed. Establish a per-kernel scale-gate harness
  before treating any timing rows as validated performance.

### N64 round35 hardware attempt and boot-fault comparison (2026-12-07)

- The two preplanned, order-balanced N64 samples were each admitted and run
  once through the guarded generic-C path. Worker1 sample 001 used image
  `d974489a…cc4692bf6`; worker2 sample 002 used image
  `77af0938…f1e79cc1`. Both used the accepted AGFI, driver and bootbinary and
  finished through the exact-driver failure stop plus read-only idle postflight.
  Neither reached guest init dispatch, a benchmark ELF, an oracle or a cycle
  row. These are boot-failure outcomes, not DIV/REM evidence. Full sanitized
  receipts are in
  [`N64 round35 boot-failure record`](hardware_review/characterization/divrem-n64-round35-boot-failure-20261207.json);
  raw UARTs and manager receipts remain in the private scratch archives named
  there.
- Both UARTs are effectively identical through the fault: Linux
  `6.6.0-00004-g67bc4513761f`, PID 60 `rcS`, `scause=2`, EPC
  `0xffffffff80060004` (`do_raw_spin_unlock+0x88`), RA in `handle_page_fault`,
  `status=0x0000000200000120` (VS bits 10:9 are Off), and `stval/badaddr`
  `0x000f0007`. Both panic at guest time 0.371401 s. Neither emits the guest
  launcher or benchmark-entry marker.
- A read-only extraction from the exact accepted bootbinary (SHA-256
  `dbdf30ca…9673eb8`) shows its payload at the EPC-mapped offset contains
  `23 91 07 00 0f 00 10 04`: the 16-bit parcel at `0x60002` begins a 32-bit
  instruction, while the reported EPC at `0x60004` points to its second parcel
  and decodes the cross-boundary word `0x000f0007`. This establishes a
  mid-instruction PC as the immediate illegal-instruction mechanism. It does
  not identify the redirect, replay, exception-return, or fetch event that put
  the PC there.
- The current worker1/2 guest rootfs images have different hashes, but share
  the accepted base rootfs and byte-identical `/etc/inittab`, `rcS`, early
  init scripts, `S10mdev`, and BusyBox. `/lib/modules` is absent, so the
  optional `find /sys` coldplug branch in `S10mdev` is not taken. A previous
  clean worker2 generic-C guest also has the same accepted bootbinary and the
  same checked early startup-file hashes. Thus the failure is not tied to the
  DIV/REM executable, new `S99run`, or worker1 alone. This supports a
  run/environment-sensitive platform fault, but differing whole rootfs hashes
  mean exact-image determinism is still untested. Do not blame the `find`
  branch or claim an RTL root cause.
- Worker1 and worker2 are idle. Latest read-only postflight free space was
  28.9 GB and 8.4 GB respectively; no image or experiment artifact was deleted.
  Worker2's setup copied roughly 27.5 GB of runtime files while free space
  remained stable around 8.4 GB. Do not launch concurrent full syncs there.
- CHIA round35 remains a validated proposal only: coefficient 0→3 proposes a
  width-selective u32/u64 DIV/REM boundary, but this batch produced no hardware
  measurements. Do not implement or promote its coefficient from these
  failures. Next actions: independently validate the TraceRV retired-PC smoke
  contract and assess whether a bounded trace can observe the kernel path;
  continue local cost-consumer analysis and TSVC screening in parallel. Retired
  PCs can narrow the last committed instruction, not by themselves prove a
  fetch/redirect cause. Revisit hardware campaigns after that evidence path or
  another already successful guest route is established.

# Checkpoint: CHIA Codex authentication restored (2026-12-07)

- The current research-host Codex CLI had no active login under the configured
  Codex home and reported `Not logged in`; no credential contents were read.
  The latest round35 attempt therefore failed before proposal generation with
  HTTP 401 and is not a CHIA iteration.
- The user completed the supported `codex login --device-auth` flow on the
  research host. `codex login status` now reports `Logged in using ChatGPT`.
- Verified the existing CHIA `CodexLLM` endpoint with one minimal request using
  the configured `gpt-6-sol` model and high reasoning: success, response
  `AUTH_OK`. No model/provider substitution or proposal generation occurred in
  this verification. Credentials remain outside the repository.
- This authentication checkpoint is superseded by the round35 retry checkpoint
  immediately above. The original HTTP 401 attempt record remains immutable.

# Storage checkpoint: verified completed-agent archives moved off scratch (2026-12-07)

- Shared scratch had only 6.2 GiB free. Moved the compressed completed-agent
  archives for the 210-session 2026-12-05 set and 40-session 2026-12-07
  follow-up to local `/var/tmp` on the separate root ext4 filesystem. Both
  destination archives were byte-hash checked, the full copied folders passed
  `diff -qr`, and both `zstd -t` checks passed. The first manifest classifies
  all 210 entries as `task_complete`; the follow-up manifest's previous checks
  report zstd, tar comparison, exact member list, and source stability passed.
- New archive root: `/var/tmp/trazzaque/saturn-storage-archive-move-20261207/`.
  Relocation manifest:
  `/var/tmp/trazzaque/saturn-storage-archive-move-20261207/relocation-manifest.json`.
  SHA-256s are 210-session archive
  `ead7e5d636b62ec167b2d90b8c6c035da1b89993b6a408c4e7e771a85b654c5a` and
  follow-up archive `a999abfc8f0f7e33a37c15e2ce7c2844c297d1b4de92c28e81cb8ad84300979b`.
  Original session files were not deleted. Small source-side manifests and
  receipts remain under the former scratch backup folders; no session database,
  current session, credentials, research evidence, or compiler artifact changed.
- Scratch availability increased from 6.2 GiB to 17 GiB; home remains 18 GiB
  free. Root local filesystem has 360 GiB free. This is a relocation, not an
  archive purge. Do not remove the root-local archive copies without a new
  verified destination.

# Checkpoint: N64 DIV mode-set correctness screen (2026-12-07)

- Reused the existing GCC build and `integer_divrem_cost_v1/timed_bench_v2.c`
  harness to compile six matched N=64 profiles. No compiler rebuild, worker
  admission, stage, or dispatch occurred. All six QEMU executions passed their
  initial and post-run full-array oracles. The five unique ELFs and exact
  compile flags are in
  [`N64 DIV mode QEMU record`](hardware_review/characterization/divrem-n64-mode-crosswalk-qemu-20261207.json);
  private build/ELF/disassembly/QEMU artifacts are under
  `/scratch/trazzaque/Corey/divrem-n64-mode-crosswalk-hwprep-20261207-r2/`.
- The codegen distinction is now reproduced in the timed harness: N64 parent
  and the Rocket-tune control both emit u32 fixed `VL4,e32,m1` with 16 static
  vector divide sites; element cost 3 switches u32 to a VLA loop (one vector
  divide site) and scalarizes u64; element cost 4 scalarizes the tested u32/u64
  DIV/REM loops. The same-ISA Saturn scalar control passes the oracle as well.
  Rocket-tune and Saturn-parent ELF hashes match exactly in this compiler build;
  this is a tune control in the Saturn-patched build, not an independent
  upstream-stock GCC comparison.
- QEMU's 1x/2x `counter_work` gate fails for all six profiles: its measured
  32768-iteration counter delta is below the 16384-iteration delta. Each role
  prints `COUNTER_GATE|fail|timing=not-run` and `POST_ORACLE|pass`. These cycle
  values are not performance evidence and are preserved in the private logs.
  This is not a target failure; it demonstrates that QEMU cannot validate the
  harness's target cycle gate. A FireSim run would need a current formal
  preflight and the existing gate parser; no current worker receipt was
  refreshed here.
- Added registry v15 (25 entries), bound to the N64 machine-readable result.
  Direct registry validation succeeded; the focused registry tests remain
  10/10. The codegen transition is a useful hardware candidate because the
  resulting bodies differ, but target timing remains pending and the scale
  gate must pass per role before any cycle rows are admitted.
- Next: if the N64 batch is staged, compare the five unique ELFs only, retain
  Rocket-tune as an alias of parent, and run a fresh worker preflight. First
  examine whether the QEMU failure is expected for its user-mode cycle model;
  do not weaken the scale threshold. Interpret only target-side gate status,
  workload correctness, and matched raw cycle rows. Keep N12's two-boot result
  separate from this N64 mode screen.

# Checkpoint: FP contraction negative control and DIV/REM mode crosswalk (2026-12-07)

- Verified the canonical branch was clean at `b9c133ef0` before this work; no
  worker operation was started. The current work adds only local evidence and
  coordination records.
- Closed the FP fusion follow-up with a scalar-only control. With fast
  contraction the non-vectorized loop emits `fmadd.s`; with contraction off it
  emits `fmul.s` plus `fadd.s`. The vector variants likewise emit one `vfmadd.vv`
  versus separate vector multiply/add, while vectorizer info remains identical.
  The pre-combine cost observation therefore does not establish a relative
  scalar/vector profitability bias. No FMA cost patch is supported. The exact compiler revision/build and source hash are recorded in the JSON;
  these assembly-only diagnostics have no ELF identities. Private source/assembly
  remain under
  `/scratch/trazzaque/Corey/fp-cost-reach-local-20261206/`.
- Crosswalked the saved DIV/REM sensitivity archive (SHA-256
  `b19be6c37bf4c99e24e5d1b21217aa643d6e306aafec53f56c6be18e1dd6a0b0`). For
  `div32`, N=64/cost0 emits fixed `VL4,e32,m1` and 16 static `vdivu.vv` sites;
  N=64/cost3 emits one VLA loop-body `vdivu.vv`; N=64/cost4 emits scalar
  `divuw`. At N=128 and N=256, cost0 already uses a VLA vector loop. This is a
  concrete transition among fixed unrolled, VLA, and scalar forms, not evidence
  that the coefficient is too high or that one form is faster. It reinforces
  separating expected lane estimate, chosen mode/VF, runtime VL, and static
  operation multiplicity. There are no target timings for these exact forms.
- Added immutable records:
  `hardware_review/characterization/fp-fusion-scalar-vector-symmetry-20261207.json`,
  `hardware_review/characterization/divrem-tripcount-mode-crosswalk-local-20261207.md`,
  and registry snapshot v14. Registry v14 has 24 entries and validates all
  evidence hashes. Focused registry tests: 10 passed.
- Next concrete work: use saved GCC dumps to extract `vect_nunits_for_cost`,
  likely lane count, selected mode, and VF for N64 cost0/3/4 and N128 cost0;
  only then decide whether a new matched target experiment is warranted. For
  FP, move from cost-record reachability to a genuinely profitability-sensitive
  runtime-trip kernel with a scalar/vector contraction-matched control, but
  first establish QEMU correctness. Do not infer hardware speed from instruction
  count or revive a fused-cost patch based solely on the current symmetric
  control.

# Checkpoint: FP opcode-cost sensitivity screen (2026-12-06 23:42 UTC)

- After the prior `ef067e226` checkpoint, ran compiler-local diagnostics with the
  existing `g1b306039a-saturn-divrem-clean` GCC build; no GCC rebuild or
  hardware task. The source is a small ordinary-C float32 probe with separate
  add, multiply, multiply-add, divide, and reduction loops. Both contraction
  variants vectorize all five loops.
- Under `-ffp-contract=fast`, final `fp_fma` assembly has one `vfmadd.vv`;
  with `-ffp-contract=off` it has `vfmul.vv` plus `vfadd.vv`. The vectorizer
  info is byte-identical. In both dumps, each multiply and add expression in
  `fp_fma` is recorded as a separate `vector_stmt` of cost1 in each of six
  candidate-mode trials. `fp_div` is also one FP `vector_stmt` cost1 but maps
  in the reviewed Saturn source to an elementwise iterative unit. This is a
  concrete pre-combine cost/final-opcode question and resource-class gap; it
  does not prove a bad profitability choice or performance effect. Scalar
  contraction can also change the comparator, so any next test must match it.
- Machine-readable detail: `hardware_review/characterization/
  fp-opcode-cost-reach-local-20261206.json`; private compiler source/dump/
  assembly artifacts are under `/scratch/trazzaque/Corey/
  fp-cost-reach-local-20261206/`. Registry v13 adds this as an unproven
  mechanism, preserving v12 unchanged. No QEMU correctness or target timing
  was run; do not submit these kernels for hardware until an independent
  correctness oracle and a decision-sensitive comparison are prepared.
- The change is committed and pushed at `ef067e226`; current uncommitted
  work is only this new local compiler screen, its registry snapshot, and the
  coordination checkpoint. Next: check if the FMA precombine cost is decision
  sensitive under exact scalar/vector contraction semantics, and inspect the
  same target cost records on short/long trip counts. In parallel, use the
  existing width map to identify a saved non-DIV case where likely-width
  changes the actual profitability threshold; do not infer active VL from the
  likely-lane estimate. Keep hardware idle absent a validated, nonduplicate
  candidate and fresh preflight.

# Checkpoint: FP resource-class and vector-width accounting crosswalk (2026-12-06 23:27 UTC)

- Continued from pushed checkpoint `fcd305de2`; no worker task, image, stage,
  or manager operation was started. The last dual-worker read-only receipts
  remain the latest evidence (worker1 ~31.05 GB free; worker2 ~10.59 GB free);
  treat them as stale for dispatch. Worker2's three inactive duplicate guest
  images were already removed only after digest-matching manager copies, as
  recorded in the prior checkpoint.
- Validated local DIV/REM crosswalk note against the N12 cost-shape record and
  expected-width source map. It distinguishes VLEN/DLEN, minimum VLEN, VF,
  likely lane estimate, and emitted VL; the N12 mismatch between likely lane
  count 8 and selected VLS VL4 is a concrete question, not proof of cost
  overcharge. The hook estimates scalable candidate profitability; emitted
  active VL and divider request count are separate observations. No patch or
  hardware coefficient follows yet.
- Added a source-to-cost-consumer FP audit. In the reviewed Saturn checkout
  (`f503763b0c702ac3c423e58d8cc9d0975796a8c2`), ordinary FP add/mul/FMA share
  the pipelined tandem FMA path (two 64-bit blocks at DLEN128); FP divide/sqrt
  instead uses an elementwise iterative unit. The GCC `fp_stmt` callback
  selects by floating result type and not opcode/resource; no operation-aware
  FP adjustment is currently made in the reviewed target hook. Existing FP v6
  multiply numbers remain one-boot exploratory, while add/FMA target failures
  remain excluded. This supports investigating resource classes, not promoting
  a universal weight.
- Registry snapshot v12 now includes this FP distinction and the DIV/REM lane
  crosswalk. It is a new local snapshot, not a CHIA proposal or optimization
  result. CHIA remains unavailable (last invocation returned HTTP 401); do not
  count a proposal iteration until a proposal is actually generated.
- Exact new records: `hardware_review/characterization/
  divrem-estimated-lanes-versus-emitted-vl-20261206.md`,
  `fp-resource-cost-crosswalk-20261207.md`, and registry v12. Focused source
  hashes and target-evidence limitations are recorded in those files.
- Next: run local, no-rebuild compiler diagnostics on the existing portable-C
  FP add/mul/FMA/div and reduction kernels to establish exact reached cost
  records and whether an opcode distinction changes codegen under a known
  compiler artifact. Also crosswalk likely lane estimates against emitted mode,
  VF, VL and operation counts for a small set of non-DIV arithmetic, memory,
  and reduction cases using saved dumps before considering a target model
  change. Only changed, correctness-ready ELFs should consume worker capacity.
  Keep s122 panic investigation separate and resume only through a concrete
  observability experiment; no repeated failed guest.

# Checkpoint: worker2 duplicate-image recovery and divider architecture audit (2026-12-06 23:08 UTC)

- Recovered worker2 capacity without touching active research or accepted
  platform files. Under its existing runtime lock, removed exactly three
  inactive `saturn-spec-*` guest-image copies after confirming each image's
  SHA-256 matched a retained manager-side FireMarshal copy. No image descriptor,
  benchmark result, raw evidence, source tree, compiler, or accepted artifact
  was deleted. The exact workload IDs, digests, sizes, verification, and
  postflight are recorded in
  [`worker2 duplicate image cleanup`](hardware_review/characterization/worker2-duplicate-image-cleanup-20261206.json).
  Worker2 free space rose from 4.15 GB to 10.59 GB (6.44 GB recovered).
- Fresh read-only admission passed both workers at 23:08 UTC. Worker1 has
  31.05 GB free; worker2 has 10.59 GB free. Both report the accepted AGFI,
  driver, SDK, shell, correct instance, and idle status. New receipts are
  manager-side under `/tmp/saturn-dual-worker-preflight-20261207/`; their
  SHA-256 digests are worker1 `f7f6647551533fa270c14893274d2ea7e36e18c70a991bec6cc1a4b9b3dee709`
  and worker2 `9547ff7d4cc1bdf61cc379a48cc6398d9f9babe9baed9ba785d1388663a666ca`.
  No hardware workload was staged or dispatched.
- Audited the pinned divider implementation and saved
  [`DIV/REM RTL architecture audit`](hardware_review/characterization/divrem-rtl-architecture-audit-20261206.md).
  Source establishes scalar Rocket's operand-sensitive divider early-out,
  while Saturn vector DIV/REM is elementwise through one iterative 64-bit
  `MulDiv` configured without early-out; vector requests set `DW_64`, and the
  element index advances by one. This predicts a larger relative vector cost
  for narrow quotient classes and 32-bit vector operations. It does not prove
  the accepted bitstream was elaborated from the reviewed RTL, certify cycle
  boundaries, or justify a global element-cost coefficient. The audit defines
  falsifiable width/sign/operand-class/dependency/trip-count experiments.
- Added immutable CHIA mechanism-registry snapshot v11, recording divider
  early-out asymmetry as an evidence-linked refinement of the existing DIV/REM
  mechanism. It references the architecture audit, two-boot N12 target feedback,
  and local quotient-class screen; it makes no coefficient recommendation.
  Snapshot SHA-256 is `2803892c7cfbc9abe9ff78a927baa028354e5133d905e878f79ac58b6acfefaa`;
  v10 is unchanged. CHIA has not received a new proposal because its
  authenticated service still returns 401.
- The s122 sample003 pre-workload panic report and its exact source-status
  admission changes remain uncommitted. The diagnostic guest panicked in Linux
  init before the runner; no s122 benchmark ran. Do not reuse that consumed
  stage. The false `bnez a4` predicate versus saved `sepc` at target+2 sharpens
  the control-flow anomaly, but still does not locate the failing block.
- Current working changes include the source-status exact-ID retention for the
  completed DIV/REM and s122 stages, matching tests, the sample003 panic report,
  this checkpoint, the divider audit, the worker cleanup record, and the
  earlier read-only preflight record. Local validation and commit/push remain
  pending. CHIA's most recent proposal attempt still failed HTTP 401 before a
  proposal was generated; this is not a CHIA iteration.
- Next: validate the exact-ID source-status tests and JSON/SHA references;
  commit and push the coherent diagnostic/storage milestone. Then continue
  local GCC consumer analysis across divider, width/LMUL, and FP/reduction
  paths; prepare a CHIA evidence snapshot when its authenticated runtime is
  available. Do not spend worker2's remaining capacity on a large image sync;
  choose a bounded, correctness-ready batch sized for the actual available
  space and keep platform-panic work independent.

# Checkpoint: s122 panic evidence and dual-worker read-only admission (2026-12-06 22:42 UTC)

- Recovered the interrupted s122 diagnostic state. The exact worker1 sample003
  guest reached Linux init and panicked in `find` at 1.157293 s, before the
  generic runner or any s122 role launched. This is a platform boot failure,
  not an s122 correctness result or target-cycle measurement. FireSim's PASS
  after the reviewed failed-driver stop and the manager return code 0 are not
  guest success. The full private artifact archive and hashes are recorded in
  [`s122 mismatch-detail sample003`](hardware_review/tsvc-rvv-pilot/s122-mismatch-detail-hardware-sample003-20261207.json).
- New evidence sharpens the PC anomaly: UART saved `a4=0`; the exact bound
  kernel instruction at `do_raw_spin_unlock+0x2c` is compressed
  `bnez a4,+0x5a` at `0xffffffff8005ffa8`. Its predicate should be false, but
  the reported `sepc=0xffffffff80060004` is two bytes into the 32-bit `sh`
  at the branch's static target `0xffffffff80060002`. Decoding at `sepc`
  combines halfwords `0x0007` and `0x000f` into `vle8.v`; VS=Off explains the
  illegal-instruction trap. The accepted pinned Rocket source has explicit
  branch-misprediction kill/redirect logic and permits 2-byte PC alignment
  with C enabled. Evidence therefore points to an unexpected PC/control-flow
  or saved-state anomaly, but does not identify the faulty RTL block. Fetch,
  redirect, instruction-length, and exception-state traces are still missing.
  Keep this separate from the old s122 target oracle failure.
- All raw UART, guest failure record, task/image receipts, and postflight were
  copied to the verified private archive
  `/scratch/trazzaque/Corey/tsvc-s122-mismatch-detail-hardware-sample003-20261207/evidence.tar.gz`
  (SHA-256 `4d69710d7709816dbe279bdf1a693f960c2f2b59bbd11bc0713bc1632c1358c7`).
  The worker1 postflight passed idle with the accepted AGFI/driver; no workload
  role ran. Do not retry this stage or spend more time on this single guest
  failure without a distinct diagnostic that observes runtime fetch/redirect.
- Reconciled strict source-status entries for exactly two consumed stage IDs:
  completed DIV/REM element4 N12 worker2 sample002
  (`saturn-generic-c-36f42ec01f3d221a532cf5c5`) and the new s122 panic sample
  (`saturn-generic-c-bc15e6850c96acd76480ccf6`). Their descriptor/README
  digests are tied to the archived receipts. The updated tests admit only
  these exact descriptor and README paths; neighboring IDs or extra files
  remain rejected. This is source-audit retention only, not stage or retry
  authorization.
- Fresh formal read-only preflight passed both workers at 22:41:45 UTC using
  temporary platform-lock copies that changed only the paths for the four
  accepted base Linux artifacts. The originally referenced shared `br-base-bin`
  had drifted to SHA-256 `83f55a08…f0f4e66`; an existing copy under the worker2
  pinned tree matched the accepted bootbinary SHA-256 `dbdf30ca…9673eb8`, and
  its rootfs/Linux/BusyBox files also matched their locked digests. No original
  lock, accepted artifact, worker configuration, image, or task was modified.
  Sanitized receipts are in
  [`dual-worker read-only preflight`](hardware_review/characterization/worker-readonly-preflight-20261206t2241z.json);
  exact temporary locks and manager receipts remain private under
  `/scratch/trazzaque/Corey/worker-preflight-refresh-20261206/`.
- Live preflight found both workers idle and the accepted AGFI, driver, shell,
  and SDK intact. Worker1 has 31.05 GB free. Worker2 has only 4.15 GB free and
  must remain idle until safe space is recovered. The receipts expire after
  300 seconds; they admit no task by themselves. No new workload was staged or
  dispatched in this checkpoint.
- Storage is not currently critical on home (about 18 GiB free), but scratch
  has only about 6.3 GiB free and worker2 remains near full. Do not create more
  large copies or remove unverified artifacts. CHIA's last runtime attempt
  still fails with HTTP 401 before proposal generation. Independent agent
  execution remains unavailable because the configured
  `codex-code-mode-host` executable is missing; prior reviewers completed
  without running shell commands. Do not repeatedly retry that mechanism.
- Immediate work: keep the panic receipt and source audit intact; investigate
  the saved false-branch/PC+2 discrepancy only through a concrete fetch/redirect
  observability path. Meanwhile continue compiler-local analysis and CHIA
  evidence preparation. Revisit worker2 storage and CHIA runtime when a safe,
  specific path is available; do not treat either as completion of the broader
  optimization goal.

# Checkpoint: divider long-trip local sensitivity (2026-12-07)

- Screened the ordinary-C u32/u64 DIV/REM probe under the exact saved
  `g1b306039a-saturn-divrem-clean` compiler at N=64, 128, 256, 512, 1024, and
  4096. Parameter values 0/2/4 cover all N; values 1/3 cover N=64/256/4096.
  The final assembly decision tuple (u32 DIV, u32 REM, u64 DIV, u64 REM) is
  `VVVV` for 0/1/2, `VVSS` for 3 at each sampled trip count, and `SSSS` for 4
  at each trip count. At N=64 the vector body is statically unrolled more
  heavily; do not infer dynamic instruction counts from static opcode totals.
- QEMU full-array checks passed for N=64 and 4096 at c=0/3/4 (six ELFs).
  No target timing was taken. The result is that the existing per-vector
  operation penalty does not make c=3/4 return to RVV at longer N in this
  probe; it is **not** evidence scalar is faster at long trips. The c=3
  width split is a compiler sensitivity, not a proposed global coefficient.
- GCC c=3, N=256 traces show the specific operation-aware distinction: u32
  DIV's selected RVVM1SI analysis succeeds with vector inside cost 29, scalar
  iteration cost 4, and runtime threshold 8; u64 DIV's VF2 trial has vector
  inside cost 10 versus scalar 4 (`10/4 >= 2`) and is rejected. Multiple mode
  trials exist; see the raw trace archive before interpreting any individual
  threshold. The complete matrix and hashes are in
  `hardware_review/characterization/divrem-tripcount-cost-sensitivity-local-20261207.{md,json}`.
- Registry v10 is a new immutable snapshot, SHA-256
  `2e8c751e3fe2d020c02c4c66f5e404163b71085f5b81d618ae33a732656580a6`; all 18
  entries and referenced evidence hashes validate. It updates the DIV element
  entry with this local screen but does not promote any value.
- Attempted a real round35 CHIA proposal using the documented isolated Python
  3.12/Ray runtime, hash-bound supplemental evidence, and registry v10. Imports
  and local validation passed, but CodexLLM returned HTTP 401
  `authentication_failed`; no draft or proposal was generated. The sanitized
  attempt record is
  `hardware_review/characterization/chia-divrem-tripcount-round35-attempt-failure.json`.
  Do not count this as a CHIA iteration or replace it with a manually-authored
  record. Retry only after the authenticated endpoint is restored.
- The s122 mismatch-detail reporter has been added separately and locally
  validated, including an intentional one-element oracle-failure negative
  control that confirms index/bit details reach stderr while stdout stays one
  result line. See next checkpoint in this document. No worker, image, stage or
  task state changed; last worker receipts are expired.
- Current storage check (2026-12-07): home has about 18 GiB available, scratch
  about 8.8 GiB, and worker2's last receipt showed about 4.15 GB free. The
  verified 40-session archive remains under
  `/scratch/trazzaque/Corey/storage-backup/codex-completed-subagents-followup-2026-12-07/`;
  its originals are not covered by prior deletion approval and remain intact.
  Do not create another archive copy or delete those originals without explicit
  authorization. Keep large new artifacts off home and recheck scratch/worker2
  before staging.
- Latest CHIA runtime attempt failed before proposal generation with
  `authentication_failed` / HTTP 401. This is an endpoint/runtime blocker, not
  a proposal outcome. Do not inspect credential files or count it as an
  iteration. Resume after the documented authenticated endpoint works.
- Next: keep worker2 idle until its storage is sufficient; refresh worker1
  formal preflight before any new stage. Continue local compiler and CHIA
  evidence preparation rather than dispatching against expired receipts.
- Read-only manager check using the pinned SSH identity succeeded at this
  checkpoint; manager UTC was 2026-12-06 21:43. No `runworkload`, `infrasetup`,
  `FireSim-f2`, or `marshal` task was active. This is not a worker idle/admission
  receipt. A local preflight attempt stopped before SSH because the worker1
  platform lock names accepted artifact files available only on the manager.
  The old manager verifier package is from Dec 5, so it was not reused as a
  fresh admission check. Worker state remains stale. A fresh check requires
  transferring the exact current verifier modules/acceptance records into a
  unique manager `/tmp` package and running the existing read-only verifier.
  The scp and sftp attempts both stopped before transfer because the manager
  login shell writes `Agent pid ...` on protocol stdout; a read-only follow-up
  confirmed no file was created. Do not stage or dispatch until a clean
  transfer method yields a fresh verifier receipt.
- Agent spawn remains unavailable: the coordination tool rejected a new
  independent review because one historical Dec 2 rollout session file fails
  session-metadata parsing. No session file was inspected or changed and no
  repeated spawn attempt was made. Continue the local work directly until the
  session-store issue is resolved.
- The worker1 source-status mismatch was one exact historical s122 descriptor,
  `saturn-generic-c-55bb08e39f19c3913e4026bc`. Its installed descriptor hash is
  `b8aa7559e659d12ce40039d6ed78fac2e92ff0350cef9180d5887e808aa857ad`; its
  resolved rootfs hash (`ab2a59ba...fc768c`) and accepted bootbinary hash
  (`dbdf30ca...673eb8`) match the failed s122 sample-002 receipt. The ID is
  retained for exact descriptor/README source-status checks only, with tests
  rejecting arbitrary neighboring paths. With this one-entry correction, a
  fresh read-only worker1 preflight passed idle, accepted AGFI/driver/shell/SDK,
  with 33,243,078,656 free bytes; receipt SHA-256
  `056573d09d6935b1f6dbd7779c795f3a95c7ea35ad8aec31f47be55f932a76dc`.
  It expires after 300 seconds and admits no task by itself.
- The s122 mismatch reporter is now separated from the frozen v1 contract:
  the original `driver.c` is restored to its manifest SHA, while the new
  `driver_mismatch_detail.c` and `build_mismatch_detail_roles.sh` define a
  distinct `tsvc-original-s122-mismatch-detail-v1` manifest. Its three exact
  local ELFs pass the fixed-bundle verifier and QEMU full-array oracles. This
  is a correctness diagnostic bundle, not a timing candidate; no image or
  hardware task has been created. Next gate is offline stage verification,
  followed by a fresh worker preflight before any protected image operation.

# Checkpoint: s122 failure-detail capture locally validated (2026-12-07)

- Recovered the exact s122 target failure receipt and raw archive. The Saturn
  role had 8 full-array mismatches, but the saved guest stdout contained only
  the mismatch count/hash; no output array or mismatch indices were collected.
  The earlier codegen review still shows the stock/Saturn common e32,m1 body
  is the executed path at `LEN=32000`; the static mf2 difference is outside
  that path. This does not establish a cause.
- Updated only the isolated original-s122 harness failure branch to write the
  first 16 mismatch indices, FP32 bit patterns, and hexadecimal values to
  inherited stderr after the timed region. The existing one-line stdout
  result format stays intact on pass and failure, so the generic-C parser
  contract does not need to accept diagnostic lines as results.
- Rebuilt with the exact recorded xgcc/cc1 and reused the role-specific kernel
  object files. Scalar, stock, and Saturn kernel objects are byte-identical
  to the earlier target bundle; the harness is the only code-generation
  change. All three roles pass the full-array QEMU oracle at VLEN=256, and
  success output has no mismatch diagnostics. QEMU cycles are not timing
  data. Machine-readable record:
  `hardware_review/tsvc-rvv-pilot/s122-mismatch-detail-local-20261207.json`.
  Private ELFs and stdout/stderr checksums are in
  `/scratch/trazzaque/Corey/tsvc-s122-mismatch-detail-local-20261207/`.
- A controlled local negative control injected a one-element oracle mismatch
  after timing: QEMU exited 1, stdout remained exactly one normal result line,
  and inherited stderr identified index 0 with exact actual/expected FP32
  bits and a count of one. Its private source/ELF/output hashes are recorded
  in the s122 JSON. This validates the failure-reporting channel, not the
  hardware failure itself.
- No worker task, stage, image, or preflight was created. The last formal
  preflight remains expired; worker2 remains too low on storage for staging.
  Home is at 100% capacity. A separate 40-session completed-agent archive is
  verified on scratch, but its originals are not covered by the earlier
  210-session deletion authorization; do not remove them without explicit
  approval. This archive is the only currently identified large, safely
  movable home-space recovery candidate.
- Next: once authorized storage is available and worker1 passes fresh
  admission, create a distinct s122 diagnostic bundle using these exact
  binaries. Require stdout oracle handling and preserve inherited stderr/UART
  on a failed role. Do not retry the old stage, infer the cause from the
  mismatch count, or include any failed role in performance results. Continue
  independent compiler/CHIA work while storage and admission are addressed.

# Checkpoint: fixed-width DIV/REM quotient-class screen and CHIA state (2026-12-06 20:55 UTC)

- Added `microbench/integer_divrem_cost_v1/quotient_class_probe.c` and its
  minimal Linux `_start` shim. The source uses ordinary C, not RVV intrinsics;
  one noipa pointer kernel handles five runtime quotient classes at fixed u32
  or u64 width. Full-array scalar oracles pass under QEMU at N=12 and N=128 for
  parent and element-cost=4. This is functional validation only.
- Local GCC codegen shows parent vectorizes all four DIV/REM loops at both N;
  element-cost=4 scalarizes all four. At N=12, parent emits 3 vector operations
  per e32 loop and 6 per e64 loop, while the candidate emits 12 scalar ops.
  At N=128 parent emits one vector loop operation and candidate one scalar
  loop operation per body. As the runtime class is not visible to GCC, this
  screen cannot support data-dependent compiler costing. Machine-readable
  record: `divrem-quotient-class-local-screen-20261206.json`, SHA-256
  `ea59085c72978e2f6dfc73b1f0f4393cfe66ae189037a84da64dd333f0bdcb00`.
  Private ELF/assembly artifacts remain in
  `/scratch/trazzaque/Corey/divrem-quotient-class-local-20261206/`.
- The normal static link path lacked `crtbeginT.o` and static libgcc in the
  saved external toolchain. Rather than rebuild toolchains, the diagnostic was
  linked with a tiny non-arithmetic syscall entry shim (`-nostdlib`) and then
  QEMU-validated. No target timing was taken; the generic-C admission contract
  and runner are not yet prepared for this matrix.
- A round34 CHIA call consumed the new source/RTL/measurement/QEMU evidence and
  registry v9. It failed registry validation with
  `proposal must cite registry entries with the same parameter signature`.
  The generated draft was lost by the old proposer behavior; this exact failure
  is recorded at `chia-divrem-quotient-class-round34/attempt-failure.json`.
  The proposer now preserves invalid generated drafts as private, hashed
  rejection records rather than accepting them or discarding them. Its focused
  tests passed (51 proposer/registry tests total). Do not count round34 as a
  completed proposal or model improvement; the draft is unrecoverable.
- Registry v9 (`saturn-research-registry-v9.json`, SHA-256
  `12004054820028bb4eaec18175d2e64376f528a0cdd2261eb471b60726bef685`)
  adds the local codegen screen; v8 remains immutable because round33 cites it.
  The registry loader verified all 18 entries and evidence digests.
- Next: build a timed generic-C contract around these exact parent/candidate
  compiler decisions, with class-specific full-array oracles, per-kernel
  1x/2x/4x scaling, warmup, and balanced order. Do not dispatch until that
  contract is locally validated and a fresh worker1 preflight passes. Keep
  worker2 idle until storage is safely recovered. Use the hardware results to
  test runtime divider behavior, not to claim GCC can know runtime quotient
  classes. Maintain independent FP/reduction, fixed-m1 width, and s122 tracks.

# Checkpoint: DIV/REM consumer audit and round33 CHIA feedback (2026-12-06 20:37 UTC)

- Added a source-grounded GCC consumer audit at
  `hardware_review/characterization/divrem-gcc-cost-consumer-audit-20261207.{json,md}`.
  It confirms that the existing hook reaches native vector `TRUNC_DIV_EXPR` /
  `TRUNC_MOD_EXPR` only when the generic vector statement cost is 1, then uses
  `issue + likely-estimated-lane-capacity * element`. Scalar statements remain
  generically costed. The lane estimate is not runtime VL. No patch or compiler
  build was made.
- Preserved the CHIA round33 proposal and review under
  `hardware_review/characterization/chia-divrem-cost-consumer-round33/`.
  The model correctly used the new cost-consumer and divider evidence, but
  repeated element-cost 0→4 as a measurement retest rather than proposing a
  new structural/scalar-service model. It is retained as a retest plan only;
  it does not justify a coefficient promotion or hardware run. Proposal SHA
  `ee6d5eaec918e3f9d3ad1176c1c015e8ec60bbacdcc83ace976fd14413472604`; review
  SHA `e37006f728cdd871ded2beaceb9c8cbafa77766e4ec38264e9a256d0a203b541`.
- Registry v8 (`saturn-research-registry-v8.json`, SHA
  `cb640fa171fc5d101f269b1c00a315dd4a41ddaf5fba765b3d7f10452917c6f8`)
  records round33 as a reviewed duplicate retest with no model change. The
  project registry loader validated all 17 entries and their evidence hashes.
  Registry v7 remains immutable because round33 cites it.
- Measurement-fence review agrees that pinned Rocket/Saturn source has a FENCE
  interlock on vector backend busy, covering vector execution and memory
  in-flight paths. This supports drain-before-read at source level, beyond the
  CSR FENCE ordering rule, but does not bind that source to the accepted AGFI.
  Both 1x/2x/4x per-kernel scaling and independent simulator-cycle cross-check
  remain open. The independent s122 reviewer could not inspect evidence due
  the unavailable code-mode host; no new s122 conclusion is claimed.
- No hardware task was dispatched. The last formal worker receipts are the
  2026-12-06 20:18 UTC read-only checks; they are expired and cannot admit a
  future task. Worker2 had only 4.15 GB free at that check. Refresh formal
  preflight and confirm storage before planning a batch.
- Home remains critically full; no additional files were deleted. The old
  code-mode host still points to a missing NFS executable path. The independent
  review agents failed before shell execution; no worker or repository state
  was changed by them. Continue local compiler/source analysis; do not repeat
  subagent spawning until the host can be safely restored.
- Next high-information step: prepare a fixed-width DIV/REM quotient-class
  test matrix and map it through the existing GCC trace/codegen first. Hold
  operation, trip count, signedness, and dependency constant while varying
  quotient class; add a longer held-out trip count. Require per-kernel scaling
  and full-array correctness before hardware. In parallel, continue the fixed-
  m1 width/LMUL, FP/reduction decision-path, and s122 work from existing
  artifacts. Do not rerun N12 element-cost 0→4 as if round33 were new evidence.

# Checkpoint: divider and measurement source audit (2026-12-07)

## Resume checkpoint (2026-12-06 20:18 UTC)

- Recovered the interrupted local state without resetting or overwriting any
  branch: canonical worktree `/tmp/saturn-canonical`, branch
  `codex/saturn-cost-model-implementation`, HEAD
  `67093d3a5962b5941192f0073fa34d0ee89502af`. The existing research additions
  are still uncommitted; no compiler or hardware artifacts were rebuilt.
- CHIA round32 is now preserved at
  `hardware_review/characterization/chia-divrem-architecture-round32/`.
  Proposal SHA-256 is
  `1d3c6cdb2b6965a1f89be780ef07367b1541954e559525875fb6f4e22ed9cf78`;
  review SHA-256 is
  `2b58f0f91c5f93591467114fc7a5793d5d0d78ef38d176fd539bdfc5e23ce23f`.
  It is classified as a bounded measurement retest of the existing N12
  element-cost 0→4 candidate, not a new model improvement. Its
  `performance_direction=improve` is unsupported as a prediction; no target
  rerun was started.
- Divider source review: accepted pinned Rocket config enables scalar
  `divEarlyOut`; Saturn's vector iterative unit uses a 64-bit `MulDiv`,
  `divUnroll=1`, `divEarlyOut=false`, and serial per-element backpressure. The
  source-to-accepted-AGFI netlist binding is not proven. The existing N12
  “full-width” single-divide operands produce quotient 0 for every element;
  small-divisor operands produce a different quotient-work class. Therefore
  the observed contrast cannot be attributed to operand width alone. See
  `hardware_review/characterization/divrem-scalar-earlyout-architecture-20261207.md`
  and its machine-readable source audit.
- Measurement-boundary audit now establishes two important source-level facts:
  Rocket `cycle` counts the ungated target core clock except WFI/cease or
  counter inhibit; and the DIV/REM v2 `fence iorw,iorw` after each measured
  block stalls while Saturn's backend/FUs and vector-memory interfaces remain
  busy. Its result readback then precedes the stop `rdcycle`. This closes the
  source-level question of whether the v2 boundary can stop while vector work
  is still outstanding for the accepted recorded pins. It does **not** certify
  the synthesized AGFI match, per-kernel 1x/2x/4x scaling, or the independent
  FireSim-cycle cross-check. The current scale gate remains a separate scalar
  `counter_work` loop. Full audit:
  `hardware_review/characterization/measurement-cycle-completion-audit-20261206.md`
  and `.json` (JSON SHA-256
  `2eb7a2d6a35cc9bbb8cfb7619c007e4c90d9d2e3e38a3437d194a0eb1349a387`).
- The v5 research registry remains immutable. Registry v6
  (`saturn-research-registry-v6.json`, SHA-256
  `164f80d9afa840129dbf06869c683cbc8600b5553dd0ec72664d33dfa3278ba6`)
  adds the round32 retest and its limits for future CHIA context.
- A fresh read-only formal preflight was run sequentially for both workers at
  20:18 UTC using the exact hash-matched manager verifier package. Both report
  idle on accepted AGFI `agfi-012e92467d7d2149a` and the accepted driver.
  Worker1 has 33,243,164,672 bytes free; worker2 has 4,148,830,208 bytes free.
  The receipts expire after 300 seconds and do not authorize dispatch. Raw
  receipt hashes are `2304bb68…e8df9` (worker1) and `886d7ff7…7d7fd`
  (worker2); sanitized record:
  `hardware_review/characterization/worker-readonly-preflight-20261206t2018z.json`.
  No stage, image, reservation or workload task was created. Worker2 is below
  the image-staging storage margin and should remain unused until safely
  reclaimed.
- Storage check: home has 114 MiB available; targeted `.cache` and
  `.local/share` total only ~36 KiB, so clearing them would not meaningfully
  help. Scratch has ~13 GiB available. No session, authentication, database,
  research, or compiler artifact was deleted. The exact 210-file archive is
  already cleaned up; the separate 40-file archive remains pending the
  existing approval boundary.
- Delegation remains unavailable safely: the long-running old code-mode host
  points to an NFS `.nfs*` executable path, while a new extension directory
  contains a 62 MB host binary. Neither the live host nor session state was
  changed. Do not launch repeated agents through the same stale host.
- Next: build a controlled DIV/REM operand matrix that fixes width while
  varying quotient class/MSB gap, use per-kernel scaling and an observable
  completion boundary, and include longer held-out trip counts. In parallel,
  continue fixed-m1 width/LMUL source analysis, FP/reduction decision-path
  work, and the independent s122 correctness investigation. Refresh formal
  preflight immediately before any later task; use worker1 first and keep
  worker2 idle until its storage margin is restored.

## Follow-up correction and live recovery state (2026-12-06)

- Corrected the older DIV/REM operand-distribution prediction without erasing
  it. The N=12 fixture's “full-width” dividend and divisor share a top-bit
  position and yield quotient 0/1, which can trigger scalar Rocket's early-out;
  the small-divisor fixture has a larger normalized MSB gap and more quotient
  work. This predicts a *larger* scalar advantage for this exact full-width
  class and agrees with the exploratory ratios (element-cost=4/parent median
  about 0.11 full-width versus 0.35 small). The interpretation remains
  unconfirmed because worker and order are confounded, source is not bound to
  the AGFI, and per-kernel timing completion is not certified. A dated
  correction is appended to
  [`historical operand-width hypothesis`](hardware_review/int-divrem-operand-width-hypothesis-20261202.md).
- The next DIV/REM experiment should vary normalized MSB gap and quotient class
  directly, with width/signedness/dependency controlled. Do not repeat the N=12
  element-cost=4 contrast or infer a distribution-independent coefficient.
- Storage: home is still full (0 available). The already-approved 210-file
  session archive remains verified and its originals are absent. A second
  archive holds 40 additional completed subagent JSONL files at
  `/scratch/trazzaque/Corey/storage-backup/codex-completed-subagents-followup-2026-12-07/`;
  archive and manifest hashes are recorded in the active task notes, all
  members verify, and originals remain untouched pending approval. Do not
  delete them without the user's affirmative approval and a final inactive-file
  check. Scratch currently has about 16 GiB free; avoid large duplicate copies.
- No new worker preflight or dispatch was performed. Last known worker state is
  idle but stale for admission; run fresh formal preflight before any future
  dispatch. Accepted hardware artifacts remain untouched. The code-mode host
  executable remains unavailable; the measurement/divider auditors could not
  run, so continue local source/trace work rather than retrying the same broken
  spawn path.
- Immediate work: use the reviewed round26 outcome and exact N8/N16/N32
  evidence to reject the arbitrary cutoff unless a fixed-plus-recurring model
  is source-grounded. Continue source-grounded FP/reduction and width/LMUL
  analysis, preserve s122 as a separate correctness issue, and return to
  hardware only after fresh worker admission and measurement gates.
- The hash-bound CHIA registry is now implemented. Registry v1
  (`940dfae4a3ac9fd8ddf10bacb1c6540d175d2d33194c309be5a0d5e861f0266b`)
  records eight earlier mechanisms and verifies evidence
  file digests. The proposer can require a canonical mechanism key and novelty
  class, reject an existing key or exact parameter update labeled “new,” check
  curated aliases, require prior IDs for refinements/retests, and persist the
  registry hash and classification in proposal reasoning. Registry v1 is
  immutable because round26 cites it; v2
  (`1cf071ad78ea72da69533e1e2482890691fd17d8eec82e31efe60544592952ef`) adds the reviewed
  round26 entry. Tests cover tampered evidence, alias/key/numeric duplicates,
  justified revisits, and snapshot immutability.
- CHIA's existing saved runtime worked for one real proposal-only call using
  `gpt-6-sol` / high reasoning and the round26 evidence manifest
  (`64c02ce6387ab4331e2eee0e54d890c9d1c988e574b574785adcb186c55f1006`). It proposed conditional direct-strided entry cost 16
  for known trip counts `N<=16`, classified as a refinement related to the
  existing entry and short-trip request mechanisms. Proposal ID
  `saturn-proposal-20261206t190511z-cd397ff4`, SHA-256
  `95a170c045b8f2c7af0d2146129024d9e9c1a6fc2495d9cd5cc5b85dac3ee581`.
  Independent review disposition is
  `revise-before-implementation`: the local N8/N16/N32 codegen makes the
  proposed decision testable, but the step rule makes a fixed setup term vanish
  for `N>16`, has no target measurement for entry=16, and leaves adjacent
  trip-count/stream cases untested. No patch, build, or hardware run was made;
  this is not a completed optimization iteration. Exact proposal/review are in
  [`round26 registry feedback`](hardware_review/characterization/chia-registry-followup-round26/).
- The registry workflow and proposer integration passed 64 focused unit tests.
  The attempted measurement-audit subagent also failed before execution because
  its configured code-mode host executable is missing; no shared files or
  workers changed. Continue measurement/source review directly; do not retry
  that same broken agent host.

- 2026-12-07 source follow-up confirmed the sequencing behind round25: GCC
  makes the main-loop profitability decision before it analyzes an optional
  vector epilogue. The epilogue candidate is then costed separately against
  other epilogue candidates using residual iterations and its own outside
  costs; GCC does not re-run the main profitability check using one combined
  main+vector-epilogue+remaining-scalar strategy total. This is a plausible
  conservative gap, not yet a proven cost-model error. The s112 trip count is
  far above either threshold, so it does not demonstrate a changed decision.
  See [`round25 source follow-up`](hardware_review/characterization/round25-combined-epilogue-source-followup-20261207.md).

- Follow-up source audit on 2026-12-07 clarified two issues without touching
  hardware: the checked Rocket `cycle` CSR counts the ungated core clock except
  WFI/cease (including ordinary stalls), and the DIV/REM scale gate is a
  separate scalar loop rather than a per-kernel/vector scaling test. The DIV
  path in the pinned source is one 64-bit iterative divider with one
  subtract/compare step per cycle, `divUnroll=1`, no early-out, and per-element
  writeback backpressure. In the same tree, the scalar Rocket tile sets
  `divEarlyOut=true`, unlike the Saturn vector divider. This is a concrete
  hypothesis for the small/full-width DIV/REM timing difference, pending exact
  AGFI source binding and per-kernel timing certification. See [`measurement
  and divider source audit`](hardware_review/characterization/measurement-and-divide-source-audit-20261207.md).
- `int_stmt.md` now records this divider path and the explicit caveats. No
  coefficient was changed; the two-boot N12 performance evidence remains
  exploratory. Next work: prove/bind completion semantics and per-kernel scale
  before extending the DIV/REM boundary claims.

- Environment status at this checkpoint: Home remains full and scratch has
  approximately 22 GiB available. The exact 210 approved archived rollout
  originals are already absent; do not repeat that cleanup. Other deletion
  candidates have not been approved. Code-mode host executable is still absent
  at the configured path. No subagent ran, and no hardware task/preflight was
  started; worker admission remains stale. No hardware dispatch is authorized
  from these source-only findings.

## Prior checkpoint: round25 epilogue proposal source review (2026-12-06)

- Reviewed CHIA round25 (`saturn-proposal-20261206t180330z-2498c092`, proposal
  SHA-256 `0f824062e354529ff9af0596b7fd719ebed59eb674dbc503f1049a0ca09f3df2`)
  against the pinned GCC 1b306039 source snapshot and the portable-TSVC s112
  cost dump/assembly. The proposal identifies a plausible missing **combined
  strategy** cost for a main vector loop plus vector epilogue plus residual
  scalar tail. Its current wording incorrectly treats the dump's “Vector
  epilogue cost: 28” as the vector-epilogue loop's cost. GCC records scalar
  iteration-cost entries in the `vect_epilogue` location for that main-loop
  estimate. The vector epilogue has a separate `loop_vec_info`, is analyzed
  after the main-loop profitability check, and is compared separately. s112
  assembly has main e32,m1 code, a separate e32,mf2 epilogue loop, and a scalar
  fallback. This does **not** prove the current scalar-tail charge is wrong;
  it motivates an explicit main+epilogue+fallback accounting audit. Do not
  alter the width estimate or implement a “replace 28 with vector cost” patch
  until that strategy-level accounting is traced. Review:
  [`round25 source review`](hardware_review/characterization/chia-cross-mechanism-feedback-round25-20261206/proposal-review.json).
- The hash-bound round24 duplicate proposal/review, round25 evidence manifest,
  and round25 response are now staged for review. Round24 repeated the closed
  N12 DIV/REM element=4 experiment and claimed `improve` despite its
  worker/order confounds; it is rejected as duplicate. Round25 is a distinct,
  substantive structural hypothesis, but not yet implementation-ready. No
  compiler, worker, or accepted hardware artifact changed.
- Storage checkpoint: home reports 0 bytes available; scratch reports 22 GiB
  free. The approved 210-file completed-subagent archive has SHA-256
  `ead7e5d636b62ec167b2d90b8c6c035da1b89993b6a408c4e7e771a85b654c5a` and
  manifest SHA-256 `1d26dd36f6969daac6e0a67702d30a6dc2dcbbc2613a078050b7440937875cf7`.
  Its archived member list exactly matches the 210-line expected list; all 210
  approved originals are already absent. That authorization cannot recover
  more space. No other session/research data was deleted. Further cleanup
  requires an exact candidate manifest and approval. Avoid large Home writes.
- The code-mode host process remains but its configured executable path is
  missing; new subagent attempts fail immediately. Do not retry the same
  spawn mechanism until the host is safely restored. No worker dispatch was
  attempted; worker admission receipts are stale. Refresh both formal
  preflights before any task.
- Next: (1) make the round25 follow-up a source-grounded **combined strategy**
  question and only then consider a diagnostic cost trace; (2) continue the
  independent divider, measurement, FP/reduction, width/LMUL, and s122 tracks
  locally; (3) prepare a bounded next hardware experiment only after storage
  and fresh worker admission are resolved. Exact current uncommitted evidence
  must be validated and checkpointed before continuing.

# Checkpoint: portable-TSVC stock/Saturn full-TU screen (2026-12-06 17:15 UTC)

- Reused the current GCC 15.1 compiler and the archived original portable TSVC
  translation unit to compare Rocket-tuned stock against Saturn-tuned parent.
  Both roles vectorize 112/158 defined functions. Only `s1112`, `s112` and
  `s122` differ in the inspected per-function RVV mnemonic counts or
  `vsetvli` configurations. Aggregate `e32,mf2` configuration occurrences are
  5 stock versus 7 Saturn; all other configuration counts match. This does
  not imply the remaining scalar instructions/functions are byte-identical.
- The changed cost diagnostics are localized: s1112 thresholds 3→4, s112
  thresholds 2→4, and s122's main threshold 4→8; Saturn additionally
  vectorizes a s122 epilogue at threshold 4 using `RVVMF8QI`. s1112's changed
  remainder is dormant for LEN=32000 at VLEN256. s112's seven-element tail is
  live but the steady reverse-recurrence loop remains common. s122 is the
  clearest extra code path, but the prior fixed-argument Saturn target run
  failed its full-array oracle with eight mismatches, so do not time or promote
  it as a candidate. No QEMU or hardware run was made for this full-TU screen.
- Exact source/compiler/flag/output hashes and limits are recorded in the
  [`portable TSVC stock/Saturn screen`](hardware_review/characterization/portable-tsvc-stock-saturn-config-screen-20261206.json).
  This confirms the older s1112/s112 screening conclusion under the current
  compiler, while adding the s122 epilogue difference. It does not establish a
  new general performance opportunity. Next local screening should compare
  integrated/numerical profiles and retain kernels only when there is a
  distinct reachable code path plus local correctness; the existing s122
  target failure remains a separate correctness blocker.
- Read-only manager inspection at 17:10 UTC found the expected host-key
  fingerprint and no active FireSim/FireMarshal/rsync process. That did not
  establish either worker's lease, disk, or formal admission state. There is
  no current fresh worker preflight and no dispatch. Home has about 206 MiB
  free; scratch has about 23 GiB free. Keep outputs on scratch and do not
  remove unapproved session or research artifacts.

# Current checkpoint: segmented-store sensitivity and CHIA feedback audit (2026-12-06 16:54 UTC)

- CHIA round10 proposed aggregate NF2 segment-store accounting. The exact private GCC candidate was rebuilt cleanly after removing temporary debug logging. In the full original portable TSVC compile, 568 vector-store cost records were compared: only the two records at `tsvc.c:540` changed, from 2 units each to 1 each (aggregate 4 to 3), while both ordinary store bases remained charged. The complete assembly stayed byte-identical. A source-line debug trace established that s127 reaches this through an SLP node (`count=2`, `group_size=2`); the first non-SLP-only implementation missed it. The final test removed that gate and retains all other memory records.
- The final private candidate added GCC’s aligned-access predicate to satisfy the reviewed scope. The clean aligned-gate result is [`v2 local screen`](hardware_review/characterization/indexed-lowering-scope-20261206/segmented-group-cost-v1-local-screen-v2-20261206.json), SHA-256 `e6c13c5b…f9bbb6f5`; final review is [`round10 final review`](hardware_review/characterization/indexed-lowering-scope-20261206/proposal-review-20261206t161805z-34f721fc-final.json).

- A standalone ordinary-C wrapper for the original s127 inner assignments was screened at N=1,2,3,4,8,12,16,24,32,48,64. Candidate and parent assembly hashes match at every N; both vectorize at N=3..64, but only N=3 emits `vsseg2e32.v`; N=4..64 use other vector-store lowering. Neither vectorizes at N=1,2. No distinct executable exists, so no QEMU/hardware run is warranted. This falsifies the proposed s127 codegen-boundary prediction in the tested range, not the accuracy of every segment-service cost.
- Machine-readable result: [`segmented-group-cost-v1 local screen`](hardware_review/characterization/indexed-lowering-scope-20261206/segmented-group-cost-v1-local-screen-20261206.json), SHA-256 `12e2b740…d7fd27c`. Follow-up round10 review: [`review`](hardware_review/characterization/indexed-lowering-scope-20261206/proposal-review-20261206t161805z-34f721fc-followup.json), SHA-256 `7b2293a4…f61011`.
- CHIA round11 then repeated the already implemented direct-strided request=2 for known trip<=16 candidate (proposal `saturn-proposal-20261205t231845z-0b6f835a`), despite the supplied exact implementation and target feedback. It was rejected as duplicate; no build/run. Round12 drafted the already tested DIV/REM element coefficient 0→4 at N=12 and returned `parameters` in a noncanonical object form; its draft was preserved and rejected, not coerced. See [`round11 proposal/review`](hardware_review/characterization/indexed-lowering-scope-20261206/) and [`round12 rejected draft/review`](hardware_review/characterization/indexed-lowering-scope-20261206/). The next CHIA context must bind these exact rejected outcomes and forbid repeating shorttrip request=2, DIV/REM 0→4 at N12, and the s127 aggregate surcharge. We need substantive work on a genuinely untested mechanism (e.g. width/LMUL or reduction recurrence) with a specific codegen boundary.
- Canonical GCC baseline is `xgcc` SHA `f30b4f…e761c`, `cc1` SHA `08fc3e…cf88`; private final aligned-gate NF2 candidate `cc1` SHA `b336e46e…1534`. Its source/build remain scratch-only; shared GCC source/build and accepted hardware artifacts were untouched.
- Storage check: the approved scratch archive for 210 completed child rollouts passes `zstd -t`; its tar listing exactly matches the expected 210-member list (archive SHA `ead7e5d6…654c5a`). Those exact original paths are already absent, so this cleanup recovered no additional space. Home still has about 209 MiB free; 85 remaining rollout JSONLs occupy about 14 GiB. They were not modified because they are outside the previously approved exact deletion list. Scratch has about 22 GiB free. Do not let further session growth fill Home; keep research outputs on scratch and seek approval before removing additional histories.
- Hardware state remains unrefreshed/stale for dispatch; no worker preflight, image operation, or task was run during this checkpoint. Refresh formal read-only preflight before any new hardware task. No available candidate from this NF2 screen merits dispatch.
- Independent agents could not inspect code because the configured code-mode host is missing. They made no file or hardware changes. Continue direct local work; do not repeatedly retry unavailable agents.

## Prior checkpoint: CHIA entry=12 sensitivity screen and DIV/REM N=12 feedback (2026-12-06)

- CHIA round5 proposed an intermediate direct-strided entry coefficient of 12
  as a local sensitivity experiment, based on the two-boot N=12 DIV/REM result,
  the existing entry=8/16 compiler boundaries, and the GCC record audit. The
  proposal is preserved at
  [`saturn-proposal-20261206t153208z-d35441da.json`](hardware_review/characterization/saturn-proposal-20261206t153208z-d35441da.json)
  with hash-bound inputs in
  [`round5 evidence manifest`](hardware_review/characterization/chia-broader-mechanism-proposal-round5-20261206.json).
- Entry=12 compiler screening completed using the existing GCC build. The
  cost dump records one 12-unit prologue charge per direct-strided stream; an
  RMW loop retains separate load and store records. N=24 and N=32 RMW loops
  are scalar at entry=12; N=48 remains VLA vector code. Direct-store controls
  remain scalar. Entry=12 therefore moves the N=32 decision from entry=8
  while leaving N=48 vectorized. A freestanding full-array oracle passed under
  QEMU at VLEN256 for entry=0/8/12/16; it checks touched and untouched words
  and return values for all six kernels. This establishes compiler sensitivity
  and local correctness only, not target performance. The record is
  [`entry=12 local correctness`](hardware_review/characterization/direct-strided-entry12-local-correctness-20261206.json)
  and review is
  [`round5 review`](hardware_review/characterization/proposal-review-20261206t153208z-d35441da.json).
- Do not spend a dedicated hardware run on this same stride-176 family. Keep
  entry=12 unpromoted, and route the new evidence back into a cross-mechanism
  CHIA proposal covering arithmetic, reduction, width, or loop-control
  opportunities and held-out TSVC cases.
- Current worker state remains from the last read-only receipts: both idle,
  accepted AGFI/driver unchanged; worker1 about 33.2 GB free and worker2 about
  4.1 GB. Receipts are stale for dispatch and worker2 has inadequate margin
  for a large sync. No hardware task has been started in this checkpoint.
- Current home availability was last measured at about 1.1 GB free; scratch
  has about 31 GB. Avoid large home artifacts and monitor both filesystems.

## Prior checkpoint: DIV/REM N=12 two-boot result and generic-C order parser fix (2026-12-06 15:14 UTC)

- Completed the CHIA-selected element-cost=4 versus Saturn-parent N=12 DIV/REM
  comparison on two independent boots: worker1 ran parent-first; worker2 ran
  element4-first. Both runs used the same fixed manifest, bundle, and exact ten
  ELFs. All 80 rows per role passed the full-array correctness oracle and 1x/2x
  target counter-scale gate; both guests shut down cleanly and both workers
  passed idle postflight. The accepted AGFI, driver, bootbinary, and base rootfs
  stayed unchanged. Exact per-trial raw/control/diagnostic cycles, ELF/manifest
  hashes, image identities, boot order, and limitations are recorded in
  [`DIV/REM element4 N=12 two-boot result`](hardware_review/characterization/divrem-element4-n12-two-boot-20261206.json).
- In all 16 mode/kernel groups on both boots, element4's raw median was lower
  than the parent's. The per-group element4/parent ratio ranges are 0.102–0.537
  on each boot. This is exploratory evidence only: it is one boot per worker,
  worker and role order co-vary, target `rdcycle` completion semantics are not
  fully certified, and the exact pair contains no original-stock-GCC ELF. Do
  not promote the coefficient globally or claim a certified performance gain.
- Fixed a generic-C progress validator defect exposed by the successful second
  boot: it honored `role_order_by_sample` only for the direct-strided family,
  so it rejected the valid element4-first DIV/REM UART despite a clean guest
  completion. The parser now applies any manifest-declared sample order as an
  exact permutation, retaining the mandatory N24 order check. A focused test
  accepts both declared orders and rejects an inverted order. The 118-test
  generic-C lane suite passed before this checkpoint.
- Fresh formal receipts at 15:10 UTC showed both worker leases idle and the
  accepted AGFI/driver unchanged. Read-only manager process inspection at 15:14
  found no active FireSim task. Worker1 had about 33.2 GB free; worker2 about
  4.1 GB. Refresh formal preflight before any dispatch; avoid a large sync to
  worker2 while its storage margin is low. No new task is active.
- CHIA round2 proposed the existing numeric DIV/REM element-cost=4 profile
  only as a bounded N=12 test; the two-boot result now supplies the feedback.
  CHIA's first follow-up (round3) accurately acknowledged the measured result
  but repeated the same coefficient and described the next action as another
  N=12 evaluation. That is preserved as an intermediate proposal and reviewed
  out as a duplicate; its `performance_direction=improve` also overstates the
  evidence, which remains exploratory. The reviewed record is
  [`round3`](hardware_review/characterization/saturn-proposal-20261206t152148z-6de91437.json)
  and [`round3 review`](hardware_review/characterization/proposal-review-20261206t152148z-6de91437.json).
- With the rejection supplied back to CHIA alongside the N=12, entry16,
  s2102, reduction, and s31111 evidence, CHIA produced round4: a distinct
  structural direct-strided loop-context proposal. It is not implementation
  ready. Pinned GCC records each supported direct-strided load and store as a
  separate `vect_prologue` entry; an RMW loop therefore receives two entry
  records, while a store-only loop gets one. The current entry hook maps both
  records to the same parameter. Existing store-only controls are already
  scalar at parent/entry8/entry16, so routing them to parent cannot validate
  the claimed distinction. The review requires a precise shared classification,
  explicit per-stream versus per-loop accounting, and load-only/store-only/RMW
  cost traces before any patch, build, or hardware test. See
  [`round4 proposal`](hardware_review/characterization/saturn-proposal-20261206t152444z-ab435fcc.json)
  and [`round4 review`](hardware_review/characterization/proposal-review-20261206t152444z-ab435fcc.json).
- Current next work: keep DIV/REM N=12 closed; continue local GCC screening on
  arithmetic, FP/vector width, reduction, loop-control and memory, but do not
  let direct-strided entry tuning dominate. Use worker1 (last formal receipt:
  idle, about 33.2 GB free) for a short, correctness-ready batch if its fresh
  admission passes. Worker2 was idle at its latest receipt but had about 4.1 GB
  free; avoid a large full-tree sync there. Both formal preflights were created
  at 15:10 UTC and must be refreshed before any task. The manager read at 15:14
  found no active FireSim task.
- The full two-boot N=12 report is 72 KB, so a separate 39 KB, per-group CHIA
  summary was generated for the proposer size limit. Both are sanitized; raw
  UART, manager receipts, and complete archives remain on scratch. The
  hash-bound round3 and round4 evidence manifests are
  [`round3 manifest`](hardware_review/characterization/chia-cross-mechanism-feedback-round3-20261206.json)
  and [`round4 manifest`](hardware_review/characterization/chia-cross-mechanism-feedback-round4-20261206.json).

## Prior checkpoint: original portable TSVC s122 target result (2026-12-06 13:45 UTC)

## Follow-up checkpoint: DIV/REM element-cost N=12 target sample001 (2026-12-06 14:48 UTC)

- The CHIA-selected element-cost=4 candidate completed one matched parent
  (element=0) versus element4 sample on worker1. Both full-array oracles,
  pre/post checksums, and target counter-scale gates passed; all 80 timing rows
  per role validated, UART showed clean shutdown, and worker1 postflight was
  idle. The accepted AGFI/driver/bootbinary and base rootfs were unchanged.
  The only image build was the reviewed leaf-only locked-rootfs overlay: the
  plan-only graph had one `makeImage` target, no task dependencies, and base
  rootfs as input-only. The complete sanitized row record is
  [`DIV/REM element4 N=12 worker1 sample001`](hardware_review/characterization/divrem-element4-n12-worker1-sample001-20261206.json).
- In this single boot, raw median target cycles per 512-call sample favored
  element4 in all 16 mode/kernel groups: candidate/parent ratios ranged
  0.102–0.537 (46–90% lower raw cycles). The role changed from vector DIV/REM
  to scalar DIV/REM under element cost=4. The largest within-role trial ranges
  include outliers; raw values and control-subtracted diagnostics are retained
  individually. Treat this strictly as exploratory evidence: the role order
  was fixed parent-first, only one boot was measured, and target `rdcycle`
  semantics are not fully certified. This pair has no separate stock-GCC ELF
  and does not justify promoting a global coefficient.
- Raw manager/UART/guest evidence is private under
  `/scratch/trazzaque/Corey/divrem-element4-n12-worker1-sample001-20261206/`
  with archive SHA-256
  `910486321622aa6b552ae81897db50b1d9ad1fdb5cbd9df5c474583f4c456b54`.
  Sanitized result JSON SHA-256 is
  `02b716f05ae6d1d02048a477e36b9b58bec5902e77856aa047ac4862e5157011`.
- The generic-C source-status check on worker2 exposed one exact unretained
  descriptor, `saturn-generic-c-332087bc2647b9585a30125f`. Its stage plan and
  receipts bind it to DIV/REM element3 N=12 worker2 sample002; the captured
  UART shows an S10mdev illegal-instruction kernel panic at guest uptime
  1.033294 s, before runner entry, despite FireSim's simulation process
  exiting with status 0. No benchmark ran. The exact consumed ID and the
  successful current sample001 descriptor are now added to source-status
  retention with tests; this permits audit only, not stage reuse. Worker2 had
  no FireSim process/screen and about 6.34 GB free during read-only inspection.
- A fresh worker1 postflight passed with about 33.24 GB free. Worker2's
  attempted read-only formal preflight was stopped by the exact stale source
  status above; no worker operation or task was started there.
- Next: checkpoint/push the hardware result and exact source-status fixes,
  refresh worker preflight, then run one reversed-order N=12 sample (element4
  first) on a safely admitted worker. Continue independent GCC/TSVC screening
  and send CHIA the actual N=12 target outcome with the one-boot/order limits;
  request a falsifiable follow-up rather than coefficient promotion.

## Follow-up checkpoint: CHIA DIV/REM boundary candidate prepared (2026-12-06 14:15 UTC)

- A hash-bound CHIA cross-mechanism call first repeated the existing short-trip
  `request-cost=2 through N=16` branch. That proposal was rejected as a
  duplicate, with its failure to use the new arithmetic/reduction feedback
  recorded. The second CHIA response did incorporate the rejection and those
  results; it selected the existing DIV/REM element-cost=4 profile for a
  bounded N=12 evaluation, with performance direction correctly marked
  unknown. Proposal and review records are
  [`round 1`](hardware_review/characterization/saturn-proposal-20261206t141037z-05d4a9ba.json),
  [`round 1 review`](hardware_review/characterization/proposal-review-20261206t141037z-05d4a9ba.json),
  [`round 2`](hardware_review/characterization/saturn-proposal-20261206t141213z-1467522c.json),
  and [`round 2 review`](hardware_review/characterization/proposal-review-20261206t141213z-1467522c.json).
- Built only the missing timed element4 executable with the existing GCC/cc1
  and timed wrapper; no compiler rebuild occurred. The exact parent and
  candidate passed all N=12 functional checks under QEMU. QEMU scale counters
  decreased with doubled work in both roles, so each emitted zero timing rows;
  those numbers are not performance evidence. The parent/candidate ELFs are
  `0c25d0ad…d96e331f` and `80495366…69629aa3c`. The bundle verifies against the
  fixed adapter contract; source and output hashes are recorded in
  [`element4 N12 local validation`](hardware_review/characterization/divrem-element4-n12-local-validation-20261206.json).
- Added exact workload ID `integer-divrem-element4-n12-v1`, balanced
  parent-first/candidate-first sample order, and the existing strict N12
  correctness/result-readback/counter-scale parser. Only this ID was added to
  the leaf-only locked-rootfs overlay set so guest construction cannot inherit
  base trigger/compiler work. Focused validation and the full generic-C lane
  passed **118 tests**; exact tar bundle SHA-256 is
  `a8b33f05…d82573c` and manifest SHA-256 is
  `ac6fb61b…031389fa`.
- No manager intake, stage generation, guest/image construction, or task
  dispatch has occurred for this candidate. The last worker preflights from
  13:59 UTC are expired; both workers were idle then, with worker1 about
  35.4 GB and worker2 about 6.34 GB free. Obtain a new formal preflight after
  this code is pushed. Prefer worker1 for the bounded experiment; do not use
  worker2's tighter storage for a large sync unless needed.
- The standalone s31111 bypass check remains a negative reachability result:
  both tested bypass ELFs equal the stock ELF, so no hardware run was made.
  See [`standalone bypass reach`](hardware_review/characterization/tsvc-s31111-bypass-local-reach-20261206.json).
- The existing code-mode subagent host is still missing. A focused resumed
  GCC loop-cost review returned the already established finding that
  selected-VL/rgroup control is charged while steady-state backedges are
  omitted symmetrically; it does not justify a blanket vector-backedge cost.
  New subagent creation failed to persist, so no new hardware ownership was
  delegated. Root remains the sole worker coordinator.
- Next: commit/push the exact candidate contract and proposer records; refresh
  worker1 admission and stage only through the leaf-only locked-rootfs path.
  Dispatch one balanced pair only if formal preflight, source pins, image,
  bootbinary, and no-op/protected-artifact gates pass. Then send actual per-mode
  N12 rows or a correctness-only counter-gate result back to CHIA. In parallel,
  continue local original-portable TSVC codegen screening across arithmetic,
  reductions, memory, VLS/VLA, and vector width; retain s122 correctness and
  the separate boot-panic/TraceRV investigation without treating either as a
  prerequisite for all cost-model work.

## Follow-up checkpoint: standalone reduction-bypass reachability (2026-12-06)

- The full-TU screen shows the profitability bypass changes the s31111 `test`
  helper's vector lowering from the stock/Saturn e32,mf2/VL2 sequence to an
  e32,m1/VL4 reduction sequence. I tested whether that result carries into
  the existing standalone s31111 extraction, first with
  `-fvect-cost-model=unlimited`, then with the full-TU bypass flags including
  `--param=vect-max-version-for-alias-checks=1000`.
- Both standalone bypass ELFs are byte-identical to the already validated
  standalone stock ELF (`5c5ddaa0…e687f40a`); the object, vectorizer report,
  and assembly are also identical. No redundant QEMU or hardware run was made.
  This is a compiler-context/reachability limitation of the extraction, not
  evidence against the full-TU lowering or its performance. Any follow-up must
  preserve the original helper and call context and produce distinct code
  before correctness or hardware admission.
- The hash-bound result and exact flags are in
  [`s31111 standalone bypass reachability`](hardware_review/characterization/tsvc-s31111-bypass-local-reach-20261206.json).
- The completed isolated GCC loop-cost follow-up confirms existing review:
  fully-with-length vector costing already includes selected-VL/rgroup
  controls, whereas steady-state scalar/vector loop backedges are omitted
  symmetrically. The prior s2102 scalar-IV result does not justify adding a
  blanket vector-backedge cost. Treat a path-specific fixed entry term as a
  hypothesis to test against N24/N48, not as a coefficient recommendation.
- Worker state was read-only checked this session: both were idle at the last
  formal preflight, but those 300-second receipts are expired. Worker1 had
  about 35.4 GB free and worker2 about 6.34 GB. No worker task/image operation
  was started. Refresh admission before any future dispatch.

- The full fixed s122 standalone batch completed on worker1 using the accepted
  Saturn image/driver and the locked-rootfs overlay builder. The plan-only
  FireMarshal graph had a single named workload image target, no task
  dependencies, and the accepted rootfs as input only. The base rootfs and
  bootbinary hashes stayed unchanged. Image verification, guarded infrasetup,
  guarded runworkload, and read-only idle postflight all passed.
- The runner actually entered the guest, passed the VLEN-256 probe, and
  executed all three roles. Scalar-only and stock Rocket-tuned GCC passed the
  full-array oracle. Saturn-tuned GCC completed its kernel but failed the
  oracle with 8 mismatches (`actual_fnv=b09d0d05b7b159e9`, expected
  `b0d10c9641df0f09`); the collection correctly exited nonzero. Do not use
  Saturn's raw cycle count and do not call this a performance improvement.
  Exact role ELF hashes, return codes, image/task identities, and raw-evidence
  archive hash are in
  [`s122 sample 002 hardware result`](hardware_review/tsvc-rvv-pilot/original-portable-s122-hardware-sample002-20261206.json).
- Scalar and stock reported 4,816,604 and 550,313 target `rdcycle` counts;
  those are exploratory raw observations only. No independent-boot repeat,
  counter-scaling control, or cycle-semantics certification was part of this
  contract. The successful stock role is not a certified performance sample.
- Stock and Saturn both auto-vectorized the reverse-indexed gather kernel.
  Reviewing the actual executed path shows that LEN=32000 is divisible by the
  e32,m1 VLMAX=8 at VLEN=256, so both builds bypass their e32,mf2 remainder
  blocks. The executed RVV sequence in the main loop matches: `vsetvli
  e32,m1`, two `vl1re32.v`, `vrgather.vv`, `vfadd.vv`, and `vs1r.v`. Their
  scalar register allocation and surrounding control flow differ. Thus the
  previously noted stock/Saturn remainder unroll difference cannot explain
  this sample. The first failure has no per-element mismatch index and does
  not localize a fault. Local QEMU full-array checks had passed all three
  ELFs, so this is a target correctness discrepancy, not yet an identified
  compiler or hardware cause. No retry was launched.
- Raw UART, per-role outputs/status, stage/image/task receipts, and postflight
  were copied to private scratch and verified against the manager archive SHA
  recorded in the result JSON. They remain outside Git. The incomplete earlier
  `1328Z` stage and its empty receipt artifact are preserved and were not
  reused.
- Current read-only worker state: worker1 idle with about 35.4 GB free;
  worker2 idle with about 6.34 GB free. Do not send the large image sync to
  worker2 until its storage situation is addressed. No active task is known.
- CHIA round23's repeated direct-strided entry surcharge remains rejected as
  duplicate and is committed with the previous checkpoint. Next research
  actions: (1) inspect s122 source, local cost trace, and emitted remainder
  blocks to form a bounded, falsifiable correctness hypothesis without another
  hardware run yet; (2) continue local TSVC compiler screening for a distinct
  memory/arithmetic/reduction decision; (3) admit the next target batch only
  after its scalar, stock, and Saturn oracles pass locally and include guest
  progress plus full-array validation; (4) keep cycle values exploratory until
  scaling and independent-boot controls pass.

## Current checkpoint: CHIA evidence review and worker1 source-status repair (2026-12-06 13:10 UTC)

- CHIA round23 reconsidered direct-strided loop setup after receiving the
  completed s2102 scalar-IV sample, prior entry-cost sensitivity, reduction,
  DIV/REM and cross-mechanism evidence. It proposed adding a one-time
  direct-strided setup charge. Review rejects this as a new mechanism for now:
  direct-strided entry surcharges were already explored, and the proposal does
  not identify an uncharged vector setup operation in the current cost trace.
  The cited s2102 result is one fixed-order boot and is not a confirmation.
  See [`round23 CHIA proposal`](hardware_review/characterization/chia-loop-control-balanced-20261206/saturn-proposal-20261206t130347z-1e9c3a1d.json)
  and [`round23 review`](hardware_review/characterization/chia-loop-control-balanced-20261206/proposal-review-round23.json).
- Worker1's fresh read-only source check found pinned root, Saturn, Rocket-chip,
  and FireSim HEADs match. FireSim has 30 generated workload descriptors
  (60 exact descriptor/README paths); only
  `saturn-generic-c-3cca39e4e3c89616af55504b` was absent from canonical exact
  retention. Its preserved s2102 scalar-IV sample001 receipts show successful
  image construction, run return code 0, accepted AGFI/driver, full-array
  validation and idle postflight. I added only this exact ID to the
  source-status retention list and a test rejecting adjacent IDs or extra
  files. This retention admits source audit only; it does not authorize a
  retry or task dispatch. The other four FireSim source roots were clean. The
  apparent SDK HEAD miss was from checking the wrong relative path; the pinned
  F2 SDK is `sims/firesim/platforms/f2/aws-fpga-firesim-f2`, not
  `tools/FireSim`.
- The focused source-status test and full generic-C lane suite pass: **117
  tests**. The source-status change has not yet been copied into the manager's
  isolated verifier, so worker1 still has no fresh passing preflight. Worker2's
  last preflight passed at 13:04:59 UTC with 6.34 GB free but is time-limited
  and expired; no hardware tasks are active. No stage or dispatch occurred.
- Home has 1.2 GB free after clearing only the disposable user cache and cached
  VSIX files. The verified 210-session archive remains intact on scratch; all
  210 originals listed in its manifest were already absent. The main Codex
  history/state was preserved. Child-agent execution remains unavailable due
  to the missing versioned VS Code ChatGPT host executable; the old host
  process still has the removed executable mapped. Do not alter extensions or
  create compatibility symlinks without a reviewed fix.
- Next: validate the complete local diff, commit/push the exact retention fix
  and CHIA review, then refresh the isolated manager verifier and run a new
  read-only preflight for both workers. Hardware execution remains deferred
  until the preflight passes and there is a distinct correctness-ready
  experiment; continue local TSVC/compiler analysis and broaden CHIA evidence
  beyond direct-strided setup meanwhile.

## Current checkpoint: balanced loop-control ablation and QEMU validation (2026-12-06 10:40 UTC)

- Recovered the completed private GCC build in `saturn-vector-control-cost-20261206`; the isolated `make -j12 all-gcc` passed. Its source/build copy leaves the canonical compiler and prior build untouched. The experimental patch SHA-256 is `69d3ff9389ce791e7824d642bdb9beb049ba849697fa1cd3368f77e1188b9ab1`; built `cc1` SHA-256 is `32aeabc76c700b61556d38a3b489655d287a74cc4a848e91146d4df4ef253355`. Three controls default to 0: scalar source-IV, scalar backedge, and vector backedge.
- GCC source grounds the accounting asymmetry: `tree-vect-loop.cc:4707-4726` takes scalar iteration cost from ordinary scalar-body records, then applies an explicit target adjustment; recurring branch charges nearby are for prologue/epilogue. The scalar-IV adjustment previously present in `riscv-vector-costs.cc` excluded branch costs. Saturn's `cond_taken_branch_cost` is 3 GCC cost units (`riscv.cc:441`), not a cycle measurement. Existing active-length costing was left unchanged.
- An eight-way, matched full-TU portable TSVC compile separated all terms and combinations. Out of 157 defined functions, only `s2102` changed machine code. `s2102` stayed scalar with no adjustment; scalar-IV alone and scalar-backedge alone each changed it to the same `vsetvli`/`vsse32.v` loop; vector-backedge alone added 3 to the vector body and changed no function. The all-three treatment charged scalar cost 5 and vector body cost 12 on the selected candidate record, and emitted the same `s2102` body as either scalar-only adjustment. Exact per-function hashes, object hashes and cost records are in [`local ablation`](hardware_review/characterization/chia-loop-control-balanced-20261206/local-ablation.json), [`function hash summary`](hardware_review/characterization/chia-loop-control-balanced-20261206/full-tu-function-hash-summary.json), and [`compact delta`](hardware_review/characterization/chia-loop-control-balanced-20261206/full-tu-delta-summary.json). The isolated source patch is included beside the result.
- Built the standalone original-s2102 scalar baseline and all-controls candidate with the same source/flags/runtime libraries. Both passed the complete 256x256 identity oracle under QEMU 8.2.2: checksum `acd96c78c2c8fb25`, zero mismatches, exit 0. Candidate and baseline ELF hashes and source provenance are in [`QEMU correctness receipt`](hardware_review/characterization/chia-loop-control-balanced-20261206/local-qemu-correctness.json). QEMU cycle output was discarded; this is correctness only. Assembly audit confirms baseline `sw` loop versus candidate `vsetvli` + direct `vsse32.v` with a 1024-byte stride.
- CHIA round 16 proposed the balanced scalar-IV/scalar-backedge/vector-backedge treatment after the compiler-only ablation. Round 17 incorporated the QEMU correctness result but repeated the same structural hypothesis; treat it as a refinement, not a second mechanism. Proposal records and coordinator reviews are under [`loop-control CHIA evidence`](hardware_review/characterization/chia-loop-control-balanced-20261206/). Both leave performance unknown and the target lifecycle unvalidated.
- The old s2102 target measurements are from a different request-cost treatment and cannot be attributed to this candidate. Both workers' latest known postflight after the N12 attempt was idle; no new read-only preflight has been run and those receipts do not admit a task. The N12 pair failed in S10mdev before workload dispatch on both workers. Do not retry that stage or claim a target improvement.
- Next: keep the three-term candidate experimental and default-off; extend local cost/codegen screening to other direct-strided fully-with-length loops and load/indexed/contiguous negative controls. If fresh worker admission and the existing generic-C guarded path are usable, prepare one exact all-controls vs parent pair only after source/ELF provenance and correctness are bound. If boot admission remains unreliable, continue the other arithmetic/reduction/VLA/TSVC tracks. No integration into the default model or target dispatch has occurred.

## Current checkpoint: DIV/REM element-cost contract ready for admission (2026-12-06 08:56 UTC)

- Round13 CHIA now proposes `riscv-saturn-int-div-element-cost=3` against 0
  for four N=12 kernels. The local trace predicts VLA for u32 single and
  independent-pair DIV, scalar code for the dependent u32 DIV chain and u64
  REM. Review retains it as a bounded candidate, but corrects CHIA's
  `performance_direction=improve` to **unknown**: the target DIV microbench is
  exploratory and does not time these compiler-generated N12 loops. The u64
  case is a cross-width control, not held-out validation. See
  [`round13 review`](hardware_review/characterization/chia-tie-falsification-20261206/proposal-review-round13.json).
- Built a cycle-capable N12 parent/element3 pair with the existing
  `timed_bench_v2.c`, reusing the already-built xgcc/cc1 and exact `fence
  iorw,iorw` plus result-readback protocol. Parent ELF
  `0c25d0ad…d96e331f`; element3 ELF `7950de28…fbe404d`. Their code shapes
  match the local coefficient grid. Both pass functional checks under QEMU,
  but its counter gate fails in both (the reported cycles decrease when
  work doubles), so it emits zero timing rows. QEMU is not performance
  evidence. The hash-bound record is
  [`timed ELF validation`](hardware_review/characterization/divrem-element3-timed-compiler-validation-20261206.json); raw QEMU output and binaries remain under scratch.
- No hardware build, stage, reservation or dispatch occurred for this pair.
  The prior worker preflight from 08:24Z is expired. A bounded SSH process scan
  at 08:46:34Z showed no active FireSim/FireMarshal/rsync command; obtain a
  new formal per-worker preflight immediately before any later stage. Use
  worker1 first if the exact new contract is admitted; worker2 last reported
  only ~8.5 GB free and is vulnerable to the generic lane's large sync.
- Added the fixed `integer-divrem-element3-n12-v1` contract and exact private
  bundle; local `verify_bundle()` passed with two members, parent and element3
  hashes matching the timed build. The contract reuses the DIV/REM v2 parser
  and counter/readback gate; fixed sample 1 is parent-first and sample 2 is
  element3-first. One focused parser/order test passed. This is not the old
  N8/N256 workload and cannot be staged through its ID or descriptor.
- The complete generic-C lane suite now passes **114 tests**. The bundle tar
  is `/scratch/trazzaque/Corey/divrem-element3-n12-bundle-20261206.tar`
  (SHA-256 `4677a0bac96ece6be9d42ae3a393737e3428d08002b17a45a06d95a11a07a38d`);
  it contains only the exact manifest and two ELFs. Contract/manifest SHA-256
  is `bee17558d8321d9901596a7275401e3e333b86c674b247e64fcaff82aad7992c`.
- Fresh formal read-only preflight through the existing isolated manager
  verifier passed both workers at 08:55 UTC. Worker1 was idle with
  42,002,178,048 bytes free; worker2 was idle with 8,537,550,848 bytes free.
  Lock hashes remain worker1 `53de3b6e…83f8b8` and worker2
  `cf02c794…1ad0`. Receipt hashes are worker1
  `0bfb46d5…126242` and worker2 `24444223…fb181f`; both expire at 09:00 UTC.
  They do not admit the new workload or authorize any task by themselves.
- Next: refresh manager source/verifier admission from this exact canonical
  package, obtain fresh worker preflight, then construct only a new named
  workload guest through the already-reviewed generic-C path. Stop if the
  build graph requests protected/base/trigger work. If admitted, run sample 1
  on worker1 and sample 2 on an independently fresh worker/boot only after the
  first task leaves shared FireMarshal state idle; require correctness, scale,
  role-order and clean-shutdown gates. No performance claim until both
  samples have valid target timing and comparable rows.
- Agent requests remain blocked by the missing configured code-mode host;
  the previous attempts did not inspect files or alter worker state. Continue
  the focused local analysis without repeated spawn attempts.

## Previous checkpoint: round11 reduction proposal audit and worker refresh (2026-12-06 08:25 UTC)

- Recovered the interrupted round11 CHIA proposal and checked it against the
  already completed reduction-extraction experiment. It proposes a +1 charge
  to the same non-SLP `vec_to_scalar` loop-vectorizer cost record previously
  tested at +4. That larger adjustment changed the N8 cost trace but did not
  change N8/N16/N256 generated assembly or ELF bytes; the standard-flags RVV
  reduction remained. The separate BB-SLP hook was not reached on the
  normal-flags controlling path. Round11 therefore repeats a falsified
  code-generation prediction and is rejected before implementation. The
  proposal also omitted the directly relevant falsification record from its
  evidence set. See
  [`round11 review`](hardware_review/characterization/chia-tie-falsification-20261206/proposal-review-round11.json)
  and the earlier
  [`reduction local validation`](hardware_review/characterization/chia-reduction-extract-20261206/local-validation.json).
- Two requested independent audits (cycle-boundary review and TSVC kernel
  selection) could not start because the configured `codex-code-mode-host`
  executable is missing. They did not inspect files or hardware. Continue
  locally rather than retrying the same unavailable agent host.
- Refreshed formal, read-only preflight through the exact isolated verifier at
  08:24 UTC. Worker1 and worker2 both report idle with the accepted AGFI,
  driver, shell and SDK. Worker1 has 42,002,206,720 bytes free; worker2 has
  8,537,600,000 bytes free. The receipts expire after 300 seconds and authorize
  no staging or dispatch. No worker mutation or hardware task occurred.
  Sanitized receipt digests: worker1
  `c8d41938e5889fb8075db38cc304dcd45f564f2b1f29b69c4c8265cb30dd1eb3`,
  worker2 `28752d026dab34d3fb9ad07fedc18b7c88302cace268a314293e944168679666`.
- Next: send the complete, hash-bound reduction falsification into the next
  CHIA proposal packet and require a new GCC cost consumer or an independent
  mechanism. Continue a distinct local TSVC/compiler screen while the worker
  receipts expire; do not spend hardware cycles on another extraction-only
  coefficient sensitivity. Preserve existing reduction controls and do not
  infer target performance from the earlier QEMU/codegen experiment.

## Previous checkpoint: round9 generic VLA scalar-IV screen (2026-12-06)

- Recovered the local compiler screen from the interrupted session. The first
  attempt used a stale `xgcc` driver and was invalid; after rebuilding only the
  driver against the already-built `cc1`, the new option appeared in
  `--help=params` and parent, direct-store-restricted, and generic-VLA roles
  all compiled with the same driver/cc1 pair. The original failed attempt is
  preserved under scratch and is not treated as evidence.
- Round9's broadened fully-with-length source-IV charge passed the local
  double-count audit: every charged record had a relevant IV update and no
  matching statement in `scalar_costs`. It produced 103 unique charged
  function/update records across 97 functions, compared with eight records in
  eight functions for the direct-store-only control. Despite that wider cost
  adjustment, the generic-VLA and restricted-control objects are byte-identical
  (`8ee467b1…`); relative to the unchanged parent (`ba21fbd5…`), only `s2102`
  changed code bytes among 158 functions. Its inner clear changes from scalar
  `sw` to `vsetvli e8,mf4` plus `vsse32.v`; the separate `SELECT_VL` cost stays
  present. The broad candidate adds no new code-generation effect and will not
  be dispatched as a distinct hardware model.
- The exact standalone s2102 treatment ELF (`27d0b0c0…`) is byte-identical to
  the prior full-array QEMU-validated scalar-IV candidate (zero mismatches,
  FNV `acd96c78c2c8fb25`). This checkpoint inherits that correctness result;
  no new QEMU run or target timing was performed. The full-TU screen itself is
  compiler-only. Machine-readable details and hashes are in
  [`round9 local screen`](hardware_review/characterization/chia-tie-falsification-20261206/round9-local-vla-scalar-iv-compile-screen-20261206.json)
  and [`round9 follow-up review`](hardware_review/characterization/chia-tie-falsification-20261206/proposal-review-round9-followup.json).
- Current CHIA feedback call is in progress: it receives the round9 result,
  direct-strided boundary data, DIV/REM and reduction characterization, and
  existing portable-TSVC screening. It is explicitly asked to assess the prior
  prediction and propose a distinct reachable mechanism rather than repeat
  scalar-IV broadening. Proposal output is pending validation.
- Read-only admission passed both workers on 2026-12-06 at 08:07 UTC through
  the exact canonical verifier copied into isolated manager `/tmp`. Both
  reported idle with the accepted AGFI, driver, shell, and SDK; worker1 had
  42.0 GB free and worker2 8.54 GB. These 300-second receipts are expired and
  authorize no task. Manager scan showed no active FireSim/FireMarshal task.
  Sanitized receipt summary:
  [`worker preflight 08:07Z`](hardware_review/characterization/worker-readonly-preflight-20261206t0807z.json).
- Three independent subagent attempts remain unavailable because the local
  code-mode host is missing. The measurement and proposal reviews returned
  that blocker without inspecting or changing files. Main-agent analysis
  continued; no agent or coordinator touched hardware. Panic/TraceRV diagnosis
  remains a separate unresolved workstream and is not a prerequisite for
  compiler-local progress.
- Next: validate and preserve the new CHIA response; select a distinct
  compiler decision for local screening from the combined evidence. Do not
  promote a model or make performance claims from the round9 codegen result.

## Previous checkpoint: IV-only s2102 sensitivity and fresh worker admission (2026-12-06/07)

- The CHIA proposal runtime was recovered from the existing scratch environment
  (`chia-proposer-runtime-20261203`, Python 3.12/Ray); it was missed by the
  earlier hard-coded Python 3.10 check. A real `CodexLLM` proposal ran with
  model `gpt-6-sol`/high and a hash-pinned cross-mechanism evidence manifest.
  It proposed the scalar-IV structural cost already present in the
  direct-strided/full-length experimental hook. Review therefore defers it as
  duplicate for s2102, while retaining its untested broadening to all
  fully-with-length loops as a new scope hypothesis. The proposal correctly
  preserves the separate vector `SELECT_VL` charge and makes no performance
  claim. Do not count this as a new implemented or measured optimization. The
  sanitized CHIA response, manifest, and review are
  [`round8 proposal`](hardware_review/characterization/chia-tie-falsification-20261206/saturn-structural-proposals/saturn-proposal-20261206t073224z-d436d10b.json),
  [`evidence manifest`](hardware_review/characterization/chia-tie-falsification-20261206/followup-evidence-manifest-round8.json),
  and [`review`](hardware_review/characterization/chia-tie-falsification-20261206/proposal-review-round8.json).
- Next code-model experiment: screen a broadened generic scalar-IV charge
  locally across the full portable TSVC set, first proving for each changed
  loop that the relevant source-IV update is absent from GCC's scalar cost
  records. Keep the current direct-strided-only hook as an ablation; retain
  indexed, load-only, contiguous, reduction, and arithmetic controls. Only
  build/measure a distinct correctness-passing ELF after local scope and
  provenance checks.
- An audit of the CHIA scalar-control follow-up manifests found rounds 4 and 5
  each bind two evidence paths to hashes that differ from the current committed
  records. In particular, round 4 describes s111 as having no adjustment
  marker, while the corrected record shows four adjusted mode analyses with
  unchanged final code. Rounds 2, 3, 6, and 7 pass exact hash verification.
  The missing historical bytes are not present in Git, so rounds 4 and 5 are
  retained but excluded from verified evidence-conditioned iteration counts.
  No old manifest was rewritten. Details:
  [`round4_5_evidence_binding_audit-20261207.json`](hardware_review/characterization/chia-tie-falsification-20261206/round4_5_evidence_binding_audit-20261207.json).
- Followed the exact CHIA scalar-IV proposal with an isolated one-unit
  sensitivity check. The parent s2102 trace is vector-inside 9 versus scalar
  iteration 1 at assumed VF 8, so GCC rejects vectorization (9 >= 8). Charging
  only one relevant scalar source-IV update raises the scalar iteration to 2
  and its VF-scaled comparison to 16, selecting the vector candidate. The
  candidate emits `vsetvli`/`vsse32.v` for the inner clear; the parent uses
  scalar `sw` and pointer/backedge code. Its object and ELF are byte-identical
  to the earlier four-unit candidate, so the experiment proves the three-unit
  branch surcharge was unnecessary to cross this one boundary, but does not
  isolate a hardware effect between those coefficient settings. Source tracing
  identifies the vector body's separate `scalar_stmt=1` as GCC's decrementing-
  IV VLA active-length update (`SELECT_VL`/`MIN` per vector group; this dump
  explicitly contains `.SELECT_VL` and uses the returned length for the
  strided pointer step); the
  candidate's added scalar source-IV update is a distinct operation. The
  normal loop backedge branch costs remain absent on both sides. See
  [`scalar-iv-only-s2102-followup-20261207.json`](hardware_review/characterization/chia-tie-falsification-20261206/scalar-iv-only-s2102-followup-20261207.json).
- Full portable-TSVC object screening reports only `s2102` changed machine
  code among 158 defined text functions; seven adjusted functions are
  codegen-negative controls. The exact candidate ELF passed its existing
  standalone QEMU full-array oracle (FNV `acd96c78c2c8fb25`, zero mismatches).
  QEMU cycles are discarded. The follow-up recompile lacks its own invocation
  receipt, although it is byte-identical to the earlier provenance-bound
  candidate; retain that compiler-provenance limitation.
- Read-only manager admission was refreshed with an isolated verifier package
  whose `source_status.py` hash matches canonical commit `dc5a5ec1b`
  (`9d440267…a6ba999a`). The exact package SHA-256 is
  `a2bc719a…252a3bfe`. Both worker preflights passed at 2026-12-06 07:20 UTC
  and reported idle, no reservation after check, accepted AGFI/driver/SDK, and
  fresh 300-second receipts. Worker1 reported about 42.0 GB free; worker2
  about 8.54 GB. Receipt hashes: worker1 `ce5d62b8…70beb368`, worker2
  `e1a0f8c8…ae95db51`. These snapshots have expired; neither worker is
  currently certified available. No stage, image, or task was created.
- Next: broaden local compiler screens of the scalar-IV charge on distinct
  direct-strided stores and load/indexed negative controls; then decide whether
  a new parent/candidate target bundle is justified. Do not describe the
  existing short-trip single-boot result or this QEMU pass as confirmed
  performance. Preserve independent arithmetic, reduction, width, and
  measurement-methodology tracks.

## Previous checkpoint: short-trip source-status repair and TSVC screen audit (2026-12-06)

- The worker2 source-status mismatch was narrowed to one completed short-trip
  stage, `saturn-generic-c-192445009803306214fd17c0`. Its exact descriptor hash
  is `38b36a78193ee42d8b0196dbca05f2883efe7ff24eda310567924e9eba9f32d1`; the
  committed pilot record binds the 5-role bundle, all 45 rows per role, full
  array correctness, clean shutdown and idle postflight. The pilot is consumed
  and must not be rerun. A bounded remote status check found only its descriptor
  and README among the currently unretained generic-C paths. Replaying those
  exact status paths through the current strict validator rejects them without
  the ID and passes with the exact ID. The failure occurred in local
  source-status validation before SSH reached either worker; it was not a
  worker or accepted-platform mismatch. Added this exact consumed ID to the
  source-status-only list and the existing bounded retention test. This permits
  only its JSON/README paths and does not authorize stage reuse or dispatch.
- Current worker availability is not established by the old preflight receipts.
  No new image or task was created. Before future hardware use, refresh the
  isolated manager verifier from canonical, run fresh per-worker preflight with
  the exact stage allowlist, and independently confirm each lease is idle.
- A source-level audit of the full portable-TSVC scalar-control screen found
  the candidate adjustment is recorded at eight functions, but only `s2102`
  changes function code; `s111`, `s1111`, `s128`, `s171`, `s1232`, `s257`, and
  `s2101` are object-level negative controls. The earlier summary's different
  s116 hashes were not caused by the scalar-control treatment: direct
  disassembly of its matched parent/treatment objects shows identical s116
  instruction bytes, with differences only in annotation/relocation context.
  Treat the cost trace as candidate reach, not eight realized changes.
- The existing short-trip target pilot remains exploratory: five roles, nine
  kernels, correctness and clean shutdown passed, but there was no
  counter-scale gate, independent boot, or balanced role order; no performance
  claim is admitted. Its complete receipt and limitation record are in
  [`shorttrip-request-v1-worker2-sample001-20261206.json`](hardware_review/characterization/shorttrip-request-v1-worker2-sample001-20261206.json).
- The generic-C lane regression suite passes **113 tests** after the exact
  descriptor-retention addition. This is local adapter/source-status evidence,
  not fresh manager preflight. No hardware state changed.
- Continue local work while worker status is refreshed: design a per-kernel
  warm-up and 1x/2x/4x completion gate for target timing; do not reuse any
  consumed short-trip, s2102, or N=24 stage. Broaden TSVC codegen screens
  across arithmetic, reduction and width/LMUL mechanisms, and keep exploratory
  results separate from certified performance evidence.

## Previous checkpoint: N=12 DIV/REM codegen boundary and reduction harness QEMU check (2026-12-06 06:50 UTC)

- Rechecked the prior reduction-extraction correction. Round ten is recorded as
  a **direct Codex CLI response**, not a run of `saturn_structural_proposer.py`.
  Its conditional store-cost suggestion remains unimplemented because it did
  not identify the exact GCC cost record or prove a per-lane address charge.
  The same provenance distinction applies to the later direct Codex round-eleven
  response; neither should be counted among completed CHIA iterations.
- A new N=12 custom DIV/REM code-shape screen uses the existing DIV/REM element
  cost parameter at 0 and 4. Parent accepts all four loops and emits RVV
  (`vdivu.vv` for u32 single, independent-pair, and dependent-chain kernels;
  `vremu.vv` for u64 remainder). Element=4 rejects all four loop-vectorization
  candidates and emits scalar `divuw`/`remu`. The exact per-kernel selected
  modes, estimated factors, body/scalar costs, assembly descriptions, compiler
  source and binary hashes are recorded in
  [`divrem-n12-cost-shape-20261206.json`](hardware_review/characterization/divrem-n12-cost-shape-20261206.json).
  This is a local decision-sensitivity result, not evidence that scalar is
  faster on Saturn.
- Reused QEMU 8.2.2 to run both N=12 linked role ELFs against a separate
  scalar oracle. Every output across all four kernels matched. QEMU cycle text
  is excluded. The u64 case is a width-generalization screen, not held-out
  coefficient validation, because it uses the same DIV/REM parameter.
- Reused the packaged QEMU binary that was missed in the earlier local
  environment check. All four existing standalone four-element reduction
  helper ELFs (scalar, stock Rocket, Saturn parent, profitability-bypass
  diagnostic) pass the helper's full expected-sum check. Stock and Saturn
  parent are byte-identical; bypass is a diagnostic. Its output and ELF
  identities are in
  [`tsvc-test4-minimal-qemu-20261206.json`](hardware_review/characterization/tsvc-test4-minimal-qemu-20261206.json).
  No printed QEMU `rdcycle` value is performance evidence, and this helper is
  not a full standardized TSVC run.
- There was no GCC cost-model source change and no hardware operation. The
  manager's bounded process check at 06:48 UTC found no FireSim/FireMarshal
  task, but worker lock/preflight state remains **unknown**. Obtain fresh
  formal per-worker admission before any dispatch.
- The actual CHIA proposer runtime remains unavailable in this active shell
  (`python3.10` and `ray` are absent); two requested subagents also failed
  before shell startup because `codex-code-mode-host` is missing. Continue
  local research directly. Do not describe direct Codex responses as CHIA
  feedback iterations. A direct Codex round-eleven structural DIV/REM equation
  was reviewed against the existing local hook and rejected as implementation
  input until throughput-versus-dependence measurements justify its extra
  coefficients; see
  [`codex-round11-divrem-review-20261206.json`](hardware_review/characterization/codex-round11-divrem-review-20261206.json).
- The standalone four-element reduction helper's current QEMU result is
  recorded in
  [`tsvc-test4-minimal-qemu-20261206.json`](hardware_review/characterization/tsvc-test4-minimal-qemu-20261206.json).
  This validates its expected sum only; its QEMU cycle strings are excluded.
- Current storage snapshot: home has about 4.7 GiB free and scratch about
  65 GiB free. No cleanup or artifact relocation occurred in this checkpoint.
- Next: use this correctness-passing N=12 source/ELF pair as an exact,
  bounded hardware candidate only after fresh manager+worker preflight and
  explicit counter validity gates. In parallel, locally screen a distinct
  vector-width/LMUL or arithmetic kernel from the existing TSVC/compiler
  evidence; avoid re-running completed N=8 DIV/REM roles. Preserve all raw
  outputs and report failures and excluded roles.

## Current checkpoint: reduction path audit corrected and local sensitivity completed (2026-12-06 06:27 UTC)

- The matched N=8/16/256 loop-extraction +4 experiment remains a negative result:
  each base/candidate pair is byte-identical and all six ELFs pass the complete
  QEMU oracle. At N8 the loop profitability trace changes (extract 3→7,
  outside 8→12, threshold 6→8), but generated e32,m1 reduction code does not.
- A second scratch-only parameter was added to test only
  `bb_vec_info`/`vec_to_scalar`/`vect_body` records for unsigned-u32 PLUS. With
  standard flags, setting that BB-SLP parameter to 64 (loop charge fixed at 0)
  leaves the ELF byte-identical to baseline (`486c3656…ce33fe`). The standard
  vectorizer dump reports the loop vectorized; the BB-SLP-specific hook does
  not control this final decision.
- A separate diagnostic with `-fno-tree-loop-vectorize` does reach the BB-SLP
  hook. At BB-SLP surcharge 64, its extraction record is 67, vector cost 73,
  scalar cost 15, so that basic-block candidate is rejected and `loopdone`
  GIMPLE retains scalar sum code. This proves the instrumentation is reachable
  in that diagnostic path only. It neither calibrates 64 units nor explains
  normal-flags profitability.
- Avoid conflating the loop-vectorizer message “Loop contains only SLP stmts”
  with the separate basic-block SLP pass. Any claim that a later SLP fallback
  explains normal-flags code at a rejected loop cost still needs an exact
  matched dump/provenance demonstration. CHIA round nine's direction remains
  under-specified pending that mapping; no model change is accepted.
- Updated machine record and interpretation:
  [`local-validation.json`](hardware_review/characterization/chia-reduction-extract-20261206/local-validation.json)
  and [`README.md`](hardware_review/characterization/chia-reduction-extract-20261206/README.md).
  New matched normal-flags outputs and diagnostic dumps are private under
  `/scratch/trazzaque/Corey/reduction-extract-sensitivity-20261206/`.
- Sent the corrected path evidence to Codex CLI directly for a research response; this did not execute the CHIA structural proposer workflow. Round ten declined an implementation-ready reduction change, then offered a conditional direct-strided-store equation. It did not identify the GCC store
  record or prove that its hypothesized per-lane address term exists, so this
  is not ready to implement. The actual CHIA proposer runtime remains unavailable
  in the active environment (`python3.10` and `ray` are absent); proposal-runtime
  restoration remains separate work. Response/review and request/event hashes
  are retained in
  [`codex-round10-response-review.json`](hardware_review/characterization/chia-reduction-extract-20261206/codex-round10-response-review.json).
- No hardware task, stage, image, or accepted platform artifact was touched.
  Both workers remain **unknown** because there is no fresh formal source-bound
  preflight. No performance timing was collected for this reduction proposal.
- Subagent attempts again failed before shell startup: the configured
  `codex-code-mode-host` executable is unavailable. No agent changed files.
  Continue directly rather than repeatedly attempting delegation.
- Next: screen the existing portable TSVC compiler records for distinct
  arithmetic, width/LMUL, reduction, and memory decisions; choose a new
  correctness-ready candidate only when compiler/assembly differences are
  material. Preserve the round-eight rejection and send CHIA the corrected
  pass-path evidence before requesting a substantive follow-up.

## Current checkpoint: IV-only scalar-control sensitivity and cross-mechanism TSVC reach (2026-12-06 05:40 UTC)

- CHIA round 7 consumed the full-TU screen and recommended testing only the
  missing scalar source-IV update, omitting the branch term because the
  vector-side steady-state branch is not modeled symmetrically at the
  profitability comparison. The isolated `+1` IV-only profile was compiled
  with the same build-tree `cc1`: for s2102, scalar cost 1→2, assumed VF 8,
  vector body cost 9. It selects `vsetvli e8,mf4; vsse32.v`. Its ELF is
  byte-identical to the earlier `+4` treatment and passes that exact ELF's
  QEMU full-array oracle. This confirms compiler-threshold sensitivity, not
  Saturn performance or calibration of one GCC unit to one hardware cycle.
  See [`scalar-iv-only-followup-validation.json`](hardware_review/characterization/chia-tie-falsification-20261206/scalar-iv-only-followup-validation.json)
  and CHIA's round-seven proposal.
- The original portable TSVC full-translation-unit reach screen for the
  existing DIV/REM element parameter is complete. Raising only
  `riscv-saturn-int-div-element-cost` from 0 to 4 produces byte-identical
  objects and vector dumps equal after normalizing process-specific pointer
  IDs. This TU has no reachable vector DIV/REM decision affected by this
  parameter, so DIV/REM remains a custom-kernel calibration mechanism; this
  is a TSVC coverage limit, not evidence against the model. The exact source,
  compiler, flags, object and normalized dump identities are in
  [`tsvc-div-cost-reach-20261206.json`](hardware_review/characterization/tsvc-div-cost-reach-20261206.json).
- Round-7 CHIA protocol has been invoked for a distinct next mechanism, using
  the IV-only result plus existing DIV/REM and reduction evidence. The model
  call has not yet produced a final structured response. Do not attribute a
  proposed follow-up until it is returned, reviewed, and saved.
- Integrity audit found that the historical round-4 and round-5 evidence
  manifests reference earlier hashes of two shared scalar-control JSON files
  that have since been superseded. The manifests are retained as history, but
  those old byte snapshots are not present and must not be described as
  currently hash-valid. Round 2, 3, 6, and 7 references verify against the
  files currently present. Keep this limitation explicit; do not rewrite the
  old manifests to pretend their original inputs were unchanged.
- Agent delegation remains unavailable in the tool sessions: new requested
  source/measurement audits fail before shell execution because their
  configured code-mode host is missing. The main shell is functioning and
  local work continues. No worker operation, hardware task, image operation,
  or formal worker preflight occurred in this checkpoint. Treat worker
  availability as unknown until fresh source-bound preflight.
- Storage at this checkpoint: home has about 6.1 GB free; scratch has about
  66 GB free. Raw compiler outputs remain on scratch. No cleanup was done.
- Next: (1) finish CHIA round 8 and reject unsupported/repeated claims;
  (2) validate the proposal with exact local GCC records and a narrow compile
  screen; (3) expand portable TSVC screening around reductions/FP/width rather
  than a DIV-only parameter absent from the suite; (4) revisit manager and
  worker admission only when a distinct, correctness-ready batch is selected.

## Previous checkpoint: full portable-TSVC reach screen for scalar-control candidate (2026-12-06 04:38 UTC)

- Completed a compiler-local full-translation-unit comparison of original
  portable `tsvc.c`, parent versus the default-off
  `riscv-saturn-direct-strided-scalar-control=1` prototype. Exact source,
  `cc1`, flags, object, dump and code hashes are recorded in
  [`original-portable-tsvc-full-tu-scalar-control-screen.json`](hardware_review/characterization/chia-tie-falsification-20261206/original-portable-tsvc-full-tu-scalar-control-screen.json).
- The treatment records the 4-unit adjustment in 32 candidate analyses across
  eight TSVC functions: s111, s1111, s128, s171, s1232, s257, s2101, s2102.
  Across all 158 top-level text functions, only s2102's emitted bytes change;
  its inner clear moves from scalar `sw` to `vsetvli`/`vsse32.v`. The other
  seven sites have changed cost analysis but unchanged final function code.
  The vectorized-loop report count changes 116→117. This is useful codegen
  reach evidence, not timing, whole-suite correctness, or proof that four
  GCC cost units match Saturn behavior. The exact standalone s2102 pair has a
  separate QEMU full-array correctness record; the full TU was not linked or
  executed.
- This result sharpens the scalar-control hypothesis: the intervention has
  broad analysis reach but one observed emitted-code effect in this build. Do
  not promote it globally from this result. Next local work should add
  direct-strided load and indexed-store controls, inspect candidate-relative
  loop-control costs across a different loop shape, and compare the exact
  s2102 output against the existing request-split parent under a new matched
  target epoch if fresh platform admission permits.
- A new CHIA proposal should consume this full-TU reach result plus prior
  s2102/N24/s111 evidence, and must explain whether it retains, scopes, or
  revises the scalar-control representation. Existing round-six proposal
  remains prior history; it did not receive this new full-TU evidence.
- Two independent requested audits (FP/reduction source review and rdcycle
  methodology review) could not start because their tool sessions lack
  `/home/eecs/trazzaque/.vscode-server/extensions/openai.chatgpt-26.51123.91003-linux-x64/bin/linux-x86_64/codex-code-mode-host`.
  They made no file or worker changes. The primary shell is operational, so
  continue those reviews directly rather than treating the missing subagent
  host as a research blocker.
- Home has about 6.9 GB free and scratch about 66 GB free at this checkpoint.
  No hardware stage, image construction, reservation, or dispatch was done in
  this work. Historical worker receipts are expired; current worker state
  needs fresh formal preflight before any hardware task.

## Current checkpoint: CHIA's s2102 tie follow-up corrected, control-cost hypothesis open (2026-12-06 03:30 UTC)

- The isolated GCC 15.1 screen falsified the prior exact-tie premise for
  s2102. The complete cost dump is vector body 9 versus scalar body 1 at
  assumed VF 8: eight direct-strided request units plus one fully-with-length
  `scalar_stmt`; saving is -1. Parent, tie-enabled, and Rocket control ELFs
  are byte-identical and scalar. Request=0 emits `vsse32.v`; both distinct
  ELFs pass the complete QEMU matrix oracle. QEMU cycle values are not timing.
  See [`local-codegen-correctness.json`](hardware_review/characterization/chia-tie-falsification-20261206/local-codegen-correctness.json).
- CHIA used the corrected trace and revised its proposal from an exact tie to
  a default-off rule that waives the one-unit cost when it is the
  fully-with-length active-length update. This is a real hypothesis change,
  but the cost is recurring vector-loop control, not demonstrated shared
  scalar/vector memory work. In the vector candidate's loop body, assembly has
  `vsetvli`, `vsse32.v`, remaining-length subtraction, address update, and a
  branch. The scalar alternative's modeled iteration is only the store; its
  IV/address update and branch are outside the scalar iteration cost. Waiving
  only vector control would preserve this asymmetry without evidence that the
  one-unit charge is excessive. The proposal is preserved at
  [`saturn-proposal-20261206t032516z-30aa229a.json`](hardware_review/characterization/chia-tie-falsification-20261206/saturn-structural-proposals/saturn-proposal-20261206t032516z-30aa229a.json)
  and deferred in
  [`chia-followup-proposal-review.md`](hardware_review/characterization/chia-tie-falsification-20261206/chia-followup-proposal-review.md).
- The prior local tie prototype only tracked whether *some* direct-strided
  store existed; it did not validate the proposal's full “sole excess
  statement” pattern. Its default-off parameter has no effect on s2102 and
  has not passed direct-strided-load/indexed/contiguous-store negative
  controls. Do not treat it as an accepted cost-model feature or run it on
  hardware.
- Read-only SSH to the manager succeeded at 03:30 UTC. No FireSim/FireMarshal
  process appeared in the bounded process check, but there is no fresh formal
  worker receipt; the last worker preflights are expired. Both workers' live
  leases/capacity are therefore **unknown**, not admitted idle. No worker,
  image, or platform state was modified and no hardware task was dispatched.
- The useful next hypothesis is a candidate-relative loop-control model:
  inspect what scalar IV/branch work the profitability model omits and compare
  it with active-VL vector-control work across trip counts. Preserve the real
  cost of memory requests; do not make them disappear by subtracting common
  terms without proving which resources and dynamic counts actually coincide.
  Test a bounded direct-strided family plus direct-load, contiguous-store,
  and indexed-memory controls locally before considering target evaluation.
  N=24 parent/request2 remains without admitted timing because per-kernel
  scale gates failed. Any hardware work requires fresh source-bound per-worker
  preflight and new stage identities.

## Current checkpoint: evidence-informed CHIA follow-up and worker recheck (2026-12-06 02:49 UTC)

- Fed CHIA (`gpt-6-sol`, high reasoning) a SHA-bound packet containing both
  N=24 cross-worker samples, the s2102 profitability algebra audit, and the
  review of CHIA's prior common-demand proposal. CHIA generated
  [`saturn-proposal-20261206t024432z-11fcf23f.json`](hardware_review/characterization/chia-n24-feedback-20261206/saturn-structural-proposals/saturn-proposal-20261206t024432z-11fcf23f.json).
  It correctly recognized that equal common-demand additions cancel at the
  s2102 `1*8-8=0` boundary, then proposed a narrow tie-policy experiment for
  native direct-strided stores. This is a real evidence-informed proposal,
  not an implemented or validated cost model.
- Review is recorded in
  [`proposal-review.md`](hardware_review/characterization/chia-n24-feedback-20261206/proposal-review.md)
  and its JSON companion. The tie policy is deferred from hardware evaluation:
  the N=24 samples admit no matched parent/request2 timing, and earlier s2102
  store-request0 evidence includes a worker2 full-array failure. GCC's
  `saving_per_viter<=0` early exit means a tie candidate needs an explicit,
  default-off policy; changing `<=` to `<` alone would not establish
  profitability. A local feasibility/codegen screen can test it, but any
  one-unit credit must be labeled as an experimental policy, not an
  RTL-derived cost.
- The generic-C adapter now validates the fixed N=24 sample-specific role
  order. All 113 tests pass. The worker1 sample001 raw archive is integrity
  checked at SHA-256
  `682deac76919396f9737476a797de97f33a89cba56838e9f0a441d91516d1489`;
  the CHIA proposal SHA is
  `9f86224d5a835267f9c5ae02534a6d77b21309a37db9091449cb0c435a1271d1` and
  its evidence-manifest SHA is
  `503afbd33ab995e6e0fce2dd7633959f90916e9200e8e8fa6924dfc384bc816b`.
- Fresh read-only preflights at 02:48 UTC found both workers idle, with the
  accepted image/driver and their expected platform hashes. Worker1 had
  42.0 GB free; worker2 had 8.54 GB free. No task is running. Do not dispatch
  another N=24 copy of the same candidate; next choose a distinct mechanism or
  proceed with the bounded local tie-policy screen, then return to validated
  s2102 or another held-out kernel.

## Current checkpoint: N=24 reversed-order repeat completed; scale protocol blocks comparison (2026-12-06 02:31 UTC)

- Completed worker1 sample001 using the same fixed manifest/ELFs as worker2
  sample000, with reversed order `scalar, request2, parent`. Full-array
  correctness passed for all roles, the guest powered down cleanly after
  4,189,958,852 whole-boot cycles, and formal postflight found worker1 idle.
  Whole-boot cycles are context only. Exact plan SHA is
  `bd9784cd970045951f7d5880d2751e294bb838cdd172889aca84051828cb4b74`; image
  ID is `5721604f4b4c86fe9645c0dead5ed931c73a92504d9832a6405b653fbcfe0810`.
- No parent/request2 timing comparison is admitted. Parent failed the same
  `stride64-one-n24` scale gate on both independent worker boots (sample000
  ratios 1.4614/2.9021; sample001 1.5084/2.9906). Request2 passed all four
  gates on worker2 but failed `stride512-two-n24` on worker1 because its 4x
  reading was 239,544 cycles (ratio 4.9298, above the fixed 4.8 maximum).
  Scalar passed its scale gates on both. Preserve these failures; do not
  loosen thresholds or attribute them to a specific runtime cause. Because
  the current role-level gate suppresses all rows if any kernel fails, only
  scalar produced 20 exploratory rows in sample001. `rdcycle` semantics
  remain unverified; there is no speedup result.
- Fixed a validator omission revealed by this repeat: guest-progress
  validation now consumes N=24 role markers in the exact sample-specific
  balanced order already used by the runner. The earlier check hard-coded
  manifest order and rejected valid sample001 UART. Added a regression test
  for reversed order acceptance and wrong-order rejection. A first preflight
  receipt write also contained a literal backslash-n; the fail-closed guard rejected
  it before creating a run receipt. The malformed file is preserved in raw
  evidence; corrected fresh preflight passed and no duplicate task was
  started.
- The 112-test generic-C suite passes. Machine-readable sample001 results are
  in [`direct-strided-request-n24-sample001-20261206.json`](hardware_review/characterization/direct-strided-request-n24-sample001-20261206.json)
  with analysis in its adjacent Markdown. Raw evidence is privately archived
  under `/scratch/trazzaque/Corey/direct-strided-request-n24-worker1-sample001-20261206/`
  (archive SHA-256
  `682deac76919396f9737476a797de97f33a89cba56838e9f0a441d91516d1489`).
- Do not repeat this bundle again. For a future N=24 follow-up, add a warm-up,
  repeated scale readings, and per-kernel admission without relaxing the fixed
  scale range. Meanwhile continue CHIA work and independent memory/reduction/
  TSVC experiments. Worker1 and worker2 must receive fresh separate
  preflights before any later dispatch; latest verified worker1 postflight is
  idle and worker2's last postflight remains idle.

## Current checkpoint: N=24 request-cost boundary ready for target admission (2026-12-06 01:50 UTC)

- Completed a fixed N=24 direct-strided family: FP32 one-/two-load loops at 64 B and 512 B strides. The three distinct roles are Saturn parent/request=1, Saturn request=2, and scalar. Stock Rocket and short-trip role ELFs were exact aliases of parent under this build, so they are not executed redundantly. This is a boundary experiment prompted by CHIA proposal `saturn-proposal-20261206t011022z-596f3e2a`, not a global coefficient adoption.
- GCC local trace shows request=2 changes all four main RVVM1SF decisions: parent body costs are 18 (one load) and 27 (two loads), versus scalar iteration costs 3 and 5, respectively; request=2 raises vector body costs to 34 and 51. At VF=8 the request=2 ratios meet/exceed VF, so GCC rejects vectorization and emits scalar `flw`/`fadd.s`/`fsw`; parent emits `vlse32.v`, vector FP add, and `vsse32.v`. The request surcharge adds 8 model-cost units per direct-strided request record. This verifies the compiler decision boundary, not which code is faster.
- Found and fixed a local harness omission before admission: `run_case()` previously was not called from `main()`. Since QEMU's non-scaling `rdcycle` gate failed, its timing rows were suppressed, hiding the omission. The corrected harness runs the balanced five-trial timing matrix only after all per-kernel scale checks pass. The earlier build-v2 artifacts are superseded for any timing use; build-v4 is the corrected identity.
- Fixed contract and runner: manifest SHA `91014773c0d6b57bf199d6b8d8835166d06b145121aad3a6d9263edcf33c814a`; parent ELF `453b787b4aa102049e28d2f89c1f77e65b0e77be37573067d13a2ac68e33915c`; request2 ELF `efa0cfed158b66307d9c4fd36ea18834f23cdb553e6aef8a64826f975cda79c2`; scalar ELF `c305b3502bf1096302b7de908b91c231d867c9fd352173ed23936a7ce81b91db`. All three passed the full-array oracle at QEMU VLEN128 and VLEN256. QEMU gate failure produced zero rows, as required. Generic-C intake/ELF verification passes, and the full focused lane suite passes 109 tests.
- The manifest fixes independent sample role orders: sample 0 parent/request2/scalar; sample 1 scalar/request2/parent. Per-case 64/128/256 call scaling must pass before timing is enabled. This gate is necessary but does not certify `rdcycle` semantics; measurements remain exploratory.
- Read-only SSH to the manager succeeded. The first formal worker2 preflight failed before worker lease acquisition because one exact historical generated descriptor was not yet retained in the strict source-status list. Read-only receipt inspection bound it to worker2 s2102 scale/reverse sample001: the parent passed its scale/full-array check, then store-request0 exited 139; job and collection status are 1. I added only this exact descriptor ID and a focused test that rejects adjacent IDs/extra files. The failed stage remains consumed and is never retryable. Re-run formal preflight from the pushed exact source-status commit. No worker state changed. Prior worker snapshots are stale (last known worker1 idle with about 44 GB free and worker2 idle with about 10.7 GB free); worker1 still lacks its FireMarshal checkout, so worker2 is the likely safe target.
- Local build artifacts, assemblies, traces, QEMU logs and ELFs remain on scratch at `/scratch/trazzaque/Corey/saturn-n24-request-build-20261206/build-v4/`; sanitized compiler analysis is in [`local-screen.md`](hardware_review/characterization/direct-strided-request-n24-20261206/local-screen.md). No target task has been staged or dispatched.
- Next: run the corrected generic-C contract tests and bundle verification, commit/push this fixed contract, then obtain a fresh manager-side formal worker preflight. If worker2 passes and storage remains safe, create sample 0/1 stages under the locked-rootfs overlay path, verify images and protected hashes, and execute the two role-balanced boots. Stop with correctness-only evidence if any per-case scale gate fails. Do not extrapolate from N=24 alone; compare raw cycles first and preserve failures/outliers.

---

## Current checkpoint: short-trip request candidate first hardware pilot (2026-12-06 00:59 UTC)

- The exact five-role, nine-kernel bundle (`05674ce64da5745e9ffac41482b71a94cc08b432c259afa416897a4073fb5308`) completed one worker-2 boot. All 225 per-role/per-kernel trials were emitted; all five binaries exited zero, passed all nine full-array correctness checks, and the guest shut down cleanly. The accepted base rootfs and bootbinary hashes remained unchanged. The sole image target used the locked-rootfs overlay path; it did not run `br-base`/trigger helpers.
- Per-kernel raw and control-adjusted values, five samples per role, exact ELF identities, image and manager receipts are recorded in [`shorttrip-request-v1-worker2-sample001-20261206.json`](hardware_review/characterization/shorttrip-request-v1-worker2-sample001-20261206.json). Raw private evidence is archived at `/scratch/trazzaque/Corey/saturn-shorttrip-request-v1-hardware-20261206/shorttrip-request-v1-worker2-sample001-raw.tar.gz`, SHA-256 `2c8675e8ac306752a861992878ea1eb2681e84557d81c5d7c6d0888e793a4122`.
- Exploratory pattern: shorttrip and global request=2 both scalarize N=8/16 and have raw medians close to scalar; conditional shorttrip returns to parent code/timing at N=32. The global request=2 N=32 cases are slower in the single boot, while shorttrip matches parent. This supports the *codegen selectivity* rationale for a bounded rule, but does not establish a performance gain: there is no 1x/2x/4x target scale gate, `rdcycle` semantics remain uncertified, roles always ran in scalar/stock/parent/request2/shorttrip order, and the timing ranges include outliers. Do not tune or promote the coefficient from these data alone.
- Fresh source-bound formal preflight passed both workers at 00:59 UTC: both idle, accepted AGFI/driver/SDK intact; worker1 had about 44.2 GB free and worker2 about 10.7 GB free. These receipts are snapshots and expire after 300 seconds. No follow-on task is currently authorized by those expired snapshots.
- Next: (1) add a target scaling/completion gate to a new fixed contract and revalidate counter semantics; (2) prepare a reverse-order independent repeat without changing these five ELFs; (3) examine worker1's exact FireMarshal/rootfs provenance before deciding whether it can safely host an independent repeat; (4) return this evidence to CHIA and require a substantive refinement that accounts for the N=32 global-surcharge regression. Continue TSVC kernel coverage and cost-model work while those gates are developed. No SPEC campaign or older consumed stage is being resumed.
- The Codex code-mode subagent host is still unavailable, but the existing CHIA structural proposer runtime works from the saved `chia-proposer-runtime-20261203` environment with model `gpt-6-sol`/high. Its first response repeated the implemented <=16 branch and was rejected; after supplying that prior proposal and review, CHIA proposed an N=24 direct-strided decision-boundary experiment. The proposal and review are preserved under [`chia-shorttrip-feedback-20261206`](hardware_review/characterization/chia-shorttrip-feedback-20261206/). It is accepted for local experiment design, not as a cost change. The next contract must include a scale/completion gate, deduplicate the conditional role if its N24 ELF equals parent, and reverse role order on the independent boot. The s2102 shared-demand audit still finds `1*8 - 8 = 0`, so a common term alone cannot change that profitability decision.
- Worker1 and worker2 both reference the same FireMarshal gitlink commit `21119e5c…f7ac064`; worker1's submodule checkout is absent, but its hash-bound base rootfs and bootbinary exist and match worker2's accepted copies byte-for-byte. A safe worker1 image repeat may be possible by using the existing worker2 FireMarshal source only if the stage builder verifies that external checkout against worker1's exact gitlink and leaves the worker1 rootfs, FireSim, and accepted artifacts unchanged. This needs a narrow local design/test before image construction; otherwise use worker2 for the next independent boot. Current formal preflights were at 00:59 UTC and are expired. No follow-on task is active.

---

## Current checkpoint: CHIA short-trip request candidate built and locally validated (2026-12-05 23:46 UTC)

- CHIA proposed a narrow direct-strided request-cost override: use request=2
  only when GCC proves a loop trip count <=16; retain parent request=1 for
  longer/unknown trips. The isolated patch is in
  [`saturn-direct-strided-shorttrip-request-v1`](candidates/saturn-direct-strided-shorttrip-request-v1/README.md).
- The GCC 15.1 patch built in a separate scratch source/build tree. With the
  parameter defaulted to zero, the complete nine-kernel ELF is byte-identical
  to the previously recorded parent (`5df5adfd…b5bf37db2b`). With the override
  set to 2, all six N8/N16 loops become scalar and all three N32 loops remain
  vectorized. Generated N32 code uses scalable e32,m1 `vlse32.v`, `vfadd.vf`,
  and `vsse32.v`; N8/N16 uses scalar FP loads/adds/stores. Scalar, stock,
  parent, global request2, and conditional variants all pass full-array QEMU
  correctness at VLEN128 and VLEN256. The conditional ELF is
  `8e846c8ba1c0316ee655ee8566be488f78dda223bef042ca441b4ee39581e2b2`.
- Full machine-readable build/codegen/correctness provenance is
  [`shorttrip-request-v1-integrated-local-validation-20261205.json`](hardware_review/characterization/shorttrip-request-v1-integrated-local-validation-20261205.json).
  Raw compiler dumps and ELFs remain on scratch under
  `/scratch/trazzaque/Corey/saturn-shorttrip-request-v1-build-20261205/`.
  Source preimage hashes match the reviewed patch; source-tree provenance is
  not independently re-established beyond the isolated source snapshot and
  the exact default-off ELF match.
- CHIA's post-build call repeated the same <=16 proposal and labeled target
  performance “improve” despite no timing of the integrated ELF. That
  performance direction is unsupported and rejected in the bounded review:
  [`postbuild-review.md`](hardware_review/characterization/chia-entry16-generalization-followup-20261205/postbuild-review.md).
  The work is an implementation/codegen feedback milestone, not a measured
  improvement. Next is matched target evaluation with fresh formal admission,
  existing correctness and scale/completion gates, plus held-out trip-count
  controls before broadening the rule.
- s2102 remains exploratory and not correctness-reproducible across every
  observed run: two opposite-order worker1 boots pass full-array correctness
  and the scale gate, while the exact candidate fails its final scalar oracle
  in one worker2 run. The scale gate passes but target `rdcycle` semantics
  remain unverified (`timing_valid=false`). Do not present the 5.1x counter
  contrast as certified performance. Preserve the worker2 failure separately.
- A manager SSH connection succeeded at 23:46 UTC using the configured
  `saturn-manager.pem`. The old 22:58 worker preflight receipts are expired.
  No FireSim/FireMarshal process was visible on the manager, but that is not a
  worker-state receipt. The manager's research checkout is stale and dirty;
  no manager files or workers were changed. Obtain fresh formal preflight from
  the reviewed current verifier before staging or dispatching anything. No
  target task is active from this checkpoint.
- Home has 8.0 GB free; scratch has about 80 GB free (97% used). Keep new builds
  and raw evidence on scratch. No cleanup was performed.

---

### Checkpoint: s2102 target scale-gate bundle locally validated (2026-12-05 19:05 UTC)

- The parent/store-request0 comparison now has two correctness-passing target
  boots with opposite order and stable readings, but cycle interpretation is
  still exploratory. To add the missing target counter-progress/completion
  gate without changing the tested comparison binaries, prepared a new fixed
  harness that reuses the original s2102 inner loops and measures 25/50/100
  sweeps (the original formula at `ntimes=64/128/256`). Every scale fences
  with `fence iorw,iorw` at both `rdcycle` boundaries and checks the full matrix
  after the interval.
- Exact parent and request-zero roles were rebuilt with the same GCC build and
  only the direct-strided store-request cost changed. Parent ELF is
  `17b0b79c…c0cec89f0f`; request-zero is
  `0508575a…f2f45dfa9`. A separately compiled stock-Rocket role is
  byte-identical to parent, so it remains an alias rather than a duplicate run.
  Assembly confirms parent scalar stores and candidate `vsse32.v` at EEW32,
  VTYPE e8,mf4, AVL 256, byte stride 1024.
- QEMU passes all three full-array identity oracles for both ELFs. QEMU cycle
  values and its candidate scale-gate failure are explicitly discarded; they
  do not predict the Saturn target gate. The parser preserves correctness when
  a target scale gate fails, but that role cannot support a performance
  comparison. The fixed bundle verifies locally and all 97 generic-C adapter
  tests pass.
- Contract, source, build identities, codegen, QEMU caveat, and local checks:
  [`s2102 scale-gate local validation`](hardware_review/tsvc-rvv-pilot/s2102-counter-scale-local-validation-20261205.json).
  Bundle manifest SHA-256 is `d787fe33df04555846467a974d2db4560b44cde8147faa16cd393416c1c48ebf`.
- Next: sync the reviewed adapter/manifest to the manager, stage this as a fresh
  exact workload, and obtain a new formal worker preflight. Run the same two
  roles once only if the existing locked-rootfs generic-C guards pass. Keep
  FireSim/whole-boot cycle counts separate from the per-scale target rows.

### Checkpoint: s2102 store-request split reproduced in reverse order (2026-12-05 18:42 UTC)

- The corrected runner completed a fresh sample-002 guest boot with the
  candidate first, then parent. Both exact ELFs entered and exited; both passed
  the full 65,536-element output oracle (`acd96c78c2c8fb25`, zero mismatches).
  UART progress, manager completion, collection, clean guest shutdown, the
  generic-lane result validator, and a fresh worker-1 idle postflight all pass.
- The reverse-order target readings are 37,916,641 cycles (store-request0) and
  197,160,189 (parent), a 5.1998x ratio / 80.77% fewer reported cycles for the
  candidate. The earlier independent boot was parent-first: 38,018,730 and
  197,276,028. Across these two boots on worker 1, parent changed by -0.059%
  and candidate by -0.269%; role order was reversed. The binaries remain exact
  (`3133b17c…f6c32e83`, `f762919c…eedf91d`), and stock GCC is binary-identical
  to the recorded parent under matched provenance.
- This is stronger repeatability evidence but remains exploratory: the fixed
  contract has no 1x/2x/4x target-cycle scale gate, and counter boundary and
  completion semantics are not certified. The FireSim footer's
  4,300,220,927 whole-simulation cycles are boot-plus-workload context, not the
  comparison metric. Do not make a performance claim yet.
- Sanitized receipt:
  [`s2102 reverse-order repeat`](hardware_review/tsvc-rvv-pilot/s2102-store-request-reverse-repeat-20261205.json).
  Private evidence archive:
  `/scratch/trazzaque/Corey/s2102-reverse-validation-20261205/evidence.private.tar.gz`
  (SHA-256 `8d48f56de04dace51ae54ce85c4c8098f3baefcf2095655146a497078a79c257`).
- CHIA's shared scalar/vector request-demand proposal still does not specify a
  decision-changing residual. The audited GCC savings at this site are
  `1*8 - 8 = 0`; subtracting the same common demand from both alternatives
  leaves equality. Keep vector request service distinct from scalar access,
  preserve issue/entry costs and load/indexed negative controls, and do not
  change the model from request-zero evidence alone. The next hardware gate is
  an explicit scaling/completion control, followed by held-out strides and
  trip counts; reduction and other CHIA work can continue locally meanwhile.

### Checkpoint: s2102 reverse pilot exposed a runner-order bug; fixed locally (2026-12-05 18:20 UTC)

- The reverse-order sample `saturn-generic-c-0cff649596e0fec5e62184aa` did not
  execute either benchmark ELF. The guest entered `S99run`, passed the target
  probe, printed `SATURN_ROLE_BEGIN|store-request0`, then the generated script
  ran `cat .../store-request0.stderr` before invoking the program. With
  `set -e`, the missing file terminated the script. FireSim's successful
  shutdown/status is infrastructure completion only; there are no role-end,
  oracle, or timing records. The stage is consumed and must not be retried.
- Sanitized failure receipt:
  [`s2102 reverse runner abort`](hardware_review/tsvc-rvv-pilot/s2102-reverse-runner-abort-20261205.json).
  Raw UART, manager log, stage descriptors and receipts are archived privately
  at `/scratch/trazzaque/Corey/s2102-reverse-runner-failure-20261205/evidence.checked.tar.gz`
  (SHA-256 `7389561ac06072451c4a6f7af974a7471837081a76b41ab14dd3f7c02e7251cc`).
- Fixed `generic_c_lane_v1/adapter.py`: single-kernel portable-TSVC stderr is
  now relayed after invocation, before `ROLE_END`. The regression test asserts
  the relay occurs after the command. Focused test and all 94 generic-C lane
  tests pass (95 after the exact-ID retention regression test). The first fresh-stage attempt then correctly failed closed because
  its consumed prior descriptor had not yet been added to the exact-ID source
  status registry. The exact ID
  `saturn-generic-c-0cff649596e0fec5e62184aa` is now retained for descriptor/
  README status checks only; its stage remains consumed and cannot be retried.
  A focused test admits only those two exact paths and rejects a neighboring
  ID or extra file. The failed stage-generation call created no new stage.
- Fresh formal preflight passed before setup, and the exact accepted-base,
  workload-only image was verified. Guarded infrasetup and runworkload both
  returned zero. A fresh read-only postflight passed worker 1 idle. No compiler,
  trigger, base rootfs, bootbinary, driver, or FPGA image was rebuilt or
  modified.
- The prior s2102 pilot remains the only valid target timing pair:
  parent `197,276,028` versus store-request0 `38,018,730` cycles, one boot,
  parent first. The reverse-order sample contributes no performance evidence.
  Its fixed contract has no workload-scaling gate, so any successful repeat
  remains exploratory until target counter scaling/completion is separately
  validated. Keep request-zero as a candidate, not a global setting.
- Source-status preflight is now understood for this stage: all pinned HEADs
  match; the isolated current verifier admits only the exact stage descriptor
  plus reviewed retained IDs. Formal fresh preflight passed. Do not broaden
  allowlists or alter platform pins.
- Next: rebuild only a fresh workload image/stage from the corrected runner,
  preserve the same ELFs/order/source/flags/oracle, and perform one new
  guarded attempt. Before presenting cycles, add a target scaling control or
  bind a validated scaling receipt into a new fixed contract. Continue local
  CHIA proposal work while the image is prepared; the common-demand algebra
  audit still shows cancellation alone predicts no decision change.

### Checkpoint: exact s2102 reverse-order repeat prepared; source-status gate narrowed (2026-12-05 17:53 UTC)

- Canonical checkout was clean at `15792fa63` before this checkpoint. The
  completed s2102 store-request pilot is one worker-1 boot, parent first:
  `197,276,028` versus `38,018,730` target cycles; both exact full-matrix
  oracles passed. This is a large exploratory contrast, not a confirmed gain:
  no scale gate, reversed order, or independent boot existed.
- Prepared a fixed reverse-order contract reusing the *same exact ELFs*:
  parent `3133b17c…c32e83`, store-request0 `f762919c…df91d`. It runs
  store-request0 then parent, records the stock-Rocket/parent ELF alias, and
  changes no source, flags, trip count, initialization, or oracle. Local intake
  passes (manifest SHA `38451d42…956c1c0`); both roles pass QEMU status 0 and
  the 65,536-element oracle (`acd96c78c2c8fb25`). Emulated cycles are discarded.
  The receipt is
  [`s2102 reverse local validation`](hardware_review/tsvc-rvv-pilot/original-portable-s2102-reverse-local-validation-20261205.json).
- Added an exact staged-only source-status retention for
  `saturn-generic-c-6f9b355b17e28802e3246f1f` after inspecting its bound plan:
  it is original portable s000, worker-1 sample 001, state
  `staged-only-not-constructed`, and has no image/run receipts. Only its exact
  descriptor and README are retained; this does not permit construction or
  dispatch. Neighboring IDs and extra files remain rejected.
- Read-only formal preflight passed worker 1 at 17:47:43 UTC (55.13 GB free;
  accepted AGFI/driver/SDK/shell) but is now expired. Worker 2 preflight is
  blocked by the exact staged-only s000 descriptor above; it has no known
  active task. No new stage, image, or hardware task has been created. Refresh
  both preflights after this code is pushed; worker 1 is the immediate repeat
  candidate, while worker 2 requires the reviewed source-status update.
- CHIA's shared scalar/vector request-demand proposal was source-traced and
  its algebra audited in
  [`shared-demand-algebra-audit.json`](hardware_review/characterization/s2102-store-request-pilot-20261205/shared-demand-algebra-audit.json).
  At s2102's current records, `1*8 - 8 = 0`; subtracting equal common demand
  leaves `0=0`, so cancellation alone cannot change profitability. Any useful
  revision must name a non-common service/grouping term, preserve entry/issue
  costs, and avoid changing direct-strided-load/indexed controls. No patch is
  justified by the single pilot yet.
- Generic-C lane tests pass: 94 tests. The previous subagent command host
  diagnostic found the configured VS Code extension host path is missing,
  while another installed extension version contains the executable. No
  symlink or extension modification was made. Current productive work remains
  local until delegation is restored.
- Next: commit this fixed reverse-order contract and narrow retention; refresh
  manager/worker formal preflight; stage a fresh worker-1 image and run exactly
  one reverse-order pair if all existing image/base/trigger guards pass. This
  repeat does not by itself validate counter scaling; retain that as a separate
  required gate and report timing as exploratory until it passes.

### Checkpoint: portable TSVC v2 panics before workload on both workers (2026-12-05 15:02 UTC)

- The already authorized worker-2 sample-002 attempt completed its FireSim
  manager task, but the guest panicked in Linux init at 0.885295 s, before the
  standalone runner entered. `mdev` (PID 80) trapped with `scause=2` at
  `kernfs_get_inode+0xa8`, `badaddr=0x85260207`, and `sstatus=0x0000000200000120`
  (VS Off). No role markers, correctness rows, or workload-cycle rows exist.
  The FireSim footer's 4,254,111,332 simulated target cycles are boot/panic
  simulation progress, not benchmark progress. FireMarshal's absent-result
  rsync returned 23 even though the manager summary return code was zero.
- Worker 1 sample 001 used the same 10-ELF manifest and accepted AGFI, driver,
  and bootbinary, but a different freshly built rootfs/image. It also panicked
  before workload launch, in Linux init (`mkdir`, PID 51, `kobject_get+0x30`,
  `badaddr=0x60e20207`, VS Off). The distinct panic sites and different rootfs
  hashes show this is not specific to one worker or one exact guest image.
  Evidence points toward a shared boot/kernel/platform path, but does not prove
  a cause or distinguish deterministic platform behavior from variation. Do
  not retry this batch without a discriminating change.
- A prior worker-2 sample of the smaller v1 bundle completed all seven roles
  under the same physical worker, AGFI, driver, bootbinary and FireSim pin
  (image `2f988c45…`, rootfs SHA `6576e0dd…`, manifest SHA `6b2fac63…`). V1
  and v2 rootfs hashes differ, and v2 adds s122 and more role files. Read-only
  `debugfs` comparison found identical `/etc/inittab`, `rcS`, `S10mdev`,
  `S99run`, and BusyBox bytes across the successful v1 and both failed v2
  images; the `S10mdev` inode and data block are identical too. The runner,
  manifest, stage identity and workload payload differ. This correlates the
  failures with the v2 rootfs/payload or boot variability, but does not prove
  the payload caused them. It specifically rules out a changed mdev script as
  the observed difference.
- The reviewed exact-job cleanup helper archived worker-2 UART and terminated
  only its admitted driver after validating identity. Fresh strict read-only
  postflights pass: worker 1 idle with 57,317,699,584 bytes free (receipt SHA
  `2591d11f29c8ef49caa68fd9300061c4a6d5fa9a594d86a8a3b7557d2f7c3483`), worker
  2 idle with 6,543,253,504 bytes free (receipt SHA
  `5f1fe33474cc45799a90762c69c2cfab3480c819ba4ac3890fa0d1441a5afbf4`). The
  prior archive transfer is complete; a fresh manager process scan found no
  `scp`, `rsync`, `tar`, FireSim driver, FireMarshal, or workload task. Current
  failure evidence archive on scratch is verified (57 members; archive SHA
  `dee07b5356ed015e2b25aa1d705eb0b602091c7a6bc031006b7258337fe9bd3b`); its
  archived rootfs rehashes to the image receipt. Raw UART/logs remain private.
- Sanitized worker-2 attempt details are in
  [`original-portable-batch-v2-worker2-sample002-boot-failure-20261205.json`](hardware_review/tsvc-rvv-pilot/original-portable-batch-v2-worker2-sample002-boot-failure-20261205.json).
  Do not label this a TSVC correctness failure or use it to judge compiler
  performance. Continue local TSVC extraction, compiler screening, correctness
  checks, and CHIA work while the boot issue is investigated independently.

### Checkpoint: portable TSVC batch v2 boot failure; workers released (2026-12-05 14:45 UTC)

- The new ten-ELF original portable-C TSVC batch was staged and image-verified
  on worker 1 using the exact accepted AGFI, driver, base rootfs and bootbinary.
  FireMarshal requested only the named workload image; protected base-rootfs
  hashes were identical before and after, and no compiler, trigger, driver or
  FPGA artifact was rebuilt. The batch bundle manifest is
  `12cbeceaf6eb3cb708e8532e61863cf52231111520e0896162bcd239825e92a7`.
- One guarded `runworkload` attempt started. Linux panicked at 0.321403 seconds
  uptime, while PID 51 (`mkdir`) was in `kobject_get+0x30/0x78`: `scause=2`,
  `badaddr=0x60e20207`, `sstatus=0x0000000200000120` (VS Off). The runner main
  entry and all TSVC role markers are absent. There are no correctness rows,
  target-cycle rows, or usable benchmark observations. FireSim's task wrapper
  returned zero after exact-job termination, but result collection reported
  rsync exit 23 because the guest result directory was never created; this is
  not a successful workload run.
- The trapped word has load opcode `0x07`, consistent with a vector-memory
  instruction while VS is Off. The dynamic predecessor and the reason the
  kernel reached this instruction are unknown. Do not infer an RTL, compiler,
  or TSVC-kernel cause from this attempt. The evidence is a further instance of
  the pre-workload Linux illegal-instruction failure seen in other guests.
- The reviewed `saturn_guest_health.stop_failed_guest` helper matched exactly
  one driver for the stage, checked the accepted executable hash, preserved
  UART before SIGTERM, and revalidated the PID. A fresh worker-1 postflight
  passed idle with 57.3 GB free. Worker 2 also passed fresh read-only preflight
  and is idle with 8.73 GB free. The earlier archive transfer has completed;
  no manager `scp`, `rsync`, or archive process was present at the latest check.
- Sanitized receipt:
  [`original-portable-batch-v2-worker1-sample001-boot-failure-20261205.json`](hardware_review/tsvc-rvv-pilot/original-portable-batch-v2-worker1-sample001-boot-failure-20261205.json).
  Raw UART, manager log, stage, and image evidence are archived privately on
  scratch; the archive SHA-256 is recorded in that receipt. No raw artifacts
  or private manager paths were committed.
- Current research consequence: preserve this stage as consumed and do not
  rerun it. The batch did not validate either TSVC variant on target. Local
  kernel preparation, compiler-decision screening, CHIA structural proposals,
  and the independent platform diagnosis remain active. A future cross-worker
  attempt requires a fresh worker-2 stage and fresh admission; worker 2's
  available space is a constraint to check before image transfer.

### Checkpoint: portable TSVC batch v2 locally validated (2026-12-05 14:06 UTC)

- Added original portable-C s122 as a standalone kernel with scalar-only,
  stock auto-vectorized, and Saturn-tuned roles. The extracted body and
  initialization are hash-bound to the archived upstream TSVC source; its
  original `n1=1,n3=1`, `LEN=32000`, and dummy call are retained, while the
  original 200,000 repetitions are scaled to ten. Each role passed the full
  independent array oracle in QEMU with FNV-1a `b0d10c9641df0f09`; discard all
  QEMU cycle values as timing data. Exact identities and limits are in
  [`original-portable-s122-local-analysis-20261205.md`](hardware_review/tsvc-rvv-pilot/original-portable-s122-local-analysis-20261205.md).
- The assembled batch now contains ten fixed ELF roles across s000, s111,
  s112 and s122. Bundle intake verifies the exact ELF set and the updated
  manifest SHA-256 `12cbeceaf6eb3cb708e8532e61863cf52231111520e0896162bcd239825e92a7`.
  The manifest's batch progress channel was corrected to `/proc/self/fd/2`,
  matching the guest runner and support code; s122 writes directly to
  inherited stderr. No role requires opening `/dev/console`. The runner probes
  that inherited descriptor before starting the variants.
- GCC vectorizes s122 under both stock and Saturn tunes, so this is not a
  changed vectorization-profitability decision. Final function disassemblies
  differ: both use RVV `e32,m1` and `e32,mf2` paths with `vid.v`, `vrsub.vx`,
  `vrgather.vv`, `vfadd.vv` and vector loads/stores; the stock `mf2` loop has
  two body sequences where Saturn has one. Treat this as a codegen hypothesis,
  not an inferred speedup. Candidate timing has not been run.
- Local validation: all 89 generic-C adapter tests pass, Python compilation,
  JSON parsing, `sh -n` runner checks, `git diff --check`, and fixed bundle
  intake pass. The targeted test asserts the corrected inherited-stderr
  metadata. Private build outputs and QEMU logs remain on scratch.
- Current checkout: branch `codex/saturn-cost-model-implementation`, based at
  `eacb0f0ac`; this milestone is still uncommitted. Changes include the s122
  contract/source, fixed ten-ELF batch manifest, focused tests, and the narrow
  source-status retention for completed s31111 sample 003. No stage, image,
  manager install, or worker task for batch v2 has begun.
- The most recent formal worker preflight passed at 13:59 UTC, but its
  300-second receipts have expired. Worker 1 then had about 59.5 GB free and
  worker 2 about 8.7 GB; prefer worker 1 for staging. The manager archive
  transfer was no longer active in the last process check. Refresh formal
  preflight against the just-pushed verifier and exact bundle before staging.
  Do not retry consumed s31111/s2102 stages or treat old receipts as dispatch
  authorization.
- Three attempted research subagents could not execute because their
  `codex-code-mode-host` is missing; they made no changes. Continue focused
  local work. Prior target results remain exploratory: s2102 scalar/vector
  and s31111 scalar/stock were one sample each without certified counter
  scaling or independent-boot repeats. No performance claim is established.
- Next: commit and push this local checkpoint; transfer and verify the exact
  v2 bundle/adapter in a fresh manager package; obtain strict worker-1
  preflight; then stage one new unique batch-v2 sample through the reviewed
  locked-rootfs path. Stop if any protected image/base/trigger build is
  requested. In parallel, select additional original portable TSVC kernels
  from existing full-suite screens and prepare a larger fixed batch with
  correctness oracles and compiler-decision-sensitive cases. Preserve
  calibration/validation/held-out splits and run CHIA structural proposals
  from the accumulated DIV/REM, memory, reduction and TSVC evidence.

# Saturn cost-model coordination

### Checkpoint: original portable-C s31111 target pilot completed (Dec 5, 2026)

- The fresh worker-1 s31111 guest completed successfully under the existing
  locked-rootfs path. Both scalar and stock-GCC roles reached all six progress
  phases, passed the independent full-array oracle with zero mismatches, and
  exited cleanly. The fixed manager execution validator passed, including
  image/plan binding, fresh preflight, postflight-idle, UART shutdown and
  per-role ELF hashes. Worker 1 postflight and a fresh worker-2 read-only
  preflight both confirm idle workers with the accepted AGFI/driver/SDK.
- One scalar-then-stock sample in the same boot measured `2,977,835` versus
  `1,898,527` target `rdcycle` counts for s31111. The stock vector executable
  is 1.5685x faster in this sample (36.24% fewer cycles). Treat this strictly
  as exploratory evidence: role order was fixed, there was one sample per
  role, no scale gate or independent-boot repeat, and cycle-boundary
  repeatability remains uncertified. Whole-boot cycles are context only.
- This is an auto-vectorized-versus-scalar comparison, **not** a cost-model
  improvement. Stock Rocket-tuned and Saturn-tuned ELFs are byte-identical for
  this kernel. The stock kernel sets VL=4, e32,m1; it performs eight
  `vle32.v`, seven `vfadd.vv`, `vfredusum.vs`, then scalar result extraction.
  The scalar kernel uses scalar FP loads/adds and no RVV. The exact QEMU
  correctness recheck for these ELFs is recorded separately and QEMU cycles
  are discarded.
- Sanitized result:
  [`original-portable-s31111-target-pilot-20261205.json`](hardware_review/tsvc-rvv-pilot/original-portable-s31111-target-pilot-20261205.json)
  (SHA-256 `3ab8127b2cb0a19ff49b07f4bfb6382c4925b69bfb1efea5f73f0ec197d841b3`).
  Raw manager UART, role output, run/image receipts and checksums are archived
  privately at
  `/scratch/trazzaque/Corey/s31111-target-pilot-20261205/manager-evidence.tar.gz`
  (SHA-256 `806b6610101ba516b96a2b64aa309e9343188f6920fa6bf3bd977c8b1a96eacc`).
  No credentials, licensed workload binaries, guest image or raw UART were
  added to Git.
- The earlier exact s2102 descriptor/source-status issue has been fixed by
  retaining only its exact completed-stage JSON/README pair; no stage was
  reused. A fresh worker-2 preflight now passes using platform lock SHA-256
  `7de40eba01b2e49a0c815c7ac9f8f0205fca8332f048bc5ca129afef73cfb2a5`.
  Worker 1's matching lock is
  `53de3b6e1abb8b30773374565077e333939c36dcb6c19d473baa2235a283f8b8`.
- **Next:** freeze this as a scalar/vector negative-control result and continue
  screening the existing original-C TSVC source set. Build a compact batch
  that includes distinct model-sensitive cases (s2102 and reduction paths),
  additional representative kernels, and unchanged controls. Do not equate
  vectorization or this scalar comparison with a Saturn cost-model gain.

### Follow-up checkpoint: s31111 exact-binary QEMU recheck; transfer and worker admission (Dec 5, 2026)

- Rechecked the exact standalone s31111 scalar and stock/Saturn binaries with
  QEMU user 8.2.2 (`rv64,v=true,vlen=256,elen=64,zvbb=true`). Both completed
  all six guest phases, returned status 0, and passed the independent
  full-array oracle with zero mismatches. Scalar ELF SHA-256 is
  `44f711312afceed07bd9b5c9e46f2823ee50a7fa361ba62bb2a3feca9b8c40e7`;
  stock/Saturn are identical at
  `5c5ddaa07710d387157e605aa519d200f65f0f811fbc35e8b56fff26e687f40a`.
  The new sanitized receipt is
  [`original-portable-s31111-qemu-recheck-20261205.json`](hardware_review/tsvc-rvv-pilot/original-portable-s31111-qemu-recheck-20261205.json)
  (SHA-256 `d71f364ea94a31e61a42698aca5d025575c601e0a40ba56b67b5a7e72bbea8be`).
  It supersedes the earlier “exit 1” status for these exact stored ELFs only;
  the historical failing command identity is still unknown. QEMU cycles are
  not performance evidence and this does not establish target correctness.
- Re-ran the generic-C lane suite: all 86 tests pass. The fixed s31111 bundle
  verifies locally (manifest SHA-256
  `c42d4d2edb7088cc04e583ac816a65baf5b669b26953790896868820f133588a`; scalar
  and stock ELF hashes are recorded above). The v1 contract’s
  `qemu_validation.available=false` remains a historical build-time statement;
  the new receipt records the later recheck rather than rewriting that
  contract.
- The previously long-running archive transfer is no longer present in the
  local or manager process lists. Manager SSH works. Fresh formal read-only
  preflight passed worker 1 (idle, 61.705 GB free; platform SHA-256
  `53de3b6e1abb8b30773374565077e333939c36dcb6c19d473baa2235a283f8b8`).
  Worker 2 remains idle, but formal preflight stops at source-status checking:
  its pinned FireSim root contains one exact untracked descriptor pair,
  `saturn-generic-c-79643177d82437e7adefa9c4`. Its README points to the
  completed `s2102-cycle-v1` sample 003 stage, whose plan/image/setup/run
  receipts all exist and whose run returned 0. No active task references it.
  This is a source-status-only admission gap; no worker artifacts changed.
  Preserve and admit only this exact descriptor/README pair using the reviewed
  source-status mechanism before worker 2’s next formal preflight. Do not
  retry or reuse its consumed stage.
- **Next:** use worker 1 for a fresh isolated original-portable s31111 stage
  if its fresh stage-bound preflight remains valid. Keep the QEMU recheck
  receipt separate from target correctness and timing. In parallel, screen
  the existing original-C compiler results for a broader multi-kernel batch;
  prioritize codegen-sensitive kernels and negative controls, and keep the
  held-out split fixed before tuning.

### Checkpoint: worker-1 staging storage recovered from verified archive (Dec 5, 2026)

- The old worker-to-manager SPEC-image archive operation was **not complete**:
  its manager SSH child remained alive with no recent socket traffic and was
  still attempting to read two SPEC image names that were absent on worker 1.
  It did not prevent a fresh worker preflight. It is treated as a stalled
  transfer, not as evidence that an archive arrived.
- Archived the 27 remaining inactive `saturn-spec-*.img` files from worker 1
  to `/scratch/trazzaque/Corey/worker1-spec-image-archive-20261205/`.
  Compressed archive SHA-256 is
  `96cc9a6282c0007a13d7fcba12441bc76e62242b29c610134dccce5cc623c5bb`;
  source hash-manifest SHA-256 is
  `322bc288583d59a746d84a402af5d1e540b3b97ec3bad6dafc5bdc4421753e5f`.
  The zstd integrity check and all 27 extracted SHA-256 checks passed before
  deletion. Under the exact worker-1 lock, the cleanup rechecked all 27 source
  hashes and sizes, then removed only those exact image paths. Full private
  path/hash mapping and live receipts are in `cleanup-receipt.json` (SHA-256
  `5e44bdc26aac56e567778debd43befe85c5fc776214fb8bac259770fd17e50a5`).
- Worker 1 recovered `57,982,169,088` free bytes (3,723,227,136 before;
  61,705,396,224 after). Postflight confirmed no `saturn-spec-*.img` remained;
  all 14 `saturn-generic-c-*.img` files and the additional image were left in
  place. No accepted bootbinary, driver, FPGA artifact, active workload, or
  compiler was changed. Fresh read-only preflight passed both workers: worker
  1 idle with 61.71 GB free, worker 2 idle with 8.73 GB free; accepted AGFI,
  driver, SDK and shell matched.
- **Next:** treat the s2102 sample-003 timing as an exploratory decision-
  boundary result. Prepare a new multi-kernel original portable-C TSVC batch
  from the frozen evaluation split, use the recovered worker-1 capacity, and
  add repeat/scale controls before interpreting cycles. In parallel, send
  s2102 plus prior DIV/REM and reduction evidence to CHIA for a substantive
  cost-model proposal and falsifiable follow-up; do not present the manually
  selected request-cost-zero candidate as a CHIA-generated model improvement.

### Checkpoint: standalone original-C s2102 exploratory target pilot complete (Dec 5, 2026)

- The interrupted worker-2 stage resumed without rebuilding the compiler,
  FPGA image, driver, accepted base rootfs, or trigger helpers. Workload image
  construction and FireMarshal installation had already passed their guarded
  checks. The exact run completed with clean guest shutdown and FireSim task
  return code 0.
- The bounded original portable-C s2102 sample ran 100 sweeps of its unchanged
  256x256 nested loop (upstream TSVC would run 78,100 sweeps). Scalar and
  Saturn request-cost-zero roles both passed the target full-matrix oracle:
  FNV-1a `acd96c78c2c8fb25`, zero mismatches, status 0. The order was scalar
  then request-cost-zero in one boot. Stock/parent kernel code aliases the
  scalar ELF; request-cost-zero emits the direct-strided vector store.
- Target `rdcycle` values were 197,275,789 (scalar) and 37,961,194
  (request-cost-zero), a preliminary 5.197x ratio / 80.76% cycle reduction for
  this one bounded case. These are **exploratory**, not a confirmed model
  improvement: one sample per role, fixed role order, no scale gate or repeated
  boot, and protocol validity is not certified. The full-array oracle is
  outside the timed interval. Both cycle reads are preceded by `fence
  iorw,iorw`; that boundary still needs the planned scale/repeat audit. The
  4,300,220,927 FireSim whole-run target cycles are boot-plus-workload and are
  not an application timing metric.
- Sanitized result:
  [`original-portable-s2102-target-pilot-20261205.json`](hardware_review/tsvc-rvv-pilot/original-portable-s2102-target-pilot-20261205.json).
  Raw manager task, UART, per-role stdout/stderr, image and receipts are kept
  privately in the verified archive
  `/scratch/trazzaque/Corey/tsvc-original-s2102-run003-20261205/manager-evidence.tar.gz`
  (SHA-256 `6175fa8cd37c2f642be5d2ac22381b6a6b8ca34367f5c0030edeb338bc5a03fb`).
  The archive gzip check passed and the extracted result was revalidated with
  the fixed generic-C guest validator.
- s2102 QEMU independently passed for both ELFs with the same full-matrix
  oracle; QEMU cycle values were discarded. The separate s31111 scalar and
  stock ELFs both exit 1 under QEMU before any standalone progress/result
  record, so s31111 is not correctness-ready and was not dispatched.
- Fresh read-only admission passed after the s2102 task: worker 2 is idle with
  8.73 GB free. Worker 1 also passes read-only preflight and is idle, with
  3.72 GB free; no worker-1 stage was created. Both retain the accepted AGFI,
  driver, SDK and manager shell. The old manager-to-worker image archive SSH
  transfer is still alive after more than 12 hours but has only ~2.17 MB
  received, zero local disk I/O and no socket activity for several minutes;
  classify it as stalled/dormant, not completed. It was left untouched.
- **Next:** add a repeatable, balanced s2102 measurement with scale controls;
  expand the original-C batch using the existing full compiler screen, with
  s31111 excluded until its exit-1 cause is resolved. Recover worker-1 space
  only from verified, nonactive staging artifacts before installing another
  guest. In parallel, feed this decision-boundary result (and prior
  DIV/REM/reduction evidence) into a substantive CHIA model proposal; do not
  claim CHIA optimization from this manually prepared pilot.

### Recovery checkpoint: storage reclaimed; exact worker source-status gaps identified (Dec 5, 2026)

- Rechecked and removed only the approved 210 completed subagent rollout JSONLs.
  The primary compressed archive passed `zstd -t`, exact member-list
  comparison and `tar --compare`; its SHA-256 is
  `ead7e5d636b62ec167b2d90b8c6c035da1b89993b6a408c4e7e771a85b654c5a` and
  manifest SHA-256 is
  `1d26dd36f6969daac6e0a67702d30a6dc2dcbbc2613a078050b7440937875cf7`.
  Two rollout files that had changed since the archive snapshot were separately
  compressed, hash-checked and compared before removal. Total home space
  recovered was 13,894,225,411 logical bytes; Home now has about 12.6 GiB free.
  Main/active sessions, databases, authentication, and research artifacts were
  not touched.
- The old manager image-archive stream is still present after ~12 hours. Its
  SSH process has negligible CPU, only ~2.2 MB received, and no recent socket
  traffic; classify it as stalled or dormant, not completed. It was not
  terminated. This is separate from worker task state.
- A fresh worker-2 formal preflight was attempted and failed before remote
  worker checks because `sims/firesim` source status contains the exact
  unretained descriptor `saturn-generic-c-2f988c458dcef7ccb287ec41` from the
  completed portable seven-ELF batch. Worker 1 has one separate unretained
  exact descriptor, `saturn-generic-c-861e198b60c3c40e2436cdce`, from its
  failed-before-main batch. All other observed generic-C untracked entries
  were already covered by the exact retention mechanism. The source-status
  module now retains only these two exact descriptor/README pairs; regression
  tests reject neighboring IDs and arbitrary files. This grants no stage reuse
  or execution permission.
- No worker preflight currently passes with the manager's old verifier copy;
  the new source-status module must be reviewed, copied to an isolated verifier
  package, hash-checked, and used for fresh read-only preflight. No worker task,
  stage, image, or hardware artifact was changed.
- Delegation is still unavailable because child agents cannot launch the
  missing `codex-code-mode-host`; all three focused attempts failed before
  repository access and made no changes. Continue local TSVC extraction,
  compiler screening, and CHIA work without further duplicate spawn attempts.
- **Next:** push the two-ID source-status patch and this receipt; refresh only
  the isolated verifier package and rerun fresh read-only preflight. In
  parallel, continue validating the standalone s2102/s31111 bundle and select
  the next original portable-C kernels from existing full-suite compiler
  screening. Do not dispatch while the current source audit or worker
  admission fails.

### Checkpoint: portable progress is non-fatal; s2102/s31111 local screen (Dec 5, 2026)

- The original portable seven-ELF batch passed on worker 2 in sample 002:
  all seven roles entered `main`, completed the kernel and full-array oracle,
  exited zero and shut down cleanly. Its one cycle sample per role remains
  correctness-only/exploratory; `timing_valid=false`. See the earlier Dec 5
  batch checkpoint and the sanitized result JSON for all identities.
- The worker-1 status-126 run does **not** have a proven root cause. In that
  source, `progress_init()` requires `SATURN_ROLE_NAME` and
  `SATURN_PROGRESS_DEVICE`, opens the path with `O_WRONLY|O_APPEND`, and the
  driver returns 126 if that open fails. The failed run did not preserve the
  `open()` return value/errno or distinguish it from an `exec` error. In the
  successful batch, the configured C path `/proc/self/fd/2` opened as fd 9;
  `/dev/console` was a writable character device (0660 root:root), and its
  separate append-open probe also succeeded. These successful-state details do
  not identify the earlier failure.
- New standalone original-C s2102 and s31111 support code writes progress
  directly to inherited stderr and `progress_init()` cannot fail due to a
  missing device/path. Host-only correctness executions passed with
  `SATURN_PROGRESS_DEVICE` unset and emitted all six phases. This validates
  the runner/oracle logic only; the RISC-V ELFs have not passed QEMU or target
  correctness.
- Local GCC screen: s2102's scalar/stock/Saturn-parent binaries alias at
  SHA-256 `3ad88799…d87a741`; the request-cost-zero candidate is distinct at
  `dff1c8e5…b50fd5b1` and emits `vsse32.v` under VTYPE e8,mf4, AVL 256. The
  standalone matrix oracle is identity over 65,536 elements. Upstream
  `ntimes=200000` would run 78,100 sweeps; this diagnostic uses ntimes=256 to
  run 100 sweeps with the original formula/body (6,553,600 clear stores and
  25,600 diagonal stores), explicitly a bounded harness change.
- s31111 stock and Saturn ELFs alias at `5c5ddaa0…687f40a`; the scalar-only
  control is `44f71131…b8c40e7`. The vector body uses eight `vle32.v`, seven
  `vfadd.vv`, `vfredusum.vs`, and scalar extraction. Host-only result
  correctness passes at the documented tolerance. No cycle result is used.
- The fixed s2102 manifest/bundle locally verifies: manifest SHA
  `658b0d03…a18902`, ELF hashes above; focused generic-lane tests pass (81).
  The record is
  [`original-portable-s2102-s31111-local-screen-20261205.json`](hardware_review/tsvc-rvv-pilot/original-portable-s2102-s31111-local-screen-20261205.json).
- No new worker stage or task was created. At 04:58 UTC the manager had no
  FireSim/marshal/QEMU task, but a remote-worker SSH archive transfer was still
  active; the worker's prior idle receipts are stale and worker 1's source
  admission mismatch is unresolved. Do not stage until that transfer is
  complete and fresh formal preflight/admission succeeds. Home remains full,
  and an explicit subagent spawn failed to persist; no new agent task was
  created. Continue local work, avoid further spawn attempts until storage is
  recovered, and preserve all session/research/build artifacts.
- **Next:** when the archive transfer finishes, obtain fresh read-only
  admission for worker 2 and stage only the fixed s2102 scalar/request0
  contract if the guarded workload-image path passes without protected builds.
  The local host oracle is not a RISC-V correctness gate; require target oracle
  success and clean shutdown before interpreting cycles. Keep s31111 as a
  ready local mechanism screen; package it separately after adding a strict
  scalar-result oracle validator. Keep s114 correctness and old TSVC-RVV
  timeout investigations parallel, not prerequisites.

### Checkpoint: original portable TSVC batch passes with inherited-stderr progress (Dec 5, 2026)

- The existing fixed seven-ELF batch completed on worker 2, image
  `2f988c458dcef7ccb287ec41517c8a409be672a580ed9b3da8514360d817b5f2`,
  rootfs SHA-256
  `6576e0ddf5340936c3dc61c83fa976aaabf7d9ea5a315e3d3cd3914a8014887e`.
  It reused accepted AGFI `agfi-012e92467d7d2149a`, driver SHA
  `5d3353ea8e6bf2891555da3d7b29122b1143a2e3d8c61a2a55741f1fd0bc94bd`,
  base rootfs, and bootbinary. No compiler or benchmark ELF was rebuilt.
- All roles (s000 scalar/stock, s111 scalar/stock, s112 scalar/stock/Saturn)
  entered `main`, completed initialization and kernel, passed full-array
  correctness/hash checks, exited zero, and shut Linux down cleanly. RVV probe
  passed at VLEN=256. The inherited-stderr progress path
  `/proc/self/fd/2` opened as fd 9. Runtime `/dev/console` was a writable
  character device (0660 root:root), and its append-open probe succeeded too.
  Thus the fallback is validated, but the old status-126 event's exact cause
  remains unknown: it did not capture its progress open result/errno, and an
  exec failure was not excluded.
- One raw target-cycle sample per role was retained: s000 scalar 8,808,868 vs
  stock 1,002,815; s111 scalar 5,607,731 vs stock 2,327,943; s112 scalar
  14,104,318 vs stock 4,060,294 vs Saturn 4,065,926. The result validator
  marks `timing_valid=false`; cycle semantics and repeatability are not
  certified, role order was fixed, and these are not performance claims.
  Whole-boot cycles (5,116,160,282) are context only.
- The private raw evidence archive is
  `/scratch/trazzaque/Corey/tsvc-original-batch-run002-worker2-20261205/evidence.tar.gz`
  (SHA-256 `648243279a2745184271596f052c878dce115d214f63a97572340166023acebd`).
  The sanitized measurement/identity record is
  [`original-portable-tsvc-batch-worker2-sample002-20261205.json`](hardware_review/tsvc-rvv-pilot/original-portable-tsvc-batch-worker2-sample002-20261205.json).
- Saved postflight for worker 2 reported idle and 10,925,527,040 bytes free.
  This is the latest receipt, not a current live preflight. Worker 1's source
  pin/status failure remains unresolved. No new stage or task should dispatch
  until each selected worker has a fresh formal preflight. Home is at 100%
  usage (0 bytes shown free); new generated artifacts stay on scratch.
- Next: audit kernel-function assembly for the seven roles using the retained
  object/disassembly artifacts; select additional original TSVC kernels from
  existing cost-sensitive screens. Prioritize standalone original-C s2102
  (direct-strided store) and s31111 (reduction); hold s114 out until its known
  vector-correctness issue is isolated. The portable source's unmodified
  `ntimes=200000` makes s2102 run 78,100 matrix passes (~5.12B clear stores),
  so a bounded standalone contract must explicitly clamp the effective pass
  count to at least one and disclose the scaled loop count. Do not confuse this
  with the historical TSVC-RVV timeout ELF: its exact build used
  `TSVC_ITERATIONS=10` and `BENCH_ITERS` clamped to one, giving 100 sweeps (~6.55M
  clear stores). That lower bound does not explain its multi-hour no-result
  attempts. Keep portable-C results separate from standardized TSVC-RVV results.
  Continue same-image boot reliability investigation; do not infer a cause from
  the status-126 workaround.

### Checkpoint: status-126 instrumentation failure isolated and worker storage recovered (Dec 5, 2026)

- The worker-1 seven-ELF original portable TSVC batch did not fail in TSVC
  code: each invocation ended with status 126 before its first C `main-entry`
  marker. The exact driver returns 126 when `progress_init()` cannot open the
  configured `/dev/console` progress device. The consumed run did not capture
  the C `open()` result or `errno`, so progress-channel failure is a strong
  hypothesis, not a proven root cause; an exec failure was not explicitly
  excluded.
- The generic-C runner now non-destructively records `/dev/console` runtime
  metadata and append-open outcome, uses inherited stderr via
  `/proc/self/fd/2` for original-C progress, captures markers per role, then
  relays them to UART. It will not create `/dev/console` if absent. The exact
  prior s000 scalar ELF passed QEMU with this fallback, emitted all progress
  phases, and passed its full-array oracle. QEMU cycles are not performance
  evidence. The 79 generic-C tests pass; no compiler/ELF rebuild or new worker
  task has yet occurred.
- Worker-2 storage recovery completed through the reviewed exact-file cleanup
  after archive and per-file hash verification. Seven quarantined historical
  NAB files were archived outside Home and removed from the worker, reclaiming
  10,841,329,664 allocated bytes. The private cleanup receipt and archive
  manifest are stored with the verified scratch archive; worker 2 passed
  postflight idle with 13,114,699,776 bytes free. The redundant extracted
  scratch copy was removed after verification; the compressed archive remains.
- Fresh worker-2 preflight passes. Worker-1 preflight still fails the existing
  FireSim source-pin/status check; no worker-1 operation is authorized until
  that is resolved through the reviewed verifier. No worker is currently
  running a task. A same-byte-image cross-worker test has not yet happened:
  historical “same stage/image ID” cases used different rootfs hashes.
- Completed subagent histories remain archived and verified, but their Home
  originals are untouched pending explicit deletion approval. Subagent
  spawning still fails to persist a relationship; one agent reported the
  execution host unavailable. Do not treat storage cleanup alone as having
  restored delegation.
- Immediate next steps: push the runner fix, refresh the manager's isolated
  verifier, run a fresh worker-2 preflight, then run the existing seven-ELF
  batch once using the corrected progress transport and no compiler rebuild.
  Capture the new runtime `/dev/console` probe and distinguish benchmark entry,
  oracle, and clean shutdown. Continue the boot-panic and same-image comparison
  independently; do not retry the consumed worker-1 batch stage.

### Checkpoint: standalone original portable TSVC s112 outcomes and postflight (Dec 5, 2026)

- The second fresh s112 sample (worker 1) used the exact three-ELF bundle and a
  new locked-rootfs stage. No compiler, driver, FPGA, bootbinary, base rootfs,
  or trigger helper was rebuilt. FireMarshal setup and guarded dispatch
  returned zero, but the watchdog found a Linux panic at guest uptime
  0.765617 s before workload dispatch. UART reports “Fatal exception in
  interrupt”, EPC `do_raw_spin_unlock+0x88/0x11e`, cause 2 and bad address
  `0x00000000000f0007`. There is no runner marker, s112 entry, correctness
  oracle, or target workload-cycle result. FireSim printed `PASSED` after
  3,504,329,222 whole-boot cycles; those do not describe the benchmark.
- Worker 1 passed fresh read-only postflight after the watchdog ended its exact
  task. Worker 2 also passed fresh read-only postflight. Both retained the
  accepted AGFI/driver/SDK/shell; free space was 5,915,398,144 bytes on worker
  1 and 2,273,533,952 bytes on worker 2. Receipt hashes are in
  `original-portable-s112-worker1-target-20261205.json`.
- An attempt to prepare a fresh original-s000 stage stopped before creating
  any stage files: strict source validation found the exact worker-1 s112
  descriptor from the consumed panic attempt was not yet retained. Read-only
  status showed only its descriptor/README pair as a new untracked generic
  workload; this is now retained by exact ID for source-status checks only,
  with a regression test that still rejects arbitrary files under that ID.
  Generic-C suite: 77 tests pass. No new stage, build, or hardware task was
  created by this blocked attempt.
- Worker-1 raw evidence is privately archived at
  `/scratch/trazzaque/Corey/tsvc-original-s112-worker1-sample002-20261205-evidence.tar.gz`
  (SHA-256 `c91b0b7dc3a9b259c7b1ba06dd6e2310ec8c6fde66f5e0d2c11802b778c99063`).
  The sanitized record is
  [`original-portable-s112-worker1-target-20261205.json`](hardware_review/tsvc-rvv-pilot/original-portable-s112-worker1-target-20261205.json).
- Together with worker 2's s112 pre-workload panic, worker 2's successful
  scalar/autovec s000 pilot, and worker 2's s111 pre-workload panic, this is
  evidence of guest/Linux boot failure across different standalone portable-C
  kernels, not evidence that s112 or TSVC-RVV caused it. Original portable C
  is already a useful diagnostic path and avoids the TSVC-RVV explicit-RVV
  scalar-baseline confound. It has not earned replacement of standardized
  TSVC-RVV as the primary suite: current evidence is one successful kernel
  sample, several pre-workload failures, and no matched TSVC-RVV target
  baseline. Keep the investigations separate; never retry consumed s112
  stages.
- Home was full at 60 GB used with 522 MB free after removing only the 117 MB
  regenerable Codex plugin-catalog cache. `~/.codex/sessions` holds about 15 GB.
  Of 221 subagent rollout files, 210 ended with an explicit `task_complete`
  event (13,894,186,973 raw bytes); the current main session and the 11
  unfinished/unclassified rollouts were excluded. A spawn attempt failed twice
  to persist, consistent with storage pressure but not proven to be caused by
  it. The 210 completed files have been archived to
  `/scratch/trazzaque/Corey/storage-backup/codex-completed-subagents-2026-12-05/`
  (archive SHA-256
  `ead7e5d636b62ec167b2d90b8c6c035da1b89993b6a408c4e7e771a85b654c5a`;
  manifest SHA-256
  `1d26dd36f6969daac6e0a67702d30a6dc2dcbbc2613a078050b7440937875cf7`).
  `zstd -t`, `tar --compare` against the originals, and exact member-list
  comparison passed. Originals remain until approval; the exact proposed list is
  `files-from-root.txt`. Scratch currently has about 148 GB free.
- Cross-suite interpretation and the decision to keep standalone original C as
  a diagnostic path, while retaining TSVC-RVV as the standardized primary
  suite, are consolidated in
  [`portable-tsvc-vs-tsvc-rvv-status-20261205.md`](hardware_review/tsvc-rvv-pilot/portable-tsvc-vs-tsvc-rvv-status-20261205.md).

# Saturn cost-model coordination

### Checkpoint: original portable TSVC multi-kernel batch prepared (Dec 5, 2026)

- Reconciled current source-status and manager state. The previous single-kernel
  s000 worker-1 sample009 was installed and image-built only; no infrasetup or
  run task occurred. It is now explicitly superseded and must not be
  dispatched. The prior worker-2 s000 success and s000/s111/s112 pre-workload
  panics remain separately preserved.
- Added fixed `tsvc-original-portable-batch-v1` with seven standalone original
  portable-C ELFs: s000 scalar/stock, s111 scalar/stock, and s112
  scalar/stock/Saturn. No runtime selector, unrelated kernels, or explicit RVV
  reference functions are present. Each executable runs in a fresh process,
  emits role/kernel-bound progress markers, and checks a full-array oracle.
  Bundle verifier passed; manifest SHA-256 is
  `6b2fac635bdc77ce034185466fadd328b7beafdb54ba2054b48234711e427f67`.
- `python3 -m unittest discover -s
  examples/rocket_cost_model/microbench/generic_c_lane_v1/tests -p 'test_*.py'`
  passed (79 tests); `py_compile` and `git diff --check` passed. This is a
  local validation checkpoint only; no new image, descriptor, or worker task
  was created for the batch.
- Prior same-ISA evidence does not identify a deterministic boot cause:
  successful s000 on worker 2 and failed s000 on worker 1 used distinct
  rootfs hashes; s112 panicked on both workers but also used distinct rootfs
  hashes. Exact paths, image/rootfs hashes, and the limitations are recorded
  in [`original-portable-tsvc-batch-local-20261205.md`](hardware_review/tsvc-rvv-pilot/original-portable-tsvc-batch-local-20261205.md).
  A same-rootfs cross-worker run is needed to distinguish image-following from
  worker/environment-following failure.
- A fresh worker-1 read-only preflight passed. Worker-2 read-only preflight
  was blocked by one unretained exact descriptor from a prior timed-out
  TSVC validation batch (`saturn-generic-c-97ca2750939a0941f9927508`); a
  narrow source-status retention entry and regression assertion are in this
  uncommitted checkpoint. Refresh the isolated manager verifier from the
  reviewed commit, then rerun read-only preflight before any new manager/worker
  mutation. Worker 2 had about 2.27 GB free in the last receipt and may need
  reviewed staging cleanup before a large FireMarshal sync.
- Home is full. The exact 210 completed-subagent rollout files are backed up
  and integrity-checked under
  `/scratch/trazzaque/Corey/storage-backup/codex-completed-subagents-2026-12-05/`;
  originals remain untouched pending approval for the exact manifest. The
  main session, 11 unfinished/unclassified sessions, database and auth state
  are excluded. Existing subagents reported command-host unavailability, so
  independent execution is not currently usable; do not spawn duplicates.
- Next: finish code review, commit and push the batch contract; refresh manager
  verifier; resolve exact-ID admission; recover worker-2 space only through
  the reviewed cleanup mechanism; construct one batch image using the existing
  locked-rootfs overlay path; then attempt that same image on both workers
  only if worker-specific binding permits exact rootfs reuse and both fresh
  preflights pass. Track actual guest entry/oracle/shutdown markers, not
  simulator heartbeat. Keep cycle data exploratory and per-kernel.

### Checkpoint: s112 manager admission diagnosis (Dec 5, 2026)

- Resumed from pushed `61bdfac88`; canonical worktree was clean. Reverified
  the exact s112 bundle locally and on the manager (bundle tar SHA-256
  `928c4c44388ef8e3e1bb89ad2dcdfce7b77e09f84b73826081ac69a977694b9a`,
  manifest SHA-256 `30ce3bf4572a742573bd40209fc497a4e9e59f0038eb0623e2dd9536676a107f`).
- The first fresh preflight stopped on FireSim source status. Read-only
  inspection isolated the sole unretained path to s111's consumed
  pre-workload-panic descriptor `saturn-generic-c-50f57e52e6c356ef50169011`
  and its README. The private s111 plan/image receipt and sanitized target
  record bind this exact ID; the failure happened before benchmark entry.
  Added only this exact descriptor to source-status retention (never retry
  permission) and a test that still rejects arbitrary files under the ID.
  Generic-C tests pass (77).
- The s112 image used the locked accepted-rootfs path; its action graph named
  only the new workload image as a write target. A guarded run was dispatched
  once. Linux panicked at uptime 0.765617 s before the FireMarshal dispatch or
  C runner-entry marker. The whole-boot `PASSED` footer (3,504,329,222
  simulator cycles) is not a workload result. Watchdog and FireSim UART hashes,
  receipts, and logs are preserved in the private scratch archive recorded by
  `original-portable-s112-target-20261205.json`; worker-2 postflight is idle.
- Worker-1 preflight then exposed one more unretained consumed descriptor,
  `saturn-generic-c-328bd805f400015874d70df9`. Its private s000 sample-008
  receipt binds that exact ID to another Linux panic before workload entry.
  Read-only source verification passed when only that exact ID was added to the
  supplied allowlist. The local source-status change/test is prepared but not
  yet committed; rerun the worker-1 preflight after pushing this narrow update.
- The s000 success plus s111/s112 pre-workload panics show the Linux failure is
  not exclusive to TSVC-RVV, but they do not establish superior reliability
  for either suite. Keep s112 sample 001 consumed and do not retry it. Continue
  with a fresh s112 sample on worker 1 only after its formal fresh preflight
  passes, then require runner/kernel progress markers, the full-array oracle,
  target cycles, clean shutdown, and idle postflight.

### Checkpoint: standalone original portable TSVC s112 (Dec 5, 2026)

- Added original portable TSVC s112 as an isolated ordinary-C kernel with no
  runtime selector, unrelated kernels, or explicit RVV reference. Scalar,
  stock-GCC, and Saturn-tuned roles pass QEMU full-array correctness with FNV
  `33a276f986fd51c8`. QEMU cycles are not timing evidence. Function assembly
  confirms scalar has no RVV; both GCC roles autovectorize the reverse loop,
  with distinct gather/load/store code.
- Fixed contract:
  `microbench/generic_c_lane_v1/tsvc-original-s112-v1.json`; private bundle:
  `/scratch/trazzaque/Corey/tsvc-original-s112-bundle-20261205/`. No manager
  stage or target run was made; fresh admission/preflight remain required.
- Selector audit: the TSVC-RVV batch passed the manifest-correct argv
  `s000 s000_ref --init_mode=custom_seed=17`; QEMU selected only that pair,
  while Saturn ran additional kernels after the pair. Generic adapter argv
  omission is not supported by the evidence. Root cause remains open. The old
  TSVC-RVV scalar role also executes explicit RVV `_ref` code, so it is not a
  true scalar baseline; this is a confound, not proven causality.
- Details: `hardware_review/tsvc-rvv-pilot/original-portable-tsvc-s112-local-20261205.md`.

### Latest checkpoint: portable TSVC s111 stopped by guest boot panic (Dec 5, 2026)

- The standalone original portable-C `s111` stage was constructed from the
  already verified bundle and accepted Linux base; no compiler, driver, FPGA,
  bootbinary, or protected trigger rebuild occurred. The exact worker-2
  FireMarshal rootfs (`555697b4…3dbb0512`) passed the generic image verifier,
  and its worker copies matched the image receipt.
- One guarded `runworkload` attempt was made on worker 2. It did **not** reach
  the benchmark: UART reports an illegal-instruction fatal exception in
  `do_raw_spin_unlock+0x88` at guest uptime 0.368 s. There is no
  `TSVC_ORIGINAL_PROGRESS` marker and no target-cycle row. The standalone
  scalar and GCC-autovectorized s111 binaries therefore have no target
  correctness or performance result. The task is consumed; do not retry it.
- The FireSim wrapper returned zero and printed simulator-level `PASSED` after
  3,548,434,052 whole-boot cycles, while the independent guest-health watchdog
  captured the kernel panic and raised `GuestFailure`. Treat this as a failed
  guest attempt, not a benchmark result; neither the manager return code nor
  FireSim simulator status is evidence of guest correctness.
- Worker 2 postflight passed idle with the accepted AGFI, driver, SDK and shell
  unchanged. Available space was 4,462,071,808 bytes. To recover headroom
  before dispatch, three old 1-GiB top-level generic-C rootfs copies were
  removed only after each worker hash matched its retained manager image and
  the earlier cleanup manifest. The active s111 rootfs and all raw evidence
  were preserved. Cleanup receipt:
  `/home/ubuntu/cs262_compiler/saturn-spec-lane/private-stages/tsvc-original-s111-worker2-sample001/worker2-image-cleanup-s111-headroom.json`
  (SHA-256 `ccc1996ee95c761dab6e488ac833dbe766c48b4d68485f9bc2a3b36441df499a`).
- Raw run receipts and both UART streams were archived outside Git at
  `/scratch/trazzaque/Corey/tsvc-original-s111-worker2-sample001-failure-20261205/raw/s111-failure-evidence-complete.tar.gz`
  (SHA-256 `2760613d06b634cf5177da2cf6b562268ceb8be01cc19971d10ad4a147379cbd`).
  The sanitized result record is
  [`original-portable-s111-target-20261205.json`](hardware_review/tsvc-rvv-pilot/original-portable-s111-target-20261205.json).
- This attempt does not distinguish original TSVC from TSVC-RVV because the
  failure precedes user workload launch. The previous original portable s000
  sample on worker 2 did reach and pass its full-array oracle, so ordinary C
  TSVC can execute on this platform under at least one boot. Continue with
  other standalone kernels using fresh stages; keep TSVC-RVV's selector and
  per-kernel oracle issue as a separate investigation. Do not attribute either
  observed platform panic to TSVC kernel selection without a workload-entry
  trace.

### Latest checkpoint: original portable TSVC s111 is locally ready (Dec 4, 2026)

- Completed a standalone extraction of original portable-C `s111`: one kernel
  body, required initializer, original no-op dummy, scalar-only and GCC
  auto-vectorized builds, in-program progress and a post-timing full-array
  oracle. It contains no TSVC-RVV selector or explicit RVV reference. The
  pinned TSVC-RVV s111 implementation has matching loop/init semantics.
- Both roles pass QEMU correctness with FNV `d77eb7b9980f04fc`. The scalar
  ELF has no RVV instructions (`87ac187d7a561b0097cf5bb29ab87ff678a86795537915d33403b547df5ea556`);
  stock GCC emits `vsetvli e32,m1`, `vlseg2e32.v`, `vfadd.vv`, and `vsse32.v`
  (`63b52755cc5c568a6a9fd5d7cc6df2fc641f3674d84118a1267dea09f176bf7c`).
  Saturn-tuned is byte-identical to stock. The target-cycle values under QEMU
  are not performance evidence.
- Fixed contract:
  `microbench/generic_c_lane_v1/tsvc-original-s111-v1.json`; source and license:
  `microbench/compiler_kernels_c/tsvc_original_s111_v1/`. The private bundle
  at `/scratch/trazzaque/Corey/tsvc-original-s111-bundle-20261204/` verifies
  against the source and ELF hashes; manifest SHA is
  `d70f82b1e27c4cc7d8df3b1238ae62269170ff1b8abbb165ceae067d45661bdb`.
- The original-portable generic-C path and locked-rootfs image mode now admit
  exactly the fixed original s000 and s111 contracts. Progress-parser scoping
  was corrected and checked for both kernels. All 74 generic-C lane unittest
  cases pass. No worker was modified or dispatched in this local checkpoint.
- This local checkpoint was superseded by the failed target attempt above.
  Preserve the QEMU/codegen results independently of the platform failure.

### Latest checkpoint: original portable TSVC s000 completed on worker 2 (Dec 4, 2026)

- **The original portable-C s000 diagnostic reached and completed the guest
  workload on worker 2.** This is a fresh distinct stage, not a retry of
  worker-1 sample008. FireMarshal reached the runner; UART recorded the
  per-role main-entry, initialization, kernel-start, kernel-complete,
  full-array oracle-pass, and main-complete markers for both roles. Both
  statuses were zero, the collection marker was clean, Linux powered down,
  and FireSim reported pass. The strict generic-C `validate_execution`
  accepted it as `correct-clean-shutdown`.
- The roles are the same frozen standalone original-source s000 bundle used
  in QEMU: scalar-only ELF
  `5cb3478ed3ac45047fa81fc938f76bb9dfcee9b4d75962c60dfa1eb73a513aee` (no RVV
  instructions) and stock GCC auto-vectorized ELF
  `5212967bd96aad1f40dd79ee446ab02dbb9c4dcbfdf722d375a805d6e5adb6a0`. Each
  passed the independent 32,000-element oracle, FNV
  `72cd2ffe2c0e38af`, zero mismatches. Exploratory one-sample workload
  `rdcycle`: scalar 8,833,093; stock 1,051,292 (8.40x ratio, 88.10% fewer
  cycles). This is **not a performance claim**: fixed scalar-then-stock order,
  one sample per role, and cycle semantics/repeatability for this harness are
  unvalidated. Whole-boot cycles were 4,079,696,777 and are not the app metric.
- Exact identity is in
  `hardware_review/tsvc-rvv-pilot/original-portable-s000-target-20261204.json`.
  Private raw stage/result/UART/manager evidence is archived on scratch at
  `/scratch/trazzaque/Corey/tsvc-original-s000-worker2-sample001-20261204/raw/artifacts.tar.gz`
  (SHA-256 `455a9f4d6dd2b6ef21bdf97cdbb8a62a4a71914aab69cd1f49d4658b9f4a6bc9`).
  The archived UART is `78dd7c989eac3a8d2321fa97f5e1e358f9f8a22a73f8d1fdfb08e57dfc9c629e`;
  the manager log is `2555ce5260829b1e04311acad5df86026451b9281cbcbfad674ee04604116acd`.
- The separate worker-1 sample008 attempt still panicked in Linux `rcS`
  before workload launch. Worker 2's success proves the isolated ordinary-C
  s000 body can execute on Saturn; it does not establish that the original
  whole TSVC suite is more reliable or that TSVC-RVV itself caused earlier
  failures. No target execution of the TSVC-RVV selector/reference harness
  was made. Both images use the accepted hardware baseline; they ran on
  different workers and have different full rootfs identities.
- FireSim whole-boot output reported 4,079,696,777 cycles. The worker-2
  postflight passed idle/no reservation with the same accepted AGFI/driver/SDK
  and 3,429,974,016 bytes free. A fresh read-only worker-1 preflight also
  passed idle/no reservation at 8,104,771,584 bytes free. Neither worker is
  currently reserved; no further task is in flight.
- Two early runworkload shell/guard attempts failed before the native adapter
  created a `.started` receipt. The final attempt explicitly rebound
  `FS_DIR`, `CL_DIR`, and `PATH` to the stage's pinned worker-2 FireSim root;
  the adapter then required the fresh receipt at its canonical `preflight.json`
  path. No accepted image, driver, bootbinary, base rootfs, or protected
  trigger helper was changed.
- **Next:** use the original portable source to prepare another genuinely
  standalone simple kernel (for example s111) with scalar-only and GCC
  auto-vectorized builds, no explicit RVV reference, same-size inputs, and an
  independent full-array oracle. Screen locally first, then use one freshly
  admitted worker for a distinct hardware sample. Keep TSVC-RVV as the
  standardized suite until several corresponding kernels provide comparable
  evidence; investigate the whole-suite selector/harness independently.

### Recovery checkpoint: original portable TSVC s000 reached the platform panic (Dec 4, 2026)

- **The first original portable-C TSVC hardware attempt did not execute its
  kernel.** Fresh sample008 was constructed with the locked accepted rootfs,
  passed image verification and infrasetup, then dispatched once. UART showed
  `Kernel panic - not syncing: Fatal exception in interrupt` at about 0.368 s
  guest uptime. It had no FireMarshal workload-dispatch marker and no
  `TSVC_ORIGINAL_PROGRESS` marker, so neither scalar nor auto-vectorized s000
  reached `main`. This is not evidence for or against the original kernel or
  TSVC-RVV's selector; it points to a common pre-workload guest/platform
  failure. Do not retry this consumed stage.
- Exact private stage suffix: `tsvc-original-s000-worker1-sample008-ff0ccc8e0`;
  workload `saturn-generic-c-328bd805f400015874d70df9`; image
  `328bd805f400015874d70df98352fbe32661d450bed615bb854bf7334c96af7d`; plan
  SHA-256 `8e24e8525f52575ad27401a4f8d3f53099a1a770251f2b6c2e5134dd04023fbc`.
  The run completion receipt records return code 1. The UART SHA-256 is
  `30a7f76fd76f991e9ec7d1936a8807308a878771ee52554b409da27349650b34`, the
  failure receipt SHA-256 is
  `5880ab994ac5905d8469bd29478e1796bc3b9436769e1812c8a1cfb2fab7fa89`, and
  the private two-file compressed archive SHA-256 is
  `ee96fa2973521869a19ce5e097818f3a2efa037cc4285b91e74cf92dac43bcb0`. The
  archive was decompressed and both member hashes matched. FireSim manager log
  SHA-256: `6a9e499508544a6dc602e9a455898390c8f4691382f1a722a71a93bd9980b85a`.
  Raw UART/log and complete receipts remain in the private manager stage/run
  directory; no raw output is committed.
- The job-bound failure helper matched exactly one driver for the admitted
  workload and captured UART before SIGTERM. Fresh worker-1 postflight then
  verified idle/no reservation, accepted AGFI/driver/SDK unchanged, with
  `8,104,792,064` free bytes. A fresh worker-2 preflight could not run because
  its old isolated source lock fails source-status validation before querying
  worker liveness. No worker-2 task was started; treat its current availability
  as unverified.
- Original C remains a cleaner compiler diagnostic than the TSVC-RVV multi-
  kernel harness: s000 scalar has no RVV instructions, stock GCC emits RVV,
  and both pass full-array QEMU correctness with identical inputs and
  iteration count. But original C has **not yet executed on target**, so keep
  TSVC-RVV as the standardized suite and do not attribute its previous
  failures solely to explicit reference intrinsics or kernel selection.
- Important confound: sample008 used the restricted `locked-rootfs-overlay-v1`
  builder. Earlier successful generic-C workload runs used the inherited
  FireMarshal path. Therefore this panic is not evidence that all generic-C
  images fail; compare rootfs manifests, startup files and overlays against an
  exact successful generic-C image before selecting another guest-construction
  path.
- Rootfs inspection narrowed that comparison: sample008's trap was an illegal
  instruction in kernel `do_raw_spin_unlock+0x88` while PID 60 (`rcS`) ran, at
  guest uptime 0.368 s, after the FireSim root device was remounted and before
  any workload marker. Against successful worker-2 DIV/REM sample 002, both
  1-GiB images use the same bootbinary and byte-identical `/etc/inittab`,
  `rcS`, `S10mdev`, `S99run`, and `/bin/busybox`. The exact file digests are in
  `hardware_review/tsvc-rvv-pilot/original-portable-tsvc-diagnostic-20261204.md`.
  The workload runner/manifest and full image hashes differ; the samples also
  ran on different workers. This narrows away startup-script/BusyBox content,
  but does not distinguish worker-specific from intermittent kernel/FireSim
  behavior. Do not attribute it to the portable C kernel or TSVC-RVV selector.
- The failure archive is under the private sample008 stage as
  `failed-run-evidence.tar.gz`; raw run UART/log remain private beside the
  stage and worker result. This exact failed guest has not been deleted from
  the worker cache because the generic-C path has no stage-bound failed-image
  cleanup verifier yet. Worker free space is adequate for the current bounded
  diagnostic, but add/reuse a fail-closed cleanup path before staging another
  large guest there.
- Focused delegation still fails at session persistence (`failed to persist
  spawned agent relationship`); the two previously finished agents could not
  inspect artifacts because their execution host was unavailable. No
  independent result is claimed. Continue local portable-TSVC source and
  harness checks, and platform analysis in parallel; do not dispatch another
  target until there is a concrete change or verified known-good boot path.
- A bounded read-only audit resolved worker-2 source-status mismatch to one
  missing exact retained ID, `saturn-generic-c-158f9a1c962acc63a048b18e`. Its
  stage `direct-strided-entry16-eval-v1-worker2-sample001-ab3ca59` has plan
  SHA `494e42cffd6b7a6072e44483c080f79a9d7951502fc7e96d0bf1a9813df78fe7`
  and was staged but never built or run. The `22b...` descriptor was already
  retained; the other generated IDs map to previously retained exact stages.
  The new retention is descriptor/README-only source audit, not execution
  authorization. After pushing it, refresh the isolated manager package and
  require fresh worker-2 preflight. If admitted, a new worker-2 s000 run would
  be a separate-worker diagnostic, never a retry of consumed sample008.

### Recovery checkpoint: original portable TSVC s000 / worker cache recovery (Dec 4, 2026)

- **Original portable TSVC remains the current diagnostic focus.** The exact
  upstream s000 kernel was isolated from the original portable archive; its
  scalar-only ELF has no RVV instructions and the stock GCC ELF contains
  compiler-generated RVV. Both pass the full-array oracle in QEMU. This is
  compiler/correctness evidence only; no original portable TSVC kernel has yet
  run on Saturn, so TSVC-RVV remains the standardized suite for now.
- **The first s000 hardware stage did not reach the guest.** Consumed stage
  `tsvc-original-s000-worker1-sample007-e04ffbd30` passed image verification,
  but FireSim `infrasetup` stalled copying its accumulated worker cache and
  was stopped under the existing low-space/no-progress guard. No `runworkload`
  was dispatched and no benchmark result exists. Preserve the stage and stop
  receipt; any later attempt requires a fresh unique stage.
- **Worker 1 cache space was recovered safely.** Two stale 2-GiB SPEC image
  cache entries had no matching current FireSim descriptor, manager incoming
  bundle, or private-stage copy. Their `rsyncdir` and slot copies matched by
  SHA-256. One copy of each was archived and member-hash verified on scratch
  before removing the four exact worker copies under the worker lock. The
  private archive and deletion manifest are in
  `storage-backup/worker1-stale-spec-images-20261204/`; archive SHA-256 is
  `f1723803ca8f5a78c9ae0c1ee9cf9ac3308528f98c933e908bb2335488c2a013`.
  Worker 1 had 8,358,985,728 bytes free after cleanup. No accepted hardware
  artifact or unique trace/UART evidence was modified.
- **The consumed sample is retained for source audit only.** Its exact generic
  descriptor ID is now in the bounded consumed-stage list; tests continue to
  reject any other untracked descriptor paths. The generic-C lane test suite
  passes 71 tests.
- **Delegation remains unavailable.** A focused subagent start failed while
  persisting its relationship. No independent review is claimed. Home NFS was
  observed at roughly 435 MiB free (rounded to 100% used); research/build data
  remain untouched. Continue with direct, bounded work and inspect disposable
  caches separately before cleanup.
- **Next:** commit/push the exact consumed-stage retention change, refresh the
  manager-side canonical package without changing the shared dirty root, then
  create a fresh s000 stage. Require fresh formal preflight and the reviewed
  locked-rootfs image-only action graph. Monitor infrasetup bytes/free space
  and actual guest `main-entry`/kernel markers; do not treat simulator
  heartbeat as workload execution. If s000 completes, compare original
  portable scalar and GCC-autovectorized roles on Saturn, then add another
  original portable kernel such as s112. Continue TSVC-RVV diagnosis
  independently.

### Current recovery checkpoint: locked-rootfs s000 image path under local validation (Dec 4, 2026)

- **Original portable TSVC s000 is a valid differential diagnostic.** Its
  source loop `X[i] = Y[i] + 1` and TSVC-RVV `s000` loop `a[i] = b[i] + 1`
  have the same operation, extent (32,000 FP32 elements), 20 outer-loop
  executions, and deterministic input values (`1+i` and `2+i`). The isolated
  original-source ELF has no runtime kernel selector, no unrelated kernel
  linkage, and no explicit RVV reference path. The scalar build has no RVV
  instructions; stock GCC auto-vectorizes it. Both pass the full-array oracle
  in QEMU. This supports using the original portable source as a clean
  diagnostic harness, but QEMU is not evidence that it boots more reliably on
  Saturn.
- **Exact stage and live admission:** manager stage
  `tsvc-original-s000-worker1-sample001-aba2a06d9`, workload
  `saturn-generic-c-6f9b355b17e28802e3246f1f`, plan SHA-256
  `5fa5a9cdb3b8a23f2c1cb6697f2b52e434392a1fb28f26ce022455b94c528bbc`, was
  installed and passed `verify_stage`. Worker 1 passed a fresh read-only
  preflight (receipt SHA-256
  `28129c0eb94f4a647aa968b192e5bdec0c680b39455e2949b3c37fb14b8ed4ef`): idle,
  accepted AGFI/driver, 3,893,456,896 bytes free. No image construction,
  infrasetup, or task dispatch occurred. Worker 2's isolated lock was rejected
  by source-status validation before its live worker was queried; its current
  liveness is therefore unknown. A bounded manager process check found no
  FireSim, FireMarshal, or QEMU task process.
- **The inherited construction path is blocked by a real protected-base dependency.** FireMarshal
  read-only `doit info` for `br-base.img` reports status `run` because seven
  previously recorded file dependencies disappeared: `S10mdev`, `S40network`,
  `rcS`, network interfaces, the BusyBox web page, and `trigger/start` plus
  `trigger/end`. The graph also lists `br-base.img` as a target. Although the
  base `host-init.sh` command's `make -q -C trigger` is a no-op, executing the
  current normal `marshal build -I` path would still rewrite the accepted
  `br-base.img`. **Do not run it.** This is a FireMarshal construction-path
  blocker, not a TSVC kernel or compiler failure. Preserve this installed
  stage and descriptor; do not repair dependencies in the shared FireMarshal
  tree or retry its build.
- **The initial bounded workaround is committed as `1feac60be`; a tested
  follow-up is in progress.** `locked_rootfs_image.py` constructs a
  leaf FireMarshal config with the platform-locked `br-base.img` as an
  input-only file, validates the resolved action graph, and provides a
  `--plan-only` mode that executes no build action. Stage identity binds the
  mode, builder hash, and accepted rootfs hash; this mode is restricted to the
  original portable s000 contract. Tests cover protected-base and task-dep
  rejection. The complete generic-C lane suite passes 70 tests locally.
  Manager FireMarshal inspection showed the platform-locked Chipyard worktree
  has an empty FireMarshal submodule directory. The builder now derives
  FireMarshal from the accepted rootfs and verifies its HEAD against the
  platform-pinned Chipyard gitlink. It uses FireMarshal `ConfigManager` to
  retain the normal distro run-script builder, strips inherited host-init,
  kernel, firmware and trigger-file actions/inputs, and redirects image and
  mount outputs into the private stage. Its `--plan-only` mode still runs no
  doit actions. These latest changes pass local tests but are not yet
  committed or used for construction.
- **Fresh stage generated but superseded before construction.** The updated
  source-status list admitted the exact completed entry16 descriptor and the
  `142ebb0a4` package verified the bundle and platform. A fresh sample-003
  stage was generated with plan SHA-256
  `c277a748dc3fd14bd3465cc49dddb66a985cae430cfa394feae090f28c75854a` and
  workload descriptor SHA-256
  `fbee558201e3eaaaf26023bfecab12d47f47a22ba1d0f7b5b9738d6458bbdc08`.
  The rootfs/bootbinary hashes match the accepted lock. The stage uses the
  preceding builder hash, so preserve it as superseded and create a new unique
  stage after committing the corrected manager package. It was not installed
  into FireSim, built, or dispatched.
- **Latest plan-only attempt stopped before FireMarshal initialization.** On
  sample-004 (`589becab3faac0a07ee3169313cda8b1e1bbceca85d33efb3c6e5cc2d40d2da8`),
  the builder looked for `chipyard_root` at the top level of the stage plan;
  the verified platform lock stores that path inside the platform record.
  The lookup raised `KeyError` before the FireMarshal graph was loaded. No
  image action ran and no accepted artifact changed. The zero-byte plan-only
  output is preserved. The code now reads the root from the verified platform
  lock; use a new stage after publishing this correction.
- **Sample-005 plan-only reached FireMarshal task generation, then rejected a
  hidden inherited binary dependency.** `ConfigManager` correctly loaded
  `br-base`, but `use-parent-bin=true` caused `addDep` to request `base-bin`
  even though this guest only runs an inherited-distro script. The exception
  occurred while constructing the graph; `DoitMain.run` was never called, no
  image was built, and accepted hashes were untouched. The output file is
  preserved. The leaf config now forces `use-parent-bin=false`, with a local
  regression test. This version is not yet committed or tested on the manager;
  preserve sample-005 and use a new stage after checkpointing.
- **Sample-006 passed the first manager plan-only graph validation.** Plan SHA
  `19e81ee7099d1f0c5e2c7956c76702650a7aab07e35c8df8f366d5e2ff1a9b15`, image
  ID `2350ec6c0e381b2a618f0c1df652b7f58cef26b570171a3553a2cbeeb625f3cf`, and
  plan-only receipt SHA
  `3fa67743504056f91e1f3289f29b79885f0fcc5cff3bc3df809b693e50faaab2`. The
  action target had no task dependencies; the accepted rootfs was an input,
  not a target; FireMarshal HEAD matched the pinned gitlink
  `21119e5ce922ff9302f0bc9d2d7349c77f7ac064`; and accepted rootfs/bootbinary
  hashes remained `593aacae…b9c4ee5c` / `dbdf30ca…9673eb8`. No image action
  ran. After this pass, local validation was tightened to bind the lazy
  `fileDeps` scan to the exact staged overlay and report FireMarshal's
  unreferenced helper task. Sample-006 uses the older builder hash; preserve it
  as plan-only evidence and use a fresh stage to test the stricter receipt.
- **Next manager gate:** use a new unique stage with
  `image_build_mode="locked-rootfs-overlay-v1"`; run only `--plan-only` first
  on the manager's pinned FireMarshal checkout. Inspect its graph, exact
  FireMarshal commit, stage/descriptor/platform hashes, base-rootfs hash, and
  target path. Continue only if it has exactly the new workload image as its
  sole output target, no task dependencies, and the accepted base rootfs only
  as an input. Then run the guarded builder, verify image and accepted
  bootbinary hashes, obtain fresh preflight, and dispatch one paired
  scalar/stock s000 pilot. Do not modify accepted artifacts, old stages, or
  the FireMarshal dependency tree.
- **Source-status mismatch was isolated.** The pinned worker-1 FireSim tree
  had exactly one unrecognized generic-C descriptor pair:
  `saturn-generic-c-8a5d13f1a35ed1177e8ece7f.json` and its `README`. These map
  to the completed `direct-strided-entry16-eval-v1` worker-1 sample 000:
  stage plan SHA-256 `9128f7454ca5963c7bc65bc53a7b23ec0f425076aaa4bf9129ba470612b1a6a3`, image receipt
  `346e59ba14bd07572eaeba555695beaf3875659217c4b677995e59b29bba9b61`, and
  clean workload completion `9586e0c912dade6752ddfe133ce08f051a57a71f7d4e8a87349b262824d9bae2`
  with return code 0. Only this exact historical ID is being added to the
  source-status retention list. It permits descriptor/README audit only,
  never image construction or retry. The other observed source entries pass
  the existing exact-path filter.
- **Home recovery:** Home was completely full. With no active Coursier/Java
  process, the 463,925,544-byte, 5,856-file Coursier cache was copied to
  `/scratch/trazzaque/Corey/storage-backup/coursier-cache-20261204/`, verified
  against a per-file SHA-256 manifest and archive, then moved out of Home. The
  original cache path is a symlink to the verified scratch copy. Archive SHA is
  `c0414e44c1e904d21babdbd11ab7c7e61cd157c9ec5e25dd1af54564ef2f9254`; source
  manifest SHA is `7462997e6dd77fc5da8aa09b4a15a4e78f4482b03abbd4241fd5b4d0baaa0183`.
  Home now reports 467,861,504 bytes available (about 446 MiB); `df` still
  rounds usage to 100%. This makes storage pressure a plausible contributor to
  session persistence problems, but does not prove it caused the previous
  agent-host failures. No Codex session, database, authentication file, or
  research artifact was touched.
- **Continue:** after the new guarded image-only path is implemented and
  validated against the manager's exact action graph, proceed with original
  portable C kernels as a minimal diagnostic track. Keep TSVC-RVV as the standardized evaluation suite until target
  execution shows that the original path is more reliable and broader kernel
  coverage is established. Keep panic/TraceRV investigation parallel; do not
  let it block this or other safe cost-model experiments.

### Recovery checkpoint: original portable TSVC s000 (Dec 4, 2026)

- **Original C source obtained:** downloaded the Internet Archive capture of
  the portable TSVC `TSVC.tar.gz`, SHA-256
  `16eab09e049c397c8f8f8ec1ac00df0e620c185b82c7549ea8e59de71506d785`.
  Its original `tsc.c` SHA-256 is
  `198f1dde8ef609f4404045980c1f748bd5a4f0fde786644ee0ef76f417aa238b`; the
  extracted original s000 function SHA-256 is
  `4e3f9bfb8721ccdfecc6a243c7db5d81b53b786f8e49a55fafc9b03d9090674e`. This
  is distinct from the updated TSVC-2 C source and TSVC-RVV.
- **Standalone original s000 built and QEMU-correct:** scalar-only ELF
  `5cb3478ed3ac45047fa81fc938f76bb9dfcee9b4d75962c60dfa1eb73a513aee`; stock
  autovectorized ELF `5212967bd96aad1f40dd79ee446ab02dbb9c4dcbfdf722d375a805d6e5adb6a0`.
  The Saturn-tuned build has the same SHA as stock, so only scalar and stock
  roles belong in the target bundle. The kernel loop is original `X[i]=Y[i]+1`
  over LEN=32000 and outer count 2*10; initialization matches TSVC-RVV's
  deterministic s000 input. Scalar disassembly has no RVV; stock emits
  `vle32.v`, `vfadd.vv`, and `vse32.v`. All QEMU roles match full-array FNV
  `72cd2ffe2c0e38af`, mismatches zero. QEMU cycles are not performance data.
- Fixed contract is
  [`tsvc-original-s000-v1.json`](microbench/generic_c_lane_v1/tsvc-original-s000-v1.json)
  (manifest SHA-256
  `1c294846dbe4f68383dea1350413eec7d620c54c72381cc2f02f849a72fbbc0e`). The
  private exact bundle and build/QEMU evidence are under
  `/scratch/trazzaque/Corey/tsvc-original-s000-bundle-20261204/` and
  `/scratch/trazzaque/Corey/tsvc-original-s000-build-20261204/`. Archive/source
  and extracted standalone code retain the upstream license. Adapter parser,
  manifest source hashes, exact per-role progress, and focused tests now cover
  this contract; full generic-C lane: 65 tests pass.
- This isolates the benchmark body from TSVC-RVV's multi-kernel selector and
  explicit `_ref` paths, but has **not yet been run on FireSim**. Manager SSH
  succeeded and showed no active FireSim/runworkload/infrasetup process. That
  was a read-only manager check, not worker preflight. Do not stage until this
  code is checkpointed/present in the manager's reviewed source path, then run
  fresh strict preflight and use only the existing guarded generic-C path.
- **Home storage is exhausted:** NFS Home reports 60 GB used, 0 bytes free at
  the start of this checkpoint. `.codex` accounts for about 16 GB; session
  directories include many 100–280 MB rollouts. Some recent rollout files have
  live writer lockfiles, so no session file or database was moved/deleted.
  The full-home `du` audit was stopped to avoid an expensive NFS traversal.
  Cache inspection found about 870 MB under `.cache`; standard `pip cache purge`
  and `ccache -C` only recovered about 1.2 MB. An attempted exact removal of
  replaceable model/package caches was rejected by command review, so nothing
  from those directories was deleted. Large completed histories need exact
  active-session mapping and archive verification before any proposed removal.
  Until more space is recovered, avoid Home writes and new subagent creation.
- **Current focus:** refresh read-only worker admission, run original s000 only
  if the exact existing stage/image guards pass, and use its phase markers to
  compare actual guest benchmark progress against the prior TSVC-RVV behavior.
  Continue TSVC-RVV debugging independently; this one kernel is not grounds to
  replace TSVC-RVV as the standardized suite.

### Active checkpoint (Dec 4, 2026, after TSVC batch QEMU validation)

- **Prepared a new fixed generic-C batch from the original TSVC-RVV kernels:**
  `s000`, `s112`, and `s122`, each paired with the suite's explicit `_ref`
  selector. The four roles are scalar, stock-tuned GCC, Saturn-tuned parent,
  and profitability bypass. No evaluation kernel was hand-vectorized. The
  batch supplies main/init/kernel start+completion markers outside the timed
  function; it avoids a concurrent CPU monitor and rejects a nonzero monitor
  interval. Contract and harness patch are
  [`tsvc-validation-batch-v1.json`](microbench/generic_c_lane_v1/tsvc-validation-batch-v1.json)
  and [`guest-progress.patch`](microbench/compiler_kernels_c/tsvc_validation_batch_v1/guest-progress.patch).
- **All 12 exact marker-enabled ELFs passed the current QEMU screen.** Each
  process exited zero, emitted the full ordered progress sequence, and its
  primary checksum matched its same-binary `_ref`. QEMU is correctness-only;
  its cycle outputs are retained privately, never treated as performance.
  Sanitized result:
  [`tsvc-validation-batch-v1-qemu-screen-20261204.json`](hardware_review/tsvc-rvv-pilot/tsvc-validation-batch-v1-qemu-screen-20261204.json).
- The rerun surfaced compiler-role checksum drift in TSVC's `sum1d` checksum
  helper: `objdump` shows scalar code in the scalar role and vector code in
  stock/Saturn/bypass. Cross-role delta is at most 6.63 ppm on these fixed
  inputs. The contract now pins exact role-specific checksums, requires
  primary/reference equality within each role, and applies a frozen 10 ppm
  cross-role screen. This remains checksum validation, not full-array
  equivalence, and is a limitation to revisit before declaring correctness
  coverage complete.
- The generic-C focused/full lane suite passes **62 tests**; Python compile,
  diff whitespace checks, exact bundle member/hash verification, and all QEMU
  role/reference/progress checks pass. Private bundle manifest SHA-256 is
  `818422c588f421923910445c919c172e898712108a2a7c796148e80295c0b1ee`.
- **Hardware has not been staged or dispatched for this batch.** A bounded
  manager check at 18:49 UTC found no FireMarshal, FireSim or QEMU task process.
  Latest worker idle receipts remain historical (worker1 3.89 GB free and
  worker2 7.73 GB free, both older than the current batch); they are not fresh
  admission. Before install/build/dispatch, create a unique plan, refresh the
  strict per-worker preflight, and inspect source-status admission. No manager
  or worker state was changed in this checkpoint.
- Requested independent subagent audits could not execute: the agent runtime
  reports `codex-code-mode-host` unavailable. A and B were retried and returned
  the same limitation. No independent timeout, s114, platform/TraceRV, cycle
  methodology, or TSVC selection audit is claimed. Continue those audits
  directly while the bounded batch moves through admission; do not rerun the
  consumed long TSVC stages.
- **Next:** finish the exact bundle and stage-plan verification, refresh formal
  preflight, then run a short, bounded target batch only if the generic-C
  adapter admits it without protected rebuilds. Preserve markers and per-role
  correctness; report cycles as exploratory until the counter-boundary audit
  and independent-boot repeatability pass. Continue short TSVC validation
  kernels rather than waiting on s114/s2102/s31111.

### Active checkpoint (Dec 4, 2026, 18:10 UTC)

- **The entry=16 coefficient pilot completed on two independent workers.** Both
  matched boots passed all six kernel correctness cases for parent/entry8/entry16,
  emitted 30 rows per role, shut down cleanly, and passed idle postflight. The
  1x/2x/4x target counter scale gate passed on both. At stride-176 N=32/N=48,
  entry16 raw median `rdcycle` was 20.7%/19.6% below parent; entry8 was
  4.0%/2.8% above parent. Entry=16 is still an experimental candidate:
  target-cycle semantics are not fully certified, the role order was fixed, and
  the microbenchmarks are small/hot-cache. Direct-store controls remained near
  parity. This is not a stock-GCC comparison or an application result. Full
  hashes, raw evidence pointers and caveats are in
  [`direct-strided-entry16-two-worker-results-20261204.md`](hardware_review/characterization/direct-strided-entry16-two-worker-results-20261204.md)
  and its JSON companion.
- **CHIA completed a substantive follow-up proposal.** It consumed the exact
  result, local compiler decision trace and prior proposal, and proposed entry
  cost 16 as a bounded numeric candidate with N=40/reversed-order falsifiers.
  Coordinator review retains this value for further testing but does not
  promote it to integrated/default. Proposal and review:
  [`saturn-proposal-20261204t180229z-2796c1be.json`](hardware_review/characterization/saturn-proposal-20261204t180229z-2796c1be.json)
  and its review note.
- **TSVC-RVV is now the primary evaluation benchmark.** Using the existing
  pinned `pilot10` ELFs from upstream commit `70718d5eaf03e8112be95d1f7439f81278f13881`,
  QEMU ran five original kernels (`s000`, `s1111`, `s112`, `s122`, `s31111`)
  and their `_ref` selectors across scalar, stock, Saturn and bypass roles.
  Every primary/reference pair and cross-role checksum matched. QEMU cycle
  output was discarded as timing. Raw private files are under
  `/scratch/trazzaque/Corey/tsvc-first-kernel-screen-20261204/`; sanitized
  result and kernel split are checked in at
  [`first-kernel-qemu-screen-20261204.md`](hardware_review/tsvc-rvv-pilot/first-kernel-qemu-screen-20261204.md)
  and [`TSVC_EVALUATION_SPLIT_20261204.json`](TSVC_EVALUATION_SPLIT_20261204.json).
- **Evaluation split frozen:** calibration kernels are s114/s2102/s31111/s116;
  validation kernels are s000/s1111/s112/s122; target-held-out kernels are
  s242/s4115/s323/s313. The complete static screen already exposed all these
  sources and diagnostics, so “held out” means no target-cycle calibration
  after the split, not unseen compiler/source data. The first QEMU screen counts
  as validation only.
- **Delegated failure-analysis agents could not start.** `spawn_agent` failed
  while persisting agent relationships (thread-store I/O error). No independent
  audit is claimed. Continue the timeout, s114 correctness, platform/TraceRV,
  methodology, and TSVC selection analyses directly; retry delegation only if
  the agent host becomes available.
- **Workers:** last read-only idle postflight after the two pilot runs recorded
  worker1 idle/3,893,694,464 bytes free (receipt
  `9a1d3485…24fa04`) and worker2 idle/7,732,322,304 bytes free (receipt
  `21b42e6a…6948b`). The 300-second receipts have expired; refresh both formal
  preflights before any next stage. Worker1 has limited disk headroom, so audit
  exact disposable staged copies before its next image sync. No task is
  currently running.
- **Immediate next work:** (1) use the existing TSVC source/selector and generic
  C lane to run a small correctness-gated target batch on kernels outside the
  previous failures; use guest role markers plus process CPU ticks, never
  simulator heartbeat as workload progress; (2) retain `fence iorw,iorw` and
  completion/oracle checks in the measurement contract; (3) evaluate distinct
  compiler decisions across the frozen validation set and prepare numerical-only
  and integrated CHIA roles under matched flags; (4) continue the old timeout
  and s114 investigations in parallel without replaying consumed stages.
  SPEC stays secondary until TSVC coverage and cost-model effects are clearer.

### Active checkpoint (Dec 4, 2026, 16:54 UTC)

- **Entry-cost sensitivity is now a fixed, locally validated candidate.** The
  new `direct-strided-entry16-eval-v1` contract compares Saturn parent
  entry=0, entry=8, and CHIA-proposed entry=16 on N=24/32/48. It includes
  1024-byte direct-store controls and 176-byte read/write kernels, 128 calls
  per sample, five alternating trials, full output oracles, and a pre-timing
  1x/2x/4x target-cycle gate. Exact source, compiler, and ELF identities are
  in its manifest and local validation record. QEMU passes all six correctness
  cases for all three roles at VLEN=128 and 256; QEMU fails the scale gate and
  emits zero timing rows, as expected. No target timing is claimed.
- The generic-C lane's **60 tests pass**, including strict counter-gate parsing
  (correctness-only on gate failure) and exact source/bundle checks. Bundle
  manifest SHA-256 is `164e486a5fe0c841dc06b506480b99c83a7ec4e1a73ad66d2a865f6366d27547`.
  The private bundle remains on scratch; raw QEMU outputs are not committed.
- **Live hardware state:** strict read-only preflight passed both workers at
  16:53 UTC. Worker1 is idle with 6,083,366,912 bytes free; worker2 is idle
  with 9,922,301,952 bytes free. Manager receipt hashes are
  `a5bbdff50a056dfadcb3e869fa96ec77c45c4f17b5e9620213949d4f0f5fcc13`
  and `209b8e83e96af9e9a862f09ef5c3cc30a901c8cd87302d12bf0bc45e123be435`.
  They expire after 300 seconds and authorize no image or task operation.
  No stage, image build, lease, or hardware task has been created for this
  contract. Host identity was verified against the recorded ED25519
  fingerprint `SHA256:u0sG2Ieo5O8CDVshnLRm3sYP5DeMH7Jjnc7Ep8KKVSs`.
- **Next gates:** push this fixed contract and local evidence, then stage a
  fresh unique worker-bound plan through the reviewed generic-C adapter. Admit
  only the exact generated workload descriptor, verify the manifest/ELFs and
  accepted image binding, and obtain fresh preflight immediately before any
  task. Do not reuse old VLS/TSVC stages. If the target scale gate fails, retain
  correctness only and do not launch or interpret performance rows.
- Two subagent review attempts remain blocked by unavailable execution hosts;
  no independent review is claimed. The existing s114/TraceRV and panic
  investigations remain separate from this kernel experiment.

### Active checkpoint (Dec 4, 2026, 16:40 UTC)

- **CHIA consumed new application and multi-mechanism evidence.** The existing
  proposer was run with hash-bound direct-strided target/local results,
  DIV/REM and reduction records, and corrected NAB compiler feedback. Proposal
  [`saturn-proposal-20261204t163041z-1c5eeb0d.json`](hardware_review/characterization/saturn-proposal-20261204t163041z-1c5eeb0d.json)
  repeated entry 0 to 8 and misstated target trip counts: its cited holdout
  covers N=24 and N=48, not N=8/16/32. The exact proposal and review are
  preserved; it is rejected as redundant. The evidence and correction were
  sent through CHIA again. CHIA revised to entry 8 to 16 at N=32/N=48 in
  [`saturn-proposal-20261204t163510z-ee71f099.json`](hardware_review/characterization/saturn-proposal-20261204t163510z-ee71f099.json).
  This has a real local compiler decision contrast but no target data; retain
  it as an exploratory candidate, not a selected coefficient. Review records
  state the unresolved N=32 regression risk and cycle-validation gates.
- **Application result remains negative for codegen differentiation.** The
  corrected-tune NAB parent/integrated pair is QEMU/specdiff correct but
  byte-identical. Direct-strided entry changes 23 cost records without
  crossing a compiler decision; DIV element cost has no observed NAB effect.
  Corrected MCF parent/integrated are also byte-identical, and MCF's hot
  pbeampp scan cannot be costed because its trip count is unknown. Therefore
  neither application currently offers a valid target performance contrast
  for integrated V2. Full identities and limitations are in
  [`SPEC_APPLICATION_EVALUATION_20261204.md`](SPEC_APPLICATION_EVALUATION_20261204.md).
- **Next bounded performance candidate:** make a fresh fixed generic-C
  contract for entry8 versus entry16 on stride-176 N=32/N=48, retaining N=24
  and direct-store negative controls. Reuse the exact source and compiler,
  verify all outputs and target cycle scaling/completion first, then measure
  only distinct ELFs. N=48 is the main entry16 hypothesis; N=32 tests the
  vector-regression risk. This is a coefficient-calibration test, not evidence
  for a new mechanism. No stage, image, or worker task has been created in
  this checkpoint.
- **Workers:** the last fresh read-only preflight at 16:08 UTC found both
  workers idle with adequate disk, but its 300-second receipts are expired.
  No worker operation has occurred since that preflight. Re-run the current
  strict source-bound preflight before any staging or dispatch; do not treat
  the historical idle status as current.
- **s114/TraceRV remain parallel engineering issues.** The compiler-generated
  issue3 mismatch and scalarized issue4 pass are reproduced, while explicit
  RVV/partial-tail controls pass only their bounded cases; no cause has been
  identified and no timing is valid. Historic s114/s2102 long runs have no
  guest-entry proof and remain unknown outcomes. TraceRV transport smoke
  reached the guest but failed trace validation; it does not establish a
  fetch-cause diagnosis. Preserve these findings without blocking unrelated
  kernel experiments.
- Two delegated independent application reviews could not execute because
  their execution host is unavailable. No peer review is claimed; continue
  direct coordinator review and retry delegation only for a bounded,
  independent task when the host is usable.

### Active checkpoint (Dec 4, 2026, 16:20 UTC)

- **Corrected-tune NAB local comparison is complete.** Parent and integrated V2
  were rebuilt with the same existing GCC snapshot, both with the final
  Saturn tune. The test ELF SHA is
  `fd9edc3d8581ce7de4ef0abdc0026c66800c8f8f15827ca03858fe1701256084` for
  both roles. QEMU execution passed the official `specdiff` test oracle. The
  entry=8 profile changes 23 vector-strided cost records across 11 source
  sites, but no profitability decision or instruction changes; DIV element=4
  has no observed NAB trace effect. Do not dispatch duplicate parent/integrated
  roles. Full compiler/cost/output identities are in
  [`nab-saturn-tune-codegen-20261204.json`](hardware_review/characterization/nab-saturn-tune-codegen-20261204.json).
- Corrected MCF parent/integrated likewise share one ELF; their 11 vectorizer
  dumps are identical after normalizing allocation-dependent pointer values.
  MCF's ~309M-iteration pbeampp arc scan is rejected because the loop trip count
  cannot be computed, before profitability costing. The old gcov input is not
  fully manifest-bound, so this is directional workload screening, not a
  cycle-share estimate.
- These application screens show the current integrated coefficients do
  reach NAB compiler cost records, but do not change either MCF or NAB test
  binaries. This means there is no app-level performance delta to measure for
  these exact candidate pairs. It does not establish application speedup or
  regression. Feed this result to CHIA and seek a decision that affects a
  reachable, consequential loop; use separate held-out kernels for calibration.
- **The corrected Saturn application role remains inadmissible** until an
  actual reviewer approves the exact composite model patch identity for the
  strict schema-2 bundle. The old Rocket-tuned role artifacts remain historical
  and are not Saturn-cost-model results. No verifier or admission check was
  relaxed.
- Last formal read-only preflight passed both workers idle at 16:08 UTC with
  accepted AGFI/driver/SDK. Its 300-second receipts have expired. The
  coordinator has not staged or dispatched a task since that check. Refresh
  immediately before any future worker operation; no task is authorized by an
  expired receipt. Worker1/2 space then measured 6,083,416,064 / 10,000,039,936
  bytes available.
- **Next:** get an independent review of the exact composite model snapshot;
  in parallel continue a short target experiment that has a distinct ELF and a
  fixed contract. CHIA should receive the N=32 entry16 local threshold result
  and this NAB result (cost records changed, ELF unchanged) as explicit
  follow-up evidence. Application cycles remain unmeasured and the target
  cycle protocol is still exploratory pending scale/completion controls.

### Active checkpoint (Dec 4, 2026, after 15:58 UTC)

- **Fresh read-only preflight renewed at 16:08 UTC from the exact canonical
  verifier files.** Both accepted workers are idle on the accepted AGFI,
  driver, shell and SDK. Worker1 has 6,083,416,064 bytes free; worker2 has
  10,000,039,936 bytes free. Receipts are manager-private under
  `/tmp/saturn-preflight-current-20261204/receipts/`, SHA-256
  `0f39a12b95d0552d553b4edc4e4b184c3fb89e4be85f0705a6c8ab286dc11c8a`
  (worker1) and
  `94726537d1cca7c43e97f26a32b2edb5ff62ed188d954f84dafa8bd4971b8a01`
  (worker2). They expire after 300 seconds. The manager-side isolated package
  was staged from exact checked-in verifier/allowlist hashes; the previous
  15:58 package had stale module/allowlist digests and was not reused. No
  descriptor, image, lease or task was changed.
- **Application bundle gate is now specific:** the existing stock and
  numerical-only MCF bundles pass strict local schema-1 intake and preserve
  valid controls. The corrected Saturn-tune MCF ELF is QEMU-correct, but has
  no schema-2 bundle bound to the exact composite model snapshot. The existing
  memory-model review record is `independent-source-review-passed`, while the
  strict bundle validator requires a review record with status `approved`
  bound to the exact patch hash. Do not fabricate that status, claim the
  historical Rocket-tuned bundles are Saturn-aware, or weaken intake. The
  immediate work is to obtain a real independent review of the exact model
  identity/patch and then package the corrected ELF; stock/numeric pilot
  preparation can proceed separately if new exact stage IDs and plans pass
  their gates.
- Focused generic-C adapter regression suite passed **59/59**. All staged
  execution remains blocked on exact workload/stage admission; no hardware
  workload was dispatched in this checkpoint.

- **Application provenance correction:** a source audit found that the earlier
  MCF parent and integrated-V2 role-3 build receipts use `-mtune=rocket`.
  GCC's `riscv_saturn_tune` gate therefore left the Saturn-only memory and
  DIV/REM cost hooks inactive. Those historical builds are not Saturn-model
  application evaluations. Their previous startup/input failures remain
  preserved as failed attempts; none produced valid performance data.
- A distinct corrected MCF test build appends
  `-mtune=saturn-refv256d128` to the same GCC wrapper/flags. Corrected parent
  and integrated-V2 ELFs are byte-identical
  (`c61c287d73a87f9916d7e419770bcb4f59b53f439b19d3f9073ff1eb5784e294`), so
  only one hardware role is needed. Both exact ELFs pass QEMU against the
  official MCF test outputs (`inp.out` `b8a0d3ec…f1895a6c`, `mcf.out`
  `b272028f…4010530`). QEMU is correctness-only. The corrected binary has 220
  static RVV instructions and five of eleven translation-unit vector dumps
  report a vectorized loop; no dynamic-hotness or target-cycle conclusion
  follows from those counts.
- Corrected Saturn-tuned application candidate still needs a strict schema-2
  bundle with complete source/build/model provenance before staging. Do not
  relabel the old schema-1 bundle or reuse any consumed sample-004 stage.
  Stock and numeric-only role bundles are separately valid controls, but this
  first application comparison should include the corrected integrated
  candidate once its provenance package is admitted.
- **Both workers passed fresh read-only formal preflight** at 15:58 UTC. They
  were idle on the accepted AGFI/driver/SDK; free space was 6,083,432,448 bytes
  on worker1 and 10,000,056,320 bytes on worker2. Receipts are private on the
  manager at `/tmp/saturn-recovery-preflight-worker{1,2}-20261204-1559.json`
  with SHA-256 `88576b0b…a6f1b941` and `a6df3f85…6a3919c0`. The receipts expire
  after five minutes. No descriptor, image, reservation, or worker task was
  changed. A new stage must have its own exact allowlist entry and fresh
  preflight immediately before manager work.
- CHIA's evidence-informed entry-cost-16 proposal was locally screened at
  N=32. Parent/entry8 stay vector while entry16 scalarizes `rw176_n32`; entry8
  changes only N=24 across N=24/32/48; direct-store controls stay scalar. QEMU
  correctness passes at VLEN128/256. No hardware result exists for this
  proposal, so it remains unselected. The report, JSON, supplemental CHIA
  manifest and proposal are pending a coherent checkpoint commit.
- **Next:** package the corrected tuned MCF candidate using an exact
  reproducible compiler/model snapshot, then perform a fresh stock-versus-
  integrated pilot with the v2 cycle wrapper while a separate bounded target
  cycle-scaling/completion control runs on the other worker if its own image
  and admission gates pass. If provenance cannot be bound without fabricating
  approvals or relaxing the verifier, keep hardware evaluation at the valid
  stock/numeric roles and resolve the schema gap locally. Continue application
  and cost-model analysis independently.
- Two focused agents were asked to audit application provenance and existing
  gcov hotness. Their execution host remains unavailable; no peer results were
  assumed. Keep bulky and raw evidence on scratch; do not write to full home.

### Active checkpoint (Dec 4, 2026, after 15:22 UTC)

- **The exact MCF stage-retention fix and CHIA evidence were committed and
  pushed** as `ec060f5e4`. The generic-C lane suite passes 59/59. This commit
  records two consumed failed MCF stages as exact non-retry source-status
  admissions and preserves CHIA's entry-cost-16 proposal plus its
  supplemental evidence manifest.
- **CHIA's N=32 decision prediction has now been tested locally.** With the
  existing GCC build, parent/entry0 and entry8 emit strided RVV code for
  `rw176_n32`; entry16 scalarizes it. Across N=24/32/48, entry8 changes only
  N=24 to scalar, while entry16 scalarizes all three; direct-store controls
  remain scalar for all. All three executable roles passed the complete six
  case oracle under QEMU VLEN128 and VLEN256. This confirms codegen
  sensitivity, not hardware benefit. See
  [`direct-strided-entry16-n32-local-screen-20261204.md`](hardware_review/characterization/direct-strided-entry16-n32-local-screen-20261204.md)
  and its JSON record. Private raw dumps/disassembly remain on scratch; no
  target task was launched for this screen.
- **The next useful cost-model experiment is now fixed:** matched parent,
  entry8, entry16, and scalar comparison on N=24/32/48, retaining direct-store
  negative controls. Before deployment, build an exact fixed manifest, verify
  artifact identity and full outputs, and validate target-cycle scale. Entry16
  remains a proposal pending hardware evidence; do not claim a gain from the
  earlier one-boot holdout.
- **Application evaluation remains live but has not restarted.** The only
  current MCF sample004 stage IDs were the failed boots already described in
  the application checkpoint; allowlist correction preserves those consumed
  IDs and does not authorize retry. Corrected private bundles and the v2
  process-cycle wrapper exist on scratch. A fresh MCF stock/parent run still
  needs exact v2 bundle intake, generated stage identities, updated exact
  admission records, image verification, and fresh worker preflight. Do not
  reuse the failed sample004 stages. NAB remains a separate later pilot.
- **Worker availability is not current.** The last formal preflights at
  15:18 UTC passed both workers idle, but the 300-second receipts are expired.
  No hardware task or image build has started since; obtain fresh read-only
  preflight before staging or dispatch. The last reported free space was about
  6.1 GB on worker1 and 10.0 GB on worker2. Subagent creation was attempted
  for independent cycle and application reviews, but the collaboration host
  failed to persist the agent relationship; no peer result is being assumed.
- **Cycle semantics remain uncertified.** The v2 wrapper orders both counter
  reads with `fence iorw,iorw` and compiler memory clobbers, but target 1x/2x/4x
  scaling and outstanding-work completion have not passed. Use workload
  cycles only as exploratory until those controls pass. Previous SPEC panics
  and failed launches remain excluded, not performance results.

### Active checkpoint (Dec 4, 2026, 15:22 UTC)

- **CHIA consumed the held-out hardware outcome and proposed a concrete next
  coefficient test.** `gpt-6-sol` proposal
  [`saturn-proposal-20261204t151230z-0b26afa0.json`](hardware_review/characterization/saturn-proposal-20261204t151230z-0b26afa0.json)
  asks to test direct-strided entry cost 16 against 8. It predicts N=24 stays
  scalar, N=48 becomes scalar, and requires N=32 be checked because entry=8
  had retained vector code there. It leaves performance direction unknown,
  correctly does not translate cycles into GCC units, and notes the single
  boot and uncertified counter. Its input evidence and hashes are in
  [`chia-direct-strided-entry-holdout-feedback-20261204.json`](hardware_review/characterization/chia-direct-strided-entry-holdout-feedback-20261204.json).
  This is a genuine evidence-informed numeric follow-up, not an implemented
  cost change. The existing entry=16 ELF is already locally built and QEMU
  checked for N=24/48, but the next controlled batch must add N=32 and freeze a
  fresh exact bundle/manifest before hardware.
- **Application source-status issue is understood and narrowly repaired.**
  The failed preflight had found two SPEC descriptors omitted from the exact
  application retention list: worker1 MCF stock sample004
  `saturn-spec-c8540ab246616465d4bb4fb1` and worker2 MCF numeric sample004
  `saturn-spec-0208946cebb90a2376e1f8e0`. Their plan, manifest and ELF hashes
  are already recorded in
  [`application-evaluation-20261204.json`](hardware_review/application-evaluation-20261204.json);
  their UART evidence independently confirms shutdown/early-boot panics with
  no validated benchmark result or cycle row. The exact identities are now in
  the strict allowlist as consumed, non-retry stages. The verifier still
  allows only each exact descriptor and README. Generic-C lane tests pass
  59/59 after this change.
- **Fresh formal worker preflight passed both idle workers** at 15:18:35 UTC
  (worker1) and 15:18:37 UTC (worker2), after updating the manager's isolated
  verifier package with the exact checked-in allowlist/source-status files.
  Worker1 free space was 6,083,477,504 bytes and worker2 10,000,117,760 bytes;
  both reported accepted AGFI/driver/SDK and no reservation. Receipts expire
  after 300 seconds and must be refreshed immediately before any later task.
  No image build
  or task dispatch occurred. Manager temporary preflight receipt hashes are
  worker1 `0f3fd89e0de989437831578116da16cbedfae86097c522ff3472853e259dbd4e`
  and worker2 `c3746004662ab5ea3d9f13e149803b56f33a61474093c48f455370ec487a3169`.
- **Next execution order:** (1) make a short target 1x/2x/4x cycle-scaling
  control for memory and reduction, with result dependencies and clean
  completion; (2) start a fresh MCF stock/parent application pilot using the
  ordered v2 process wrapper and explicit guest start/exit evidence; (3) run
  an independent NAB stock/Saturn pilot on the other worker only after its own
  fresh stage and preflight. Keep app cycles exploratory until scaling passes.
  MCF integrated V2 aliases parent byte-for-byte, so do not schedule it as a
  separate role. Batch image operations sequentially to avoid overlapping the
  prior broad FireMarshal sync; run guests concurrently only after each image
  independently verifies.
- **Storage/delegation:** home remains full; use scratch. Subagent execution
  remains unavailable (agents report missing code-mode-host), so no unreturned
  peer analysis is being treated as evidence.

### Active checkpoint (Dec 4, 2026, 15:10 UTC)

- **Direct-strided entry holdout completed on worker2.** The exact parent,
  scalar and entry=8 ELFs passed all four kernel oracles (20 rows per role),
  the guest shut down cleanly, and worker2 postflight was idle. Raw per-call
  medians/ranges and exact compiler/image/plan identities are recorded in
  [`direct-strided-entry-holdout-v1-hardware-20261204.md`](hardware_review/characterization/direct-strided-entry-holdout-v1-hardware-20261204.md)
  and its JSON companion. At stride-176 N=24, entry=8 scalarized and measured
  164.141 raw cycles/call versus parent 215.727 (23.9% lower), matching the
  predicted decision change. At N=48 it remained vector and measured 395.578
  versus parent 384.883 (2.8% slower); scalar measured 309.133. Direct-store
  controls changed by under 1%. This is one boot on one worker; hardware
  `rdcycle` semantics remain uncertified, so performance claims are disabled.
  Worker1 completed role execution but panicked during guest shutdown; its
  separate failed archive is preserved and supplies no valid sample.
- **Next direct-strided gate:** validate `rdcycle` with target 1x/2x/4x
  scaling and post-work completion checks, then a fresh N=24/N=48 profile
  containing entry=16 (the local GCC trace predicts N=48 scalarization at 16).
  Do not interpret entry=8 as a globally useful coefficient; freeze exact
  artifact identities and replicate across a boot/worker before adopting it.
- **Application cycle wrapper v2 is implemented locally, not yet target
  validated.** The staged SPEC lane now supports protocol v1 and v2; v2
  brackets both `rdcycle` reads with `fence iorw,iorw` and a compiler memory
  clobber. Its interval includes fork/exec, the benchmark, scheduling and
  wait/exit overhead. QEMU functional checks passed, but QEMU cycles do not
  validate target timing. Next run a short target scaling/control guest, then
  begin fresh, correctness-gated NAB/MCF application stages with explicit
  guest entry/progress/exit markers. Prior sample-004 panics remain invalid;
  do not reuse their stages or timing protocol. Source SHA-256 is
  `7336a5f6624b3e98caf16b559ecc2069274f31ac6758c93533246970110ee121`; the
  existing static helper ELF is `75a0b9c26d58b380ad659629c89d690058eec486f64c4481f28470948a021488`
  and disassembly SHA-256 is
  `286021222d5ebee4a7c8988bdea40404a96a2c56d7cf70b4392766cefadd7df9`.
- **Source-status repair:** the exact completed worker2 descriptor
  `saturn-generic-c-636d7a86c617a96d7fc3043c` is now retained for read-only
  source-status validation only. A regression test admits that descriptor
  and README but rejects a one-character-neighbor ID. This is not permission
  to rebuild or rerun it.
- **Workers/storage:** most recent strict preflight passed both workers idle,
  but the five-minute receipts have expired. A new task requires fresh
  per-worker preflight and stage/image verification. Home remains at 0 free;
  research and raw receipts are on scratch. Do not write large data to home.
- **Delegation:** the existing subagent execution host is unavailable; the
  attempted independent application/methodology review could not run and
  made no changes. Continue review in this session rather than treating
  unreturned agent feedback as evidence.


### Active checkpoint (Dec 4, 2026, 13:55 UTC)

- **Current CHIA feedback iteration:** CHIA's validated proposal
  [`saturn-proposal-20261204t135140z-80f4c021.json`](hardware_review/characterization/saturn-proposal-20261204t135140z-80f4c021.json)
  assesses the previous N=8 u32 DIV prediction as confirmed within its
  exploratory scope, then proposes the existing direct-strided entry cost
  `0 -> 8`. It cites the DIV/REM repeat, two-boot direct-strided request-cost
  evidence, local entry sensitivity and integrated-profile aliases. The
  independent evidence review is
  [`chia-integrated-proposal-review-20261204.md`](hardware_review/characterization/chia-integrated-proposal-review-20261204.md).
  This is a numeric calibration proposal, not a structural revision. The
  entry=8 target result remains unmeasured; the earlier request-cost timing is
  not a substitute.
- **Candidate ready locally:** fixed bundle
  `direct-strided-entry-holdout-v1` is already present on manager incoming and
  verified storage. It contains scalar, parent and entry=8 binaries for N=24
  and N=48; entry=8 changes only N=24 from a vector strided loop to scalar and
  retains vectorization at N=48. QEMU passed at VLEN=128/256. Exact archive
  SHA-256 is `c9a21997bda5eb33c06a111c08ec3e107911b79612c44039f71606ac0e81e53d`;
  manifest SHA-256 is `96ba35ea711ca8fb6de830b911441cbc0ddbc296df0784c32904cd175b854723`.
  A fresh target pilot can proceed only after current formal preflight,
  stage/image verification and guarded task gates. The previous five-minute
  worker receipts are expired.
- **Admission blocker diagnosed:** fresh preflight using the older isolated
  verifier failed because two manager-observed generated descriptors were
  absent from exact source-status retention: DIV/REM v2 worker2 sample002
  (`saturn-generic-c-10af739a1d5cf74fe2bdc868`) and the superseded s114
  direct-strided stage (`saturn-generic-c-938d98e82ad7b6d4016a3ffd`). The
  manager source otherwise has 251 workload IDs; 249 were already admitted.
  Both missing entries are exact descriptor+README pairs with stage receipts;
  the allowlist and narrow regression test now include only these IDs. The
  source-status verifier still rejects any extra path. Focused generic-C tests
  pass 59/59. This exact-ID repair must be transferred to an isolated manager
  verifier, then fresh read-only preflight must pass before staging or dispatch.
- **Application evaluation remains gated:** corrected MCF sample004 failed
  during guest startup/launch with two distinct panics, before executable entry
  or validated output. It contributes no correctness or cycle row. The Rocket
  source audit confirms `rdcycle` reads the active core-cycle counter, but the
  SPEC process wrapper has no CSR ordering fence or compiler memory clobber;
  application invocation cycles remain unavailable pending a corrected wrapper
  and target scaling/completion controls. Keep application binaries and MCF
  failures separate from kernel performance evidence.
- **s114 correctness remains separate:** GCC issue3 fails a full-array oracle
  at N=64; scalarized issue4 passes. Explicit RVV sequence controls pass but
  do not isolate the compiler-generated failure. No new s114 hardware run is
  authorized by this checkpoint; preserve this as an open correctness issue,
  not an explanation for previous TSVC timeouts.
- **Worker operation:** manager is reachable and no FireSim manager process
  was observed. Both worker IDs passed a strict preflight earlier at 13:37 UTC,
  but those receipts expired; no subsequent task or image operation has been
  started. The next target action is the exact entry holdout on one worker
  after fresh preflight. Use the second worker for an independent experiment
  only after it has its own fresh admission and a non-duplicative workload.
- **Storage/delegation:** `/home` is full and `/scratch` has 160 GiB free.
  Do not alter Codex session files, histories, metadata or databases. Two
  attempted follow-up reviewer threads failed because the Codex execution
  host could not persist/read their metadata; continue analysis in this
  coordinator session and record this limitation. Large evidence remains on
  scratch.
- New local evidence: the CHIA feedback manifest, integrated-profile matrix,
  CHIA proposal JSON, review note, two exact source-status admissions and one
  test expectation correction are pending a coherent commit. The proposal
  runner output and previous evaluation remain private on scratch.


### Read-only recovery check (Dec 4, 2026, 13:37 UTC)

The manager was reachable with the established SSH identity. A fresh formal
read-only preflight passed on both workers using the current checked-in
verifier and only the exact consumed sample-004 MCF IDs to account for their
retained source descriptors. Both workers report idle, no reservation, the
accepted Saturn AGFI, shell, SDK and driver. Worker 1 has 8,273,215,488 bytes
free; worker 2 has 12,189,769,728 bytes free. These receipts expire after five
minutes and authorize no task. Copies are preserved under
`/scratch/trazzaque/Corey/spec-app-v2-20261204/hardware-artifacts/readonly-preflight-1337/`
(worker1 receipt SHA-256 `c10db3b059e8177483cd0d8f2e36b3688a9e0e13008ce98f170f99e254cad75f`;
worker2 `08d3061f846d72ea2f20fdded37264f48bd5262abe8a28c832343781d229a90f`).
No hardware task or image operation was started. The manager itself showed no
active FireSim process. Do not interpret
that manager process scan alone as worker admission; the separate live
preflights are the evidence for the two worker states.

The counter audit is complete for the pinned Rocket source: `rdcycle` reads
the active core-cycle counter, and ordinary pipeline/vector waits contribute
to it, but the current application process wrapper has no CSR-ordering fence
or compiler memory clobber. This makes application workload-cycle numbers
unavailable until a new wrapper protocol passes target scaling and completion
controls. The exact source/ELF evidence is in
[`rdcycle-rocket-semantics-20261204.md`](hardware_review/characterization/rdcycle-rocket-semantics-20261204.md).
Both MCF sample-004 failures remain boot failures without a benchmark exec,
output, or cycle row; do not send them to CHIA as performance feedback.

### Corrected application pilot checkpoint (Dec 4, 2026, 13:20 UTC)

The r8 MCF bundles resolve an additional provenance gap found during the
application-lane audit. Do not use the earlier `verified-inputs/mcf-role2`
snapshot or rootbound-r4 stage: that snapshot's oracle list omitted expected
stdout `inp.out`. Fresh bundles were rebuilt from the exact role ELFs and the
successful SPEC CPU2017 `605.mcf_s` test run artifacts. The packaged input
and both expected outputs hash-match the existing `505.mcf_r` test fixture;
the workload and benchmark identity remain `605.mcf_s`. Each bundle includes
both `inp.out` and `mcf.out`, passes the independent QEMU output check, and
passes strict manager intake. The stock
bundle now in use is manifest `62f3b9f0494c32ea8363ea738e59cf14ee941d877308688e2c567150548ecca6`
(ELF `2a1a5f608d44c27090079ab60a089f2a91f23491a0aae143e9fe4448454d273e`);
the numeric-only bundle is manifest
`12f0a3e4923f7e9542b54ba55973b7866d3a33841ed905ed8b9ff40301e051ec` (ELF
`f87547612516b4c3d451175fa61c9a473fe7b88d3ed4a712d117235a7e9a4ae0`). The
prior c5 stock manifest and r4 incomplete-oracle stage remain preserved as
historical artifacts and are superseded for new execution.

Fresh rootbound-r5 stages were built on the accepted platform, with accepted
base rootfs/bootbinary hashes and all six trigger-helper hashes unchanged.
The sample-004 stock image on worker 1 passed `verify-image` (rootfs SHA
`ff0681d4524b562677072f173d72a2e37001694463ac1fdf52e61dbc55c35224`); the
numeric image on worker 2 passed `verify-image` (rootfs SHA
`e6ae815f2ea30cfef8065ba1bb588b28fbeec3f39815b0e691939ab7bd8c7a68`). Both
installed descriptors were rebound through the reviewed artifact-path
helper, and their fields resolve to the exact receipt-bound image files.

Both sample-004 MCF attempts are now terminal and invalid for performance.
Worker 2's numeric-only guest panicked in Linux `rcS` at guest uptime 0.365463
seconds before the FireMarshal launch marker. The UART records an
illegal-instruction exception (`cause=2`, `do_raw_spin_unlock+0x88`,
`badaddr=0x00000000000f0007`; UART SHA-256
`d2e1177916ee7a064af002dabde845a3dc4352d85f06c3c00a33e534686fb5c9`).
Worker 1's stock guest emitted the `S99run` marker
`launching firemarshal workload run/command`, then panicked at guest uptime
5.384837 seconds in `__schedule+0x4a6/0x77c` (`cause=2`,
`badaddr=0x0000000002060c07`; UART SHA-256
`10e26adcbfb117824cf92fe6c46737b4356bacfb6f56c9bc93916162d60fa931`).
That marker proves the init script reached the FireMarshal launch path, not
that the MCF executable began or completed. Neither UART contains
`SATURN_SPEC_JOB_EXIT`; neither attempt has validated output or a cycle row.
The manager wrappers returned zero after reviewed cleanup, which does not
make either guest successful. These distinct panic locations do not yet
establish a common cause or workload relationship.

Each exact driver was stopped through the reviewed `stop_failed_guest` path;
both worker postflights were idle. Raw UARTs, stage receipts, cleanup receipts,
and hash-bound failure archives are preserved privately under
`/scratch/trazzaque/Corey/spec-app-v2-20261204/hardware-artifacts/mcf-{stock,numeric}-sample004/`.
Only the two failed workloads' worker-side rootfs copies were removed through
the reviewed `saturn_space.py --prune-failed-worker-images` path. The manager
images, accepted platform artifacts, and evidence remain intact. The cleanup
removed 4,294,987,776 bytes from worker 1 and 4,294,975,488 bytes from worker
2; fresh cleanup preflights report 8,273,223,680 bytes and 12,189,802,496
bytes free respectively. Both workers are idle and have room for another
bounded stage, subject to a new formal preflight. The after-cleanup idle
preflights were worker 1 at 13:16:47 UTC and worker 2 at 13:17:20 UTC; both
expire after five minutes and are not current admission now.

The r8 parent, numeric-only, and stock bundles remain distinct and pass the
local QEMU and strict-intake gates, but application-level hardware feedback is
still blocked by guest panics. Do not treat these attempts as MCF timing,
correctness, or cost-model evidence. Continue independent kernel-level
optimization and bounded platform reliability work; do not repeat sample 004.
Any next application task must use a fresh stage and include explicit guest
start/progress/exit markers, strict output checks, and workload-cycle boundary
validation. Even then, rdcycle results remain exploratory until CSR ordering
and scaling controls are validated. The pinned Rocket counter and exact v1
application-wrapper audit is recorded in
[`rdcycle-rocket-semantics-20261204.md`](hardware_review/characterization/rdcycle-rocket-semantics-20261204.md).

### Application-evaluation recovery (Dec 4, 2026, 12:09 UTC)

Historical note: the c5 stock bundle described in this checkpoint was later
audited and found invalid. Its `input.in` was actually expected `inp.out`, and
it omitted that expected output from the oracle list. The current corrected
r8 bundle details and sample-004 guest failures are in the newer checkpoint
above and the machine-readable evaluation record. Do not treat c5 as a valid
bundle or use it for new staging.

The two initial application pilots have both been preserved, but neither is a
valid performance sample. MCF stock sample 2 on worker 1 completed with
`command_status=255` because its private bundle contained the SPEC expected
`inp.out` file as `inp.in`; the FireSim cycle delta was 1,774,430 and must be
excluded. The producer bug is fixed locally: MCF input now comes from the
official `505.mcf_r/data/test/input/inp.in`, and the bundle includes and checks
both `inp.out` and `mcf.out`. A fresh stock role-2 bundle passed exact QEMU
output checks and the existing intake/ELF validator. Its manifest SHA is
`c5bf689d86d0cd53cae5733a7c1b8d2fe60b3745b755c5b5dcd68636cd3c2518`; ELF SHA
`2a1a5f608d44c27090079ab60a089f2a91f23491a0aae143e9fe4448454d273e`; input
SHA `c9b31a805bfc70c771f53eecbe9531cd7b7e3fb9ecf591eec505bb1dee82d9cd`.
Expected `inp.out` and `mcf.out` hashes are respectively `b8a0d3ec...95a6c`
and `b272028f...010530`. Keep this corrected bundle private. The producer,
three focused regressions, and this coordination update are not yet committed.
The matching scalar role-1 bundle was regenerated from its own SPEC output root
and passed the same QEMU and strict intake checks (manifest SHA
`7ca650b0350ed8da6735bfe7dce2a8e84fb0e00f2c98e49333b6dbe0df371ccc`; ELF SHA
`ad6151c2265cb429d193d6e15d969bca2fb577da6c33524426e989fff17f8210`; zero
RVV instructions). Both MCF roles use the identical official input and output
references, but neither has a valid target measurement yet.
The old MCF parent and numerical-only candidate bundles had the same data
packaging bug; both are now repaired using the same official files, exact
candidate metadata, QEMU check and strict intake. Corrected parent manifest
SHA is `c3d5ac4f...ca8df9d` (ELF `8100891a...a50b9ad`); numerical-only manifest
SHA is `12f0a3e4...01e051ec` (ELF `f8754761...e9a4ae0`). Integrated-V2's MCF
ELF is byte-identical to parent, and its existing local QEMU output files match
the official input and both references. Count this as a single executable for
hardware dispatch; it does not merit a duplicate run. Thus four distinct MCF
ELFs are now locally correctness-ready, but still need fresh unique stage
admission and hardware execution.

NAB stock sample 1 on worker 2 reached Linux `S10mdev`, then panicked in
`find`/VFS before the guest launched the SPEC command. UART records an illegal
instruction (`cause=2`, EPC `do_raw_spin_unlock+0x88`, `badaddr=0x00000000000f0007`)
at guest uptime 1.273 s. The watchdog captured the matching UART and stopped
the exact driver. FireSim's own final status said `PASSED` and its wrapped
process returned zero, but there is no `SATURN_SPEC_JOB_EXIT`, output, or valid
cycle measurement; treat the sample as a guest-boot failure. This is a new
signature within the existing early-boot panic class, not a diagnosis of root
cause and not evidence about NAB vector code.

Raw MCF evidence is archived privately at
`/scratch/trazzaque/Corey/spec-app-v2-20261204/hardware-artifacts/mcf-stock-sample002/raw-evidence.tar.gz`
(SHA-256 `e4718c4858234ebf817054910fa6e113f25acd498a61e3b2fe88db8c7cbe2a42`).
NAB raw UART/receipts are at
`/scratch/trazzaque/Corey/spec-app-v2-20261204/hardware-artifacts/nab-stock-sample001/`
and its private stage-evidence archive has SHA-256
`aa64ce55e9d9286b24781a6dd0996f57316baafe917e480e544b6b19e9afd952`.
Both workers passed read-only idle postflight afterward. Worker 1 had
4,017,647,616 free bytes; worker 2 had about 7.95 GB. Accepted AGFI/driver and
protected components remain unchanged.

Next: commit the MCF producer repair and sanitized evidence report; rebuild
the MCF stock/scalar/parent/numerical/integrated role bundles using the correct
input source, exact per-role compiler output root, RISC-V ELF audit, and QEMU
checks; run each through strict intake. Then create fresh uniquely admitted
application stages (never reuse the invalid MCF or panicked NAB stage IDs),
refresh worker preflights, and pilot correct MCF and NAB candidates on separate
workers where possible. No SPEC application performance result is valid yet.
Continue local CHIA work and bounded kernel evaluation while application
stages are prepared; the boot panic investigation remains parallel.

### Native adapter import-path checkpoint (Dec 4, 2026, 10:54 UTC)

The first root-bound MCF stock stage image passed `verify-image`, but its first
guarded `infrasetup` attempt exited before FireSim dispatch. Two issues were
encountered and preserved: the installed descriptor's
`common_bootbinary` initially pointed to a nonexistent stage-specific `-bin`
instead of the accepted `br-base-bin`, and the first guarded attempt then
could not import CHIA's `chia.firesim.runtime_policy`. The descriptor fix
changed only `common_bootbinary`, with pre/post descriptor copies and a
hash-bound receipt. The later failure happened after the guard's `.started`
receipt, so that stage is consumed even though the worker received no task.
Worker 1 is idle and the accepted base/rootfs/driver/bootbinary and trigger
helpers remain unchanged.

The import check established the manager runtime dependency: CHIA checkout
`eb09192caaf3caca07dcfbfb2e4e33b536ef48ee`, with
`chia/firesim/runtime_policy.py` SHA-256
`ad7b59d7a21a66f8091bf88f15ec9550229da2035702214c49a572182a7e65e5`.
The root-bound adapter needs that existing source on `PYTHONPATH` in addition
to the isolated verifier package. Future task invocations must preserve both
paths and verify this exact repository/file identity before calling the
staged adapter. The failure receipt remains under the consumed MCF stock
sample-1 stage; do not retry it.

A fresh MCF stock sample-2 stage was prepared at
`application-evaluation-20261204-rootbound-r3`; it uses the same test bundle,
ELF, cycle wrapper, platform lock, isolated FireSim root and verified image
construction recipe, with a new workload/image identity. The exact seventh
entry is now added to the fixed application allowlist while retaining the
consumed sample-1 descriptor ID for source-status admission. Commit and push
the allowlist update before transferring the verifier and refreshing worker
preflight. The other five unconsumed root-bound sample-1 stages remain
available. Next, rerun only the fresh MCF stock sample through descriptor
install, image verification, preflight, guarded infrasetup and workload pilot;
then prepare/run NAB stock on worker 2. No performance result exists yet.

### Root-bound SPEC stage checkpoint (Dec 4, 2026, 10:36 UTC)

The staging mismatch is fixed in `426e5c0d8`: the SPEC stage generator now
binds its copied native FireSim adapter to the platform lock's exact isolated
FireSim root. The accepted manager adapter remains byte-identical. A fresh
root-bound stage set was created separately from the original six plans at
`application-evaluation-20261204-rootbound-r2`; all six passed
`verify_stage()`, retain the exact previously validated test bundles and
cycle-wrapper hash, and point to the worker-specific isolated roots. Their
exact plan/image/manifest/ELF bindings are in the pending application-stage
allowlist update. No descriptor has been installed, no guest image built, and
no worker task dispatched.

The earlier `application-evaluation-20261204` stage set is preserved but
must not be installed or run because its adapter targets the shared FireSim
checkout. The fresh read-only preflights still show both workers idle; refresh
before any task. Protected trigger hashes match and `make -q` returned 0.
Local `py_compile`, `git diff --check`, and direct root-rewrite sanity checks
passed. `pytest` is unavailable in this shell, so the SPEC lane suite could
not be run here. The exact six new IDs are pinned in
`application_stage_allowlist_20261204.json`. An initial remote verification
found that `platform.py` still required the prior allowlist's source revision;
its pin is now updated to `426e5c0d8`. No stage, image, or task operation
occurred during that failed verification. Next push this fix, transfer the
verifier to the manager, verify all six new plans again,
then install/build only the two stock pilot images under their pinned roots.
Stop if FireMarshal requests a base/trigger rebuild or the adapter resolves to
any other FireSim root.

### Application staging correction (Dec 4, 2026, 10:28 UTC)

The first exact-readiness review caught a source-root mismatch before any
FireMarshal descriptor installation or image build. The six application plans
were bound to worker-specific isolated `sims/firesim` roots, while the copied
native manager adapter still hard-coded the shared `chipyard-saturn-19a07f6`
deploy root. Installing in an isolated root and executing through the shared
root would not be a valid stage. No worker task or image operation was started.

`saturn_spec.staging` now reuses the generic-C lane's strict
`bind_native_manager_firesim_root()` helper when it creates the guarded adapter.
The fixture now checks that the emitted adapter points to the exact platform
lock's isolated FireSim root. Local import/compile and direct root-binding
sanity checks pass; the full unit suite could not be run in the current local
Python because `pytest` is unavailable. The exact accepted adapter source and
the six protected trigger hashes remain unchanged; `make -q` returned 0.

The current six manager plans were generated before this fix and remain
unmodified. Do not install or build them. Next, commit/push this correction,
regenerate fresh unique MCF/NAB plans with the corrected adapter, bind each
new stage to the fixed exact-ID application allowlist, refresh both worker
preflights, and then continue image-only construction. Use each platform
lock's isolated FireSim root for both `marshal install` and `marshal -I`;
assert `FIRESIM_DIR`/`MARSHAL_FIRESIM_DIR` resolve to that same root. The
first two pilots remain stock MCF on worker 1 and stock NAB on worker 2.

### Live application-stage checkpoint (Dec 4, 2026, 10:21 UTC)

The exact retained-descriptor source-status policy is now pushed through
`4ce0bbcab`; the SPEC verifier and generic-C lane share the same reviewed
exact generic-C stage list. A second sanitized allowlist is being committed for
six generated SPEC stage IDs, each bound to its image, plan, bundle manifest,
ELF, application, compiler role, and worker label. No arbitrary IDs or extra
workload files are admitted.

Six private MCF/NAB test bundle snapshots have passed manager-side independent
ELF and manifest verification. Three distinct binaries per app are staged for
Stock, Saturn parent, and numerical-only; integrated V2 is omitted because its
ELFs alias parent. All six workload images are planned at 2 GiB and use the
same process-cycle helper (`026a3c4f…e781dc00`), built with the existing GCC
15.1.0 toolchain (`e46d7107…26700b0c`). The helper's target interval includes
exec, the benchmark, and OS/wait overhead; results remain exploratory.

The six plan-only directories and private stage index are under the manager's
application-evaluation staging area. FireMarshal has not installed their
descriptors, no guest images have been constructed, and no task has been
dispatched. The earlier read-only preflights passed both isolated platform
locks at 10:10 UTC, reporting idle workers and 8.36 GB / 12.28 GB free, but
those receipts have expired. Obtain new receipts after the allowlist update.
The main shared FireSim tree remains unsuitable because of 502 unrelated
untracked generic-C status lines; use only the pinned worker-specific roots.

Before dispatch: transfer the new verifier package into a fresh manager `/tmp`
directory; verify all six stage plans and generated allowlist IDs; run fresh
preflights; then use only the reviewed `marshal install` and image-only
`marshal -v build -I` commands with FireMarshal and `FIRESIM_DIR` bound to the
stage's pinned root. Verify no base/trigger rebuild is requested, check the
no-op trigger hashes, and verify the resulting image against the accepted
bootbinary. Build/infrasetup one image at a time to avoid overlapping large
syncs. For the pilot, run one MCF and one NAB role on separate workers and
inspect actual guest progress, output checks, cycle records, clean shutdown,
and idle postflight. Keep both apps' remaining roles ready, but never reuse a
consumed task stage.

### Live execution checkpoint (Dec 4, 2026, 10:05 UTC)

Canonical branch `codex/saturn-cost-model-implementation` is pushed through
`cde1805de`; a follow-up source-status compatibility patch is in progress and
has passed 87 focused tests. It moves the reviewed exact list of retained
generic-C descriptor IDs into a shared module so SPEC admission can tolerate
those same descriptor/README pairs while still rejecting arbitrary IDs and
extra files. This is needed because the two isolated worker FireSim roots
contain retained generic-C descriptors; the shared root has 502 untracked
generic-C status lines and is unsuitable for a fresh stage.

The completed s114-tail-sweep-v3 result is correctness-only: all eight
explicit-RVV cases passed and the guest shut down cleanly, but it emitted zero
target timing rows. Its report correctly marks target-cycle semantics
unverified and performance claims disallowed. This result does not explain the
earlier GCC-generated s114 mismatch or TSVC timeout. Its exact FireMarshal
descriptor `saturn-generic-c-cc26638b9c5e3cadf01ed4ad` is now retained by the
shared source-status helper for this reason; this is not permission to rerun it.

The manager is reachable. A fresh read-only scan at 09:56 UTC found no
FireSim, `runworkload`, `infrasetup`, or marshal task and 67 GB free on its root
filesystem. This is not worker admission: all historical preflights are stale.
Worker 1 and worker 2 have separate pinned platform-lock files bound to
isolated source roots; the shared root contains too many stale generic-C
descriptors. Before any app stage, finish and push the shared exact-ID helper,
transfer that reviewed verifier into an isolated manager package, and obtain
fresh preflight against each worker lock.

MCF and NAB test bundles are ready privately under
`/scratch/trazzaque/Corey/spec-app-v2-20261204/application-bundles/`. Their
official SPEC `runcpu` test validation and exact output hashes are recorded in
[`spec-test-local-screen-20261204.json`](hardware_review/application-evaluation/spec-test-local-screen-20261204.json).
Stock, Saturn parent, and numerical-only roles are distinct; integrated V2
ELFs are byte-identical to the parent and should not consume hardware runs.
The target wrapper measures process-invocation cycles, including launch and
exit overhead. Use the same frozen inputs and cycle wrapper for roles, capture
raw values and clean-shutdown receipts, and label any initial rankings
exploratory until counter semantics and scaling controls are validated.

Home remains full; do all builds, copies, and receipts under scratch. Two
requested reviewer agents remain unable to execute because the code-mode host
is missing. Their bounded independent checks and limitations are recorded in
the conversation; no file or worker changes came from those attempts.

### Live research checkpoint (Dec 4, 2026, 09:52 UTC)

Canonical worktree `/tmp/saturn-canonical`, branch
`codex/saturn-cost-model-implementation`, is at `b7714291e` before this
checkpoint, with local SPEC scratch-output support and TraceRV parser tests in
progress. The complete charter and plan remain governing documents. The new
sanitized application report is
[`spec-test-local-screen-20261204.json`](hardware_review/application-evaluation/spec-test-local-screen-20261204.json).

**Application correctness gate:** MCF and NAB `test` variants were rebuilt and
validated with SPEC CPU2017 `runcpu` v6612, using QEMU only as the local guest
backend. Scalar role 1, stock GCC RVV role 2, Saturn-parent role 3, and the
historical numerical-only role 3 all passed. MCF's `mcf.out` hash is identical
across all four roles. NAB's `hkrdenq.out` is byte-identical across all roles
and the official harness reported success. All eight content-addressed bundles
also pass the checked-in `saturn_spec.bundle.verify()` implementation. Bundle
and ELF hashes are in the JSON report; licensed binaries, inputs, references,
logs, and raw bundles remain private under scratch.

Integrated V2 remains excluded as a duplicate: its MCF and NAB ELFs are
byte-identical to the parent. Parent and stock also have identical vectorizer
decision summaries/RVV function sequences in this test. The numerical-only
candidate alone changes emitted RVV sequences. Separate gcov diagnostic builds
show its MCF changes are executed by the test input, while NAB's `rot4p` is
not called; these counts do not attribute cycles. No F2 application cycles
have been collected, and QEMU runtime is not performance evidence.

The existing TraceRV stage passed guest correctness and clean shutdown, but
its trace contract failed as intended: 429 valid PC records were captured,
only one coincided with the 13-address probe path, and most belonged to a
kernel-PC window. The raw trace is preserved privately. The adapter already
accepts the comma-joined clock header and retains failed capture evidence; new
unit coverage now checks exact path, missing/duplicate/unexpected PCs, framing,
cycle monotonicity, and zero-filled tail beats. The real capture remains a
failed diagnostic, not evidence that transport is correct or a cause of the
kernel panic. No TraceRV retry is authorized by this checkpoint.

Latest read-only manager scan at 09:16 UTC found no active FireSim,
FireMarshal, or `runworkload` process. Formal worker preflights have expired;
worker availability is therefore not currently admitted. Historical
`marshal-build.started` files for prior stride-176 stages remain untouched.
Home is full; all generated work stays on scratch (about 160 GB free).

Next: commit/push the coherent scratch-output and TraceRV test milestone, then
refresh manager source-bound preflight. Admit only the exact generated MCF/NAB
bundle IDs; stage distinct stock, parent, and numerical-only roles, skipping
V2 aliases. Obtain workload-invocation `rdcycle` measurements on the accepted
image, preserve output checks and receipts, and stop on any guard rejection or
protected-component rebuild. Once target data arrives, send it with compiler
traces/hotness evidence to CHIA for a substantive next model proposal.

The objective remains incomplete: there are no validated F2 application
measurements from this app set, no repeated app comparison, and no application
improvement demonstrated over stock. Continue CHIA proposal/implementation/
measurement/feedback iterations, held-out kernel validation, target-counter
validation, and independent application testing. Two requested code agents
could not start because their execution host is missing; no worker or repository
changes resulted from those failed delegations.

### Live research checkpoint (Dec 4, 2026, 08:23 UTC)

The N=24/N=48 local holdout is committed and pushed as `148414b8b`. Its
manifest, bundle and 58-test generic-lane result are recorded below. Fresh
manager preflight using that source initially stopped at source-status
validation before connecting to either worker. Read-only receipt inspection
resolved the two extra exact IDs:

- `saturn-generic-c-aa53f0081401062ec37b07bd`: direct-strided entry sample002
  on worker1, image identity `aa53f008…846567`, plan SHA
  `03650ddb…964fc2`; guest UART SHA `2881ddb9…adf3e`, panic before generic
  runner entry. Worker postflight was idle (8,364,023,808 bytes free).
- `saturn-generic-c-22b649a939e797a150548900`: s114 bounded sample001 on
  worker2, image identity `22b649a9…e815e`, plan SHA
  `04889c65…19f6c0e`; validation rejected the cross-role full-array oracle.
  Worker postflight was idle (18,852,016,128 bytes free).

Both descriptor/README pairs have matching stage plans and completed task
receipts. The only code change is adding these exact IDs to the retained
source-status list with explicit no-retry comments; arbitrary workload files
remain rejected. Focused generic-lane tests pass (58). Commit/push this narrow
fix, refresh the isolated manager source, then rerun strict preflight before
any stage or worker operation. The latest successful read-only manager scan
still found no active FireSim/marshal task. Only worker1/worker2 physical
idleness becomes current after a passing formal preflight.

The user has now directed us to begin NAB and MCF application evaluation in
parallel with kernel work. Keep SPEC licensed data private; inventory existing
matched executables, inputs, workload-only cycle collection and CHIA artifacts
before rebuilding. Use workload-only cycles, check dynamic relevance of model
decisions, and distinguish stock gains from regression recovery. Do not wait
for the N=24/48 hardware result to prepare those paths.

Home storage is still constrained: after clearing only the replaceable pip
cache through pip's cache command, home has approximately 437 MB free. Do not
touch Codex sessions, active state, credentials, research files or builds.
Continue placing bundles, logs, test output and raw data on scratch.

### Live research checkpoint (Dec 4, 2026, 08:14 UTC)

Canonical worktree `/tmp/saturn-canonical`, branch
`codex/saturn-cost-model-implementation`, is pushed through `6e133d3da`;
current local changes add the direct-strided entry N=24/N=48 holdout contract
and test. The heldout code compiles with the existing GCC build, passes its
four-case correctness oracle on QEMU at VLEN128 and VLEN256, and is admitted
by a private exact bundle check. All 58 generic-C lane tests pass. No image
construction or hardware task has started.

- **New compiler decision:** at the held-out N=24 stride-176 loop, Saturn
  parent (entry=0) and stock both emit `vlse32.v` / `vadd.vv` / `vsse32.v`;
  entry=8 emits scalar `lw` / `addw` / `sw`. At N=48, parent and entry=8
  remain vectorized. The two direct-store cases remain scalar. Entry=2 and 4
  compile byte-identically to parent. Therefore the hardware bundle contains
  only scalar, parent/stock alias, and entry=8 roles. This is a held-out code
  generation boundary, not evidence entry=8 is faster. Cost traces show the
  direct-strided load/store prologue record increasing 0→8; vector candidate
  costs remain 33/3 at VF4 and 17/3 at VF2. The vectorizer dump has multiple
  mode trials; do not claim a single algebraic trip threshold. Record:
  [`direct-strided-entry-holdout-v1-local-screen-20261204.json`](hardware_review/characterization/direct-strided-entry-holdout-v1-local-screen-20261204.json).
- **Next hardware gate:** local fixed contract is
  `direct-strided-entry-holdout-v1.json`, manifest SHA
  `96ba35ea711ca8fb6de830b911441cbc0ddbc296df0784c32904cd175b854723`.
  Private bundle is under
  `/scratch/trazzaque/Corey/direct-strided-entry-holdout-v1-bundle-20261204`.
  It has three distinct ELF hashes: scalar `f068de35…c90751`, parent
  `4ecd44b5…b8b67d`, entry8 `c1133d12…abc43`. Run the strict lane tests and
  diff review, commit/push, then refresh the manager adapter and obtain a new
  source-bound preflight before stage construction. Keep the accepted AGFI,
  driver, base image and trigger hashes fixed. No QEMU cycle values are
  performance data; `rdcycle` semantics remain uncertified.
- **Workers:** a strict-identity manager SSH scan at 08:10 UTC saw no active
  FireSim, infrasetup, runworkload or marshal process. This did not query
  physical worker idleness or free space. Last worker postflights are stale:
  worker1 8.36 GB free at 06:56 UTC and worker2 12.28 GB at 07:04 UTC; fresh
  per-worker preflight is mandatory before staging or dispatch. Prefer one
  worker for this bounded batch; do not overlap large FireMarshal syncs.
- **s114:** exact cause of the vector correctness failure is still unknown.
  Existing explicit operation and tail controls pass but do not reproduce
  GCC's complete loop. Agent review also could not inspect because their code
  host is unavailable. Continue local exact-bound/dependence and instruction
  schedule analysis in parallel; do not use it to explain historical TSVC
  timeout without evidence.
- **Home storage:** NFS home reached 100% with 138 MB free. Official
  `python3 -m pip cache purge` removed 298 MB of replaceable pip cache, leaving
  about 437 MB free; no session history, credentials, research artifacts or
  compiler builds were modified. Monitor before push/build milestones. Scratch
  has about 160 GB free. Further cache removal was blocked by the command
  safety layer for a raw recursive delete; use package-owned cleanup tools or
  preserve data until a safe method is available.

The canonical cost model remains experimental. Continue with target evidence,
CHIA review of actual compiler decisions, and held-out validation; do not stop
at this local milestone.

### Live research checkpoint (Dec 4, 2026, 07:46 UTC)

Canonical worktree `/tmp/saturn-canonical`, branch
`codex/saturn-cost-model-implementation`, is at pushed `cbd8dc111` with the
current checkpoint changes listed below. The accepted AGFI, driver, bootbinary
and base image are unchanged. A fresh read-only manager scan at 07:45:28 UTC
found no active FireSim, `runworkload`, `infrasetup`, or `marshal` process.
Latest worker postflights remain worker1 idle at 06:56:21 UTC (8,364,023,808
free bytes) and worker2 idle at 07:04:57 UTC (12,282,941,440 free bytes); the
formal preflights from 06:33 UTC have expired. No worker task is dispatched
from this checkpoint.

- **Integrated candidate:** `saturn-integrated-profile-v2` composes
  `riscv-saturn-direct-strided-entry-cost=8` with
  `riscv-saturn-int-div-element-cost=4`; it remains experimental, not default.
  The four-cell local factorial passes its QEMU correctness checks and shows
  these terms alter their separate benchmark ELFs. Direct-strided parent and
  integrated ELFs are byte-identical to the entry-only ELF; DIV/REM parent and
  integrated ELFs are byte-identical to the DIV-only ELF; the reduction
  sentinel is byte-identical in every cell. Since the mechanisms were tested
  in separate translation units, this demonstrates composition, not an
  interaction. Do not schedule a redundant four-profile hardware factorial.
- **CHIA feedback:** the existing proposer now accepts hash-bound
  per-kernel/per-mode generic-C receipts, computes the median raw cycles per
  call from repeated valid samples, and rejects failed counter-scale gates or
  mismatched ELF/oracle identities. Focused tests pass (39 tests). CHIA's
  element=4 follow-up was assessed as inconclusive: N=8 small-u32 DIV changed
  from vector to scalar and median raw cycles/call fell 536.195 to 163.148,
  reproduced in a second boot, but `rdcycle` semantics remain uncertified and
  N=256 is incomplete. Its next proposal added direct-strided entry=8 atop
  DIV=4. The recommendation to remeasure four combinations is redundant with
  exact existing ELF/result evidence; record that review and instead prepare a
  new held-out boundary (e.g. N=24/48) with actual GCC threshold traces before
  choosing any additional hardware roles. Do not claim an integrated hardware
  speedup or translate target cycles into GCC cost units.
- **s114 correctness:** the bounded GCC-generated vector role still fails the
  oracle at N=64, while scalarized issue4 passes. Six explicit operation
  controls and the separate long-stride/tail sweep pass on Saturn: strided
  load, contiguous load, FP add, and store are not individually sufficient
  to reproduce the mismatch in those tested contexts. The passing controls do
  not reproduce GCC's exact scheduling, register allocation, loop guards, or
  repeated in-place outer loop. No cause is identified; no evidence connects
  this correctness failure to the historical multi-hour TSVC timeouts. The
  next step is a local address/dependence and instruction-dataflow audit of
  the exact N=64 loop; do not dispatch another hardware diagnostic without a
  concrete differentiating hypothesis.
- **TraceRV:** the prior committed transport smoke is preserved as a failed
  validation (only 1/13 expected PCs); the current branch contains its fixed
  exact workload contract, ELF-derived PC test, stage-local config/runtime
  guard, strict parser/capture helper, negative tests and docs. The preceding
  local checkpoint reported 31 generic-C lane tests passing, no descriptor
  installation, allowlist change, image build, or worker operation. Do not
  relax the expected-PC parser or present this as fetch/redirect diagnosis.
- **Next work:** create a separate direct-strided N=24/N=48 held-out source
  and manifest without modifying prior source identities; screen nearby
  entry coefficients through the existing GCC parameter interface, retain
  only distinct correct ELFs, and trace predicted decisions before a single
  fresh admission. Keep DIV=4 frozen during this memory holdout. In parallel,
  continue the local s114 dependence/schedule audit. Before any dispatch,
  obtain new source-bound worker preflights, check worker free space, and use
  the reviewed exclusive generic-C lane. Preserve failed boots separately.

This checkpoint's evidence is in
[`chia-integrated-structural-feedback-20261204.json`](hardware_review/characterization/chia-integrated-structural-feedback-20261204.json),
[`chia-integrated-optimization-20261204`](hardware_review/characterization/chia-integrated-optimization-20261204/),
the local factorial record, and the s114 records linked below. Historical
entries retain their original status and are superseded by this checkpoint.

### Live research checkpoint (Dec 4, 2026, 07:10 UTC)

Canonical worktree `/tmp/saturn-canonical`, branch
`codex/saturn-cost-model-implementation`, is based on pushed commit
`cbd8dc111`. The latest work has no active hardware task. It adds two
sanitized hardware receipts and updates the s114 and boot-failure assessment;
the accepted AGFI, driver, bootbinary and base image were not changed.

- **s114 bounded GCC correctness failure:** the prior bounded target test
  remains invalid for timing. Scalar and Saturn request=3/issue=4 (scalarized)
  match the oracle at N=16/32/64. Stock GCC's vectorized result differs at all
  three sizes and varies between runs; Saturn request=3/issue=3 matches at
  N=16/32 but differs and varies at N=64, where its generated vector loop
  executes. The failed issue3 ELF has N=64 hash
  `1f75a058e0b1453176801d2c9d8b2ea11d212211fe5a3e17d943c2c0534615e5`; issue4
  has `09528bdc153f979a8932299e52e5a92cc70e5ef28eef231eee3aea09523df396`.
  All measurements are excluded because cross-role correctness failed.
- **s114 isolation result:** the prior six-case explicit-RVV target sequence
  passed once, and the new explicit `vlse32.v` (stride 1024), `vle32.v`,
  `vfadd.vv`, `vse32.v` sweep passed a full-array oracle for outer counts
  40–47 on worker2. It produced no timing rows. This weakens the hypothesis
  that this isolated sequence or a simple partial-tail fault is sufficient
  to cause the GCC-generated mismatch. It does not test the exact GCC loop,
  register allocation, runtime bounds, or repeated in-place loop context; no
  instruction-level cause is established. It also does not explain the old
  multi-hour TSVC timeouts. See
  [`s114-tail-sweep-v3-hardware-20261204.json`](hardware_review/characterization/s114-tail-sweep-v3-hardware-20261204.json)
  and the earlier
  [`s114-bounded-hardware-correctness-20261203.json`](hardware_review/characterization/s114-bounded-hardware-correctness-20261203.json).
- **Worker1 boot failure:** the second direct-strided-entry attempt panicked
  during Linux `S10mdev`, before runner entry, at `do_raw_spin_unlock+0x88`
  (cause 2, EPC `ffffffff80060004`, badaddr `0x000f0007`, status
  `0x0000000200000120`). It produced no workload output or cycles. The
  manager wrapper's return code 0 records task cleanup, not benchmark success.
  The exact sanitized record is
  [`direct-strided-entry-v1-worker1-sample002-boot-panic-20261204.json`](hardware_review/characterization/direct-strided-entry-v1-worker1-sample002-boot-panic-20261204.json).
- **Worker status:** a fresh manager process scan found no FireSim,
  infrasetup, runworkload, or marshal process. Latest stage postflights were
  worker1 idle at 06:56:21 UTC (8,364,023,808 free bytes) and worker2 idle at
  07:04:57 UTC (12,282,941,440 free bytes). Earlier formal preflights passed
  both workers at 06:33 UTC but are expired; obtain fresh formal preflights
  immediately before any new stage/task. Keep workers idle until a new,
  correctness-ready profile batch is bound to a unique stage.
- **Cost-model direction:** maintain the integrated v2 profile as experimental
  (direct-strided-entry=8, DIV/REM element=4, other listed terms unchanged).
  Its local 2x2 factorial establishes that each parameter changes its intended
  kernel and not the other kernel, and QEMU correctness passes; it does not
  establish target interaction or held-out generalization. Next hardware
  batch should evaluate the four parent/entry-only/DIV-only/combined profiles
  on both short direct-strided and N=8 DIV/REM cases, with exact ELF
  identities, correctness gates, randomized or balanced order, raw cycles,
  and counter-scale gates. Keep the reduction mechanism independent and held
  out; do not pool cycle ratios or tune from the held-out results. `rdcycle`
  semantics remain uncertified, so exploratory target cycle rankings cannot
  be reported as a performance claim.
- **s114 next local step:** disassemble the exact failed issue3 N64 ELF and
  compare its complete loop and dataflow with the passing explicit diagnostic
  and issue4 scalar ELF. This comparison is now recorded in
  [`s114-bounded-assembly-comparison-20261204.json`](hardware_review/characterization/s114-bounded-assembly-comparison-20261204.json): issue3 computes and advances addresses after the vector loads and before `vfadd.vv`, while the explicit intrinsic control prepares addresses before the loads and advances its scalar index before add/store. Both use the same four vector operation classes and runtime strip lengths, but the explicit diagnostic is not instruction-identical, does not repeat each row, and does not cover the exact GCC outer loop. This is a useful hypothesis axis, not an identified cause. Keep this as local follow-up; do not dispatch another target diagnostic yet.
- **CHIA:** the last substantive proposal moved entry cost 1→8 after the
  earlier coefficient-1 proposal did not change code generation. Next CHIA
  feedback must include the four-cell integrated factorial, two direct-entry
  hardware attempts (one valid exploratory run and one pre-workload boot
  failure), repeated DIV/REM data, and reduction evidence. Require CHIA to
  distinguish correctness from measurement validity, evaluate its earlier
  coefficient choice, and propose a concrete revision with predicted GCC
  trace/codegen consequences. No secrets or raw manager data belong in Git.

### Live research checkpoint (Dec 4, 2026, 06:29 UTC)

Canonical worktree `/tmp/saturn-canonical`, branch
`codex/saturn-cost-model-implementation`, is clean at pushed commit
`445eca4b6` before this checkpoint. That commit records direct-strided
entry-cost target data, the DIM64/stride256 s114 tail run, and the integrated
local profile. The current working changes add a new DIM256/stride1024 s114
tail-intersection contract and local QEMU record; they are not yet committed.

- **s114 correctness discriminator v3:** the explicit sequence
  `vlse32.v` / `vle32.v` / `vfadd.vv` / `vse32.v` with a 1024-byte strided
  load passed counts 40–47 against the full 256x256 oracle under QEMU VLEN128
  and VLEN256. Counts 40 and 41–47 cover full VL8 and residual VL1–7 at
  VLEN256. Exact ELF SHA is
  `06edfa6b88a78f2b39a334e83d43a8f0e20d7ea02f98973dd446e8d94e9144ef`;
  manifest SHA is `538f23a7a7c853618d3f6c6506cd6009e806e75bab3838ec43f6b51b48e8b5ae`.
  Local record:
  [`s114-tail-sweep-v3-local-20261204.json`](hardware_review/characterization/s114-tail-sweep-v3-local-20261204.json).
  This says the explicit sequence passes in QEMU. It is not Saturn evidence,
  does not isolate an instruction, and does not explain the historical TSVC
  timeouts. Next: admit this as a new fixed workload, get fresh preflight,
  and run correctness-only on hardware; only if it fails, do one-op-at-a-time
  controls.
- **Integrated cost profile:** the earlier four-cell local factorial held
  indexed-setup at its compiler default of 1 in every arm; it was not varied.
  Entry and DIV/REM effects are separately attributed conditional on that
  default. The integrated ELFs remain local-only, not yet target evaluated.
  Independent review notes the direct-entry result is in-sample and one boot;
  request=2 made N32 slower by 17–44% while entry=8 retained N32 vector code
  and was effectively neutral there. This supports testing the distinct
  one-time entry charge on unseen N=24/48 before adopting it. Reduction
  hardware evidence still indicates the tested vector reduction wrapper is
  slower than scalar at N=8, but the current profile cannot represent fixed
  reduction setup/finalization. Trace existing GCC records before proposing a
  new reachable term.
- **Workers:** a read-only SSH scan at 06:20 UTC saw no active FireSim,
  infrasetup, runworkload, or QEMU task on the manager. The most recent
  per-worker formal preflights on manager were at 05:31 (worker1) and 05:46
  (worker2), so both are expired. The first fresh verifier attempt stopped
  before contacting either worker because one completed descriptor was
  missing from each pinned FireSim source-status retention set: worker1
  `saturn-generic-c-1e3c71426ec7ae615d12a399` (completed entry-cost sample),
  worker2 `saturn-generic-c-ff55ae150604d05b44131a90` (completed s114 tail
  v2). Both are now added as exact descriptor/README-only retained IDs with
  no retry permission. The adapter test covers both. A fresh formal
  preflight still must pass before staging. The manager has 68 GB free, but
  current worker free space is not yet known. No new stage, image,
  reservation, or dispatch has occurred.
- **Agent review:** independent s114 review agrees the missing discriminator
  is the long-stride/partial-tail intersection and provides a bounded next
  ladder if it fails. Cost-model review recommends a held-out N=24/48 matrix,
  exact parameter naming, and a fresh factorial for any coefficient changes;
  it also recommends investigating a separately charged reduction
  setup/finalization term only after GCC traces show the current records omit
  it. No agent modified files or hardware.

**Next:** run the generic-C lane suite and verify the v3 manifest/bundle;
commit/push this coherent checkpoint. Then update the isolated manager copy
from the canonical commit, stage v3 and the direct-strided held-out matrix in
separate worker lanes, run fresh formal preflights, and dispatch only if both
stages pass existing guards. Keep worker operations serialized where they
share manager/FireMarshal state. Do not reuse consumed stages or change the
accepted hardware image/driver/base. Feed actual candidate outcomes into a
new CHIA proposal and require it to state which previous evidence changed its
next model.

### Live research checkpoint (Dec 4, 2026, 06:15 UTC)

Canonical worktree: `/tmp/saturn-canonical`, branch
`codex/saturn-cost-model-implementation`, base commit `2b1fb738c`. The current
checkpoint adds two sanitized hardware records, an integrated experimental
profile, its factorial local build, and a CHIA follow-up review. No accepted
FPGA/driver/bootbinary/base image was modified. Raw logs and manager archives
remain outside Git on scratch.

- **Direct-strided entry-cost target result:** worker 1 completed one matched
  boot for scalar, stock, parent, entry2/4/8 across nine kernels. All six roles
  passed identical correctness transcripts, 45 validation rows/role, and
  clean shutdown. Entry=8 produced scalar code at N=8/16 and retained RVV at
  N=32. Raw median cycles/call versus parent fell 59.0–67.1% on six short
  cases and changed by less than 0.03% on the three N=32 cases; the short
  candidate medians were close to scalar. This is an encouraging, in-sample,
  one-boot result, not a confirmed/general performance claim; `rdcycle`
  semantics remain uncertified. Sanitized record:
  [`direct-strided-entry-v1-hardware-20261204.json`](hardware_review/characterization/direct-strided-entry-v1-hardware-20261204.json),
  manifest SHA `cee1b8ca…93198f`, image ID
  `1e3c71426ec7ae615d12a39914aa9b1cdb97a0026393a3119da016a3e86dd876`.
  Raw evidence archive SHA `a4c5852d…265aa` is preserved privately.
- **s114 diagnostic:** worker 2 completed a correctness-only explicit-RVV
  sweep at DIM64/stride256 for tail counts 56–63; all eight passed with
  workload markers, clean shutdown and idle postflight. Earlier
  sequence-isolation passed at DIM256/stride1024 only for a full-vector inner
  count. The stride1024+partial-tail intersection remains untested. Thus a
  tail-only explanation at the smaller stride is weakened, but the failure is
  not localized to an instruction, and this says nothing about the older
  multi-hour TSVC timeouts. See
  [`s114-tail-sweep-v2-hardware-20261204.json`](hardware_review/characterization/s114-tail-sweep-v2-hardware-20261204.json);
  raw archive SHA `10519249…f275e` remains private. Next diagnostic is a
  correctness-only DIM256/stride1024 sweep with inner counts 40–47, then
  operation-by-operation controls only if it reproduces.
- **Integrated candidate v2:**
  [`candidates/saturn-integrated-profile-v2`](candidates/saturn-integrated-profile-v2/README.md)
  composes entry=8 with the independently supported DIV/REM element=4 term;
  request=1, direct issue=0, and DIV issue=1 stay fixed. A four-cell local
  factorial build (parent, entry-only, DIV-only, integrated) passed QEMU for
  direct-strided and DIV/REM correctness. The integrated ELFs exactly match
  the corresponding component ELFs; the unrelated mechanism remains
  byte-identical to parent. The reduction N=8 ELF is byte-identical across all
  four cells and is only a negative control. The direct-strided source tests
  176-byte read/add/write and 1024-byte constant-store loops: entry=8
  scalarizes the former at N=8/16 and keeps its vector path at N=32; the
  constant-store loop was scalar under both profiles. This local factorial
  result does not test a mixed-resource interaction or the integrated
  candidate’s target performance. Machine-readable validation:
  [`saturn-integrated-profile-v2-local-validation-20261204.json`](hardware_review/characterization/saturn-integrated-profile-v2-local-validation-20261204.json),
  SHA `d6c1eb89…9467b`.
- **CHIA feedback:** the restored proposal-only runtime (`gpt-6-sol`, high
  reasoning) consumed the direct-entry target result, compiler screen,
  DIV/REM evidence and reduction evidence. It generated a concrete numeric
  holdout proposal to test entry=8 on unseen source/trip/stride cases, not a
  measurement-only request. Review found the output uses alias `entry_cost`
  instead of exact GCC parameter spelling and cites only direct-strided
  artifacts; it is not an integrated or structural proposal. Preserve the
  raw output and review at
  [`chia-integrated-feedback-20261204`](hardware_review/characterization/chia-integrated-feedback-20261204/).
  The next CHIA cycle should consume the factorial result and held-out target
  feedback, and must not rediscover entry=8 without a new decision or
  mechanism.
- **Workers/storage:** exact manager SSH read-only scan at 06:06 UTC found no
  active FireSim/infrasetup/runworkload process. The previous accepted
  postflights report worker 1 idle with 10.55 GB free and worker 2 idle with
  14.47 GB free. These are not current formal preflights; obtain fresh,
  independent worker receipts before staging. A failed JSON formatting call
  for worker 1 stopped before the adapter `.started` marker; it consumed no
  hardware attempt. s114 v2 also left one generated descriptor/README in the
  shared FireSim tree during an install without explicit
  `MARSHAL_FIRESIM_DIR`; it was not used and must remain untouched. The
  successful stage used the plan-pinned root explicitly. Always bind that
  variable to the stage plan before install.

**Next actions:** commit this checkpoint; prepare distinct direct-strided
N=24/48 held-out roles and the DIM256/stride1024 s114 tail diagnostic; run
local disassembly/oracle checks; then obtain fresh formal preflights and use
the two workers for those independent experiments if both gates pass. Keep
the cost profile experimental. Feed their actual outcomes to CHIA and revise
the integrated candidate based on held-out correctness, codegen and target
cycles. Do not explain the historical TSVC timeout from the s114 correctness
matrix.

### Live research checkpoint (Dec 4, 2026, 05:02 UTC)

Canonical worktree: `/tmp/saturn-canonical`, branch
`codex/saturn-cost-model-implementation`, current base `4414b9a4a` before
this checkpoint is committed. Keep builds, raw binaries, and private manager
artifacts on `/scratch`; the shared home filesystem is critically low on
space (~563 MiB free at the last check). No session/authentication data was
modified.

- **Direct-strided entry candidate:** a new Saturn-only one-time prologue
  charge, separate from recurring request and issue costs, is implemented in
  `candidates/saturn-direct-strided-entry-v1/entry-cost.patch`. The parameter
  defaults to zero and ordinary Rocket receives zero. A fresh matched GCC
  screen tested 0/1/2/4/8 with request=1 and issue=0. Entry=1 is byte-identical
  to parent; entry=8 scalarizes all nine N=8/16 cases but retains vector code
  for all N=32 cases. All six unique ELF roles pass QEMU at VLEN128/256. Exact
  dump/ELF/codegen/correctness evidence is
  `hardware_review/characterization/direct-strided-entry-v1-local-screen.json`
  (SHA-256 `8fd1aecdc1d1b9a778770787edd2aaa45006a7fd59e490426cf84ad31ae75677`);
  compact CHIA evidence summary is alongside it. This is a local compiler
  boundary result, not a measured performance gain or a held-out result.
- **CHIA feedback:** the first CHIA structural proposal added one existing
  direct-strided cost record to the vector prologue. That implies coefficient
  1, which did not change final codegen. We supplied that proposal, the local
  sensitivity screen, the one-boot direct-strided target result, and prior
  DIV/REM/reduction feedback to the existing CHIA proposer. Its follow-up
  changed only the proposed numeric entry coefficient from 1 to 8; it keeps
  request=1/issue=0 and explicitly leaves performance direction unknown.
  The immutable proposal and input/evaluation record are in
  `proposals/chia-structural-history/` and
  `hardware_review/characterization/chia-direct-strided-entry-feedback-20261204.json`.
  The current work is a real proposal -> patch/profile -> matched GCC build ->
  cost trace/final codegen -> QEMU -> evidence-informed follow-up iteration;
  target evaluation is the remaining gate.
- **s114 correctness diagnosis:** an explicit intrinsic sequence using
  `vlse32.v`, `vle32.v`, `vfadd.vv`, and `vse32.v`, with a full 64x64 scalar
  oracle, passes QEMU for outer counts 56–63 at VLEN128 and VLEN256. The
  fixed contract is `microbench/generic_c_lane_v1/s114-tail-sweep-v2.json`
  (SHA-256 `e39553f9a76b3dc2fb2fbf93dfbbc688e9941de131251feb86d68f41cfc93e1e`);
  source SHA is `8d3e7c10e2c16142e41772f224c1ce143817c8995657bc35fa53a8325f5790c2`,
  ELF SHA `93e8e2fcc365fe157bba5085533534c2c4f3d3102844b497a9d7426940ed02d5`.
  The private bundle is
  `/scratch/trazzaque/Corey/s114-tail-sweep-bundle-v2-20261204.tar.gz`
  (SHA-256 `be2a4fb1d2c3641fb5b399586a31b2851c8a1c87620f3ce04460a0689fd12861`)
  and passed exact adapter intake. This weakens only the QEMU hypothesis that
  these partial lengths alone are a software-tail error; it does not establish
  Saturn correctness or explain the older TSVC timeout. No hardware run yet.
  The next useful hardware matrix changes one factor at a time: exact failing
  GCC ELF; padded no-tail vector loop; contiguous materialization of strided
  input; integer add substitution; scalarized stores; optional fence control
  only if ambiguity remains. Capture first mismatch index/value and per-case
  guest progress; no performance rows for failed correctness cases.
- **Prior evidence reuse:** DIV/REM, direct-strided, and reduction hardware
  records remain exploratory with the existing `rdcycle` semantics caveat.
  Their mixed trip-count ranking argues against one global multiplier. Keep
  exact role ELFs, boot IDs, correctness gates, counter-gate failures, and
  raw private evidence separate; do not convert target cycles into GCC cost
  units. TSVC s114/s2102 multi-hour simulator progress is not workload
  progress; guest markers are required.
- **Worker admission:** the first fresh formal preflight rejected before
  worker SSH. All five pinned hardware source HEADs matched; the cause was
  exactly two already-installed, receipt-backed descriptor/README pairs
  missing from the retention list: worker1 direct-strided generalization
  sample 001 and worker2 s114 sequence-isolation sample 001. Their exact
  descriptor/readme/plan/completion/postflight hashes and consumed status are
  recorded in
  `hardware_review/characterization/source-status-retention-20261204.json`.
  The only allowlist change adds these two exact IDs for source-status
  validation; it grants no retry or task permission. Both previous tasks have
  idle postflight, and worker2's correctness-only run passed. Re-run formal
  preflight after this small commit and require fresh receipts (≤300 seconds)
  before any staging or dispatch. No worker image/task operation was started
  in this checkpoint. If both workers pass, prioritize the direct-entry
  coefficient comparison on one and s114 correctness isolation on the other.
  Do not reuse consumed stages or change accepted FPGA/driver/boot artifacts.
- **Validation in this checkpoint:** generic-C lane unittest suite 56/56,
  memory-profile suite 7/7, Python compile checks, fixed v2 bundle intake,
  QEMU VLEN128/256 for s114, and `git diff --check` pass. Independent review
  agents could not access the shared code-mode host; their context-only
  review cautions that entry=8 supports a hardware pilot, not a performance
  claim, and that s114 still implicates only the generated vector path as a
  whole. This is recorded as a limitation, not treated as source review.

### Live execution checkpoint (Dec 4, 2026, 02:20 UTC)

Canonical worktree `/tmp/saturn-canonical`, branch
`codex/saturn-cost-model-implementation`; this checkpoint is being prepared
from pushed base `4be4c0637`. The local tree adds a direct-strided held-out
compiler boundary, an explicit-intrinsic s114 sequence diagnostic, CHIA
follow-up review, and a coordinator-composed 2x2 profile record. These are
local changes until the next commit/push; no new target stage, image, or task
was created or dispatched.

- **Concrete direct-strided decision:** a new, separate-translation-unit
  FP32 batch covers byte strides 64 and 512, trip counts 8/16/32, and one/two
  strided loads. The exact manifest is
  [`direct-strided-generalization-v1.json`](microbench/generic_c_lane_v1/direct-strided-generalization-v1.json),
  manifest SHA `c49e94d4…07d6e948`. Scalar, stock, Saturn parent request=1,
  and request=2 ELFs pass full-output QEMU oracles at VLEN128/256. GCC trace
  changes vectorization on all nine kernels: parent body costs 18 (one-load)
  and 27 (two-load), while request=2 costs 34 and 51; scalar iteration costs
  are 3 and 5. The added cost is 8 GCC units per direct-strided operation in
  these traces, independent of tested stride/trip count. The nine kernels
  change from vector to scalar code. This establishes a compiler sensitivity
  boundary, not a target winner. Sanitized record:
  [`direct-strided-generalization-v1-local-screen.json`](hardware_review/characterization/direct-strided-generalization-v1-local-screen.json),
  SHA `1a52d232…baccd35`. Exact private bundle is under
  `/scratch/trazzaque/Corey/direct-strided-generalization-v1.tar.gz`, SHA
  `897cade6…6bbbce` (raw build outputs remain on scratch).
- **Integrated profile:**
  [`saturn-integrated-profile-v1`](candidates/saturn-integrated-profile-v1/README.md)
  composes request cost 1→2 and DIV/REM element cost 0→4, which CHIA proposed
  separately. The existing local 2x2 matrix reproduces distinct ELFs/QEMU
  correctness for each matching kernel and shows the non-matching coefficient
  leaves that kernel byte-identical. There is no mixed-operation loop, so this
  does not test a resource interaction or an application-level win. It is a
  coordinator-composed evaluation profile, not a CHIA-authored integrated
  model. Do not install it as a global default. Evidence bundle v3 is
  [`evidence-manifest-v3.json`](hardware_review/characterization/saturn-integrated-profile-followup-20261204/evidence-manifest-v3.json).
- **CHIA feedback:** A new `gpt-6-sol` proposal,
  [`chia-proposal-20261204t022535z-c6b0895f.json`](hardware_review/characterization/saturn-integrated-profile-followup-20261204/chia-proposal-20261204t022535z-c6b0895f.json),
  SHA `642e04b7…c023b09b`, consumed the 64/512-byte local screen, existing
  target feedback, and the previous proposal through the hash-bound v3 packet.
  It recommends testing request cost 2 on the nine held-out kernels, keeps
  issue cost fixed, and predicts scalar code at the recorded boundaries. This
  is a numeric candidate, not a structural revision or result. CHIA again
  labeled it indexed-strided; the raw proposal is preserved and its review
  narrows the evidence to direct-strided only. The proposer taxonomy now has a
  distinct `direct-strided-memory` category. After target feedback, CHIA must
  assess this candidate and keep/revise/reject it; no repeated measurement-only
  proposal without a new discriminator.
- **s114 correctness investigation:** the new six-case intrinsic probe passes
  QEMU at VLEN128/256; source/ELF/manifest identities are in
  [`s114-sequence-isolation-qemu-20261204/validation.json`](hardware_review/characterization/s114-sequence-isolation-qemu-20261204/validation.json).
  Cases 3/5 match the two-load/two-store footprint and differ by `vfadd.vv`;
  cases 5/6 also differ in auxiliary-store shape. The fixed source column
  `[0..47][48]` and destination row `[48][0..47]` are disjoint despite sharing
  an allocation, so this probe is not a general alias-overlap test. This
  narrows sequence hypotheses only. It is not GCC output and does not explain the old TSVC
  timeout or establish a Saturn defect. No target stage has been created. A
  reviewer attempt could not inspect files because the code-mode host is
  missing; coordinator review and 87 focused tests pass, but independent file
  review remains outstanding.
- **Workers and storage:** a strict-identity SSH read-only manager check at
  02:17 UTC found no active FireSim/runworkload/infrasetup/QEMU process on the
  manager. That is not a fresh worker preflight and does not establish either
  worker's present lock, free space, or availability. No worker mutation or
  dispatch occurred. Previous formal preflights are stale; refresh both before
  staging. Home has about 0.9 GiB free and scratch about 165 GiB; keep new
  bundles/builds on scratch.
- **Immediate gates:** rerun `git diff --check` and the focused 87-test suite;
  review and commit/push these local changes. Then perform fresh read-only
  admission for both worker locks. If both pass, stage the exact direct-strided
  bundle for one guarded performance batch on one worker and the new s114
  correctness-only diagnostic under a distinct fresh stage on the other.
  Preserve the accepted image/driver/compiler/base; stop if a protected build
  or source-status guard fails. Require per-case correctness, actual guest
  markers, clean shutdown, and idle postflight. Failed s114 correctness yields
  no timing rows. Do not reuse old s114/s116/s2102 stages.

### Live execution checkpoint (Dec 4, 2026, 00:40 UTC)

Canonical worktree is `/tmp/saturn-canonical`, branch
`codex/saturn-cost-model-implementation`, at pushed commit `312afa494`. The bounded s114 implementation, its first
hardware correctness failure, and the 48-test generic-C adapter validation
are committed and pushed.

- **Timeout diagnosis:** Old TSVC s114/s2102 multi-hour runs still have no
  guest-loop evidence; their root cause is unresolved. Exact contract review
  shows `TSVC_ITERATIONS=10`, not the default 100,000: s114 executes one
  triangular sweep (32,640 updates per selected function); s2102 executes 100
  256x256 sweeps (6.55M cell stores). This rules out an accidental huge-repeat
  build, but does not establish why the old guests stalled. Old s114 sample003
  printed `ROLE_BEGIN` before exec and slept 60 guest seconds before its first
  `/proc` CPU tick; none was captured within the 900s host budget. A separate
  bounded s114-shaped C probe
  C probe is a distinct executable/stage, not a retry. It booted, reported
  role-bound main-entry/counter/case markers over UART, completed all 15 cases
  for each of four roles, and shut down in about 177 seconds manager time
  (~100 seconds FireSim simulation time). Thus this generic-C path can execute
  bounded work promptly; it does not explain the old TSVC guest-stage timeout.
  Its time ratio also contradicts using the earlier coarse ~170:1 estimate as a
  general slowdown factor. See the bounded timeout analysis for the exact
  workload loop counts and evidence limits. Simulator heartbeat alone was not
  used to infer progress.
- **Correctness result:** Scalar and Saturn request3/issue4 roles match the
  checksum oracle on N=16/32/64. Stock vector output differs from scalar on
  all three sizes and varies across trials. Saturn request3/issue3 matches at
  N=16/32 (where its vector branch is not reached), but differs and varies at
  N=64 (where that branch is reached). All processes exited zero and each
  counter-scale gate passed; the overall correctness validator rejected the
  batch. Therefore **no role's cycle rows are eligible for performance
  comparison**. This is a code-path correlation, not proof of a compiler or
  Saturn RTL root cause. QEMU passed the same role oracles.
- **Codegen:** The stock kernel has an RVV path from inner `i>=4`; request3 /
  issue3 from `i>=40`, so only outer-limit N=64 reaches it; issue4 is scalar.
  The vector path uses `vlse32.v` (1024-byte stride), `vle32.v`, `vfadd.vv`,
  and `vse32.v`, e32,m1 with runtime VL. The new hardware failure therefore
  blocks this s114 kernel as a performance case until a narrower correctness
  diagnosis is available.
- **Artifacts:** Sanitized record:
  [`s114-bounded-hardware-correctness-20261203.json`](hardware_review/characterization/s114-bounded-hardware-correctness-20261203.json).
  Raw manager/UART/results/logs and receipts are preserved outside Git in the
  scratch archive whose SHA-256 is recorded in that JSON. No failed cycles
  are included in the public record. Worker 2's exact postflight reports idle
  and reservation released; a subsequent manager process scan found no active
  FireSim/runworkload/infrasetup/QEMU host process. Worker 1 has not received a
  fresh formal preflight, so its current hardware availability is unknown.
- **Safety/process note:** Accepted AGFI, driver, boot binary and base-rootfs
  hashes matched the prebuild receipts, trigger `make -q` was a no-op, and
  protected hashes matched after construction. The workload image was built
  through a raw `marshal -v build -I` command rather than the reviewed guarded
  wrapper; the deviation and unchanged protected hashes must be retained in
  the result notes and corrected in the next run path. No retry is authorized
  or planned for this stage.
- **Review status:** Two independent reviewer follow-ups could not inspect
  files because the code-mode host executable is missing. The coordinator
  inspected exact source, manifests, runner script and assembly; no root cause
  for either timeout or the vector output mismatch is established.
- **Next:** Keep old TSVC s114 and s2102 stages closed. Choose a different
  short, correctness-ready mechanism for target performance while retaining
  this correctness failure as CHIA feedback. If exact TSVC progress diagnosis
  is still needed, use a new scalar-only stage with the exact scalar ELF and
  one-second guest CPU-tick markers; no performance timing. Before any
  dispatch, refresh formal preflight
  for the selected worker and use the reviewed guarded build/dispatch path.
  Continue CHIA follow-up with this negative result explicitly distinguished
  from a performance outcome.


### Live execution checkpoint (Dec 3, 2026, 23:17 UTC)

Canonical worktree is `/tmp/saturn-canonical`, branch
`codex/saturn-cost-model-implementation`. Latest pushed implementation is
`5b2f35eba`; this checkpoint adds a fail-closed CHIA supplemental-evidence
citation contract and a reviewed proposal record. Focused structural-proposer
tests pass 48/48. No compiler, guest, image, or worker was changed in this
checkpoint.

- **Timeout interpretation:** s114 sample003 emitted a runner-entry marker,
  passed the RVV probe, and emitted a role-begin marker before fork/exec. Its
  CPU monitor sleeps in simulated guest seconds: the configured 60-second
  interval could exceed the 900-second host watchdog under the observed slow
  FireSim guest rate. Thus no CPU-tick marker is not proof the role ELF failed
  to execute or lacked CPU progress. The diagnostic now has an exact
  `/proc/<pid>/exe` hash marker, but that only confirms exec, not `main`, loop
  progress, correctness, or completion. s114/s2102 consumed stages remain
  closed; do not retry them. To establish workload progress, a separate
  diagnostic binary must emit `main`/kernel/work-unit markers directly.
- **Independent startup panic:** the latest VLS-labeled worker1 guest panicked
  in S10mdev before runner/ELF execution. Its panic is platform startup evidence,
  not candidate correctness or performance. Keep it parallel to compiler
  optimization; do not retry the consumed stage.
- **CHIA proposal feedback:** the first two proposal calls ignored the new
  supplemental evidence indices and were rejected by the new fail-closed
  validator. After making the new evidence index range explicit, CHIA produced
  `saturn-proposal-20261203t231632z-14d7f642`, a measurement-only proposal to
  trace the NAB indexed-load profitability guard. It cites the two-boot
  direct-strided result but correctly says that result must not calibrate
  indexed memory. Review found the measurement-only recommendation repeats
  the existing V3 deferral (dynamic hotness unknown) and adds no new candidate
  or discriminating result, so do not implement it or count it as an
  optimization iteration. Review and validation limitations are recorded in
  [`hardware_review/characterization/chia-followup-timeout-and-mechanisms-20261203/review.md`](hardware_review/characterization/chia-followup-timeout-and-mechanisms-20261203/review.md).
  The next CHIA proposal should explicitly evaluate the earlier DIV/REM
  element-cost prediction against its target evidence and review, including
  the counter gate and boot variability; do not repeat already rejected
  proposals or request long workloads without a new discriminator.
- **Worker state:** latest known formal read-only preflights reported both
  workers idle, but those receipts are stale and are not dispatch authorization.
  No task/image operation occurred during proposal work. Obtain fresh formal
  admission before any future task; preserve exclusive worker coordination.
- **Immediate research:** verify the V3 versus width-only NAB guard interval,
  screen a short correctness-ready kernel whose generated code changes, then
  use short batched hardware measurements and CHIA feedback across mechanisms.
  Do not change coefficients based only on the current stride-176, reduction,
  or DIV/REM measurements. Continue to separate cycle-counter limitations,
  workload progress, and simulator heartbeat.

### Live execution checkpoint (Dec 3, 2026, 23:04 UTC)

Canonical worktree is `/tmp/saturn-canonical`, branch
`codex/saturn-cost-model-implementation`. The latest pushed commit is
`3f55d4a23`; this checkpoint adds a new VLS-labeled pre-workload panic record
and improves diagnostic runner observability. The implementation and docs are
being locally validated; no performance candidate or accepted platform artifact
has changed.

- **Timeout interpretation:** the old s114/s2102 sample-002 logs stop at the
  S99run launch line and remain unknown outcomes. s114 sample003 proves the
  runner and RVV probe executed, then emits `SATURN_ROLE_BEGIN`, which is just
  before fork/exec. Its 60-second CPU-monitor interval is simulated guest time,
  not host time. A separate guest task took 156.465 manager seconds to reach
  captured uptime 0.917293 s, implying a coarse order-170:1 host/guest-time
  ratio (not a calibrated rate). The first 60-second marker could therefore
  arrive hours after a 900-second host watchdog. Absence of a progress tick
  does not show that s114 failed to exec or accumulated no guest CPU time.
- **Diagnostic runner change in progress:** generic-C diagnostic stages now
  accept 1–600 simulated-second intervals and emit a hash-bound
  `SATURN_ROLE_EXEC_OK` only after `/proc/<pid>/exe` resolves to the exact
  staged binary. This confirms exec, not `main`, loop progress, correctness,
  or completion. A separate diagnostic ELF with explicit main/kernel/work-unit
  UART markers is still needed to prove benchmark-level progress. Keep all such
  instrumentation out of timing binaries. Do not rerun consumed s114/s2102
  stages.
- **New guest panic, worker1:** `vls-modeaware-v2-worker1-sample002-20261203`
  booted Linux and mounted its hash-verified rootfs, then panicked in S10mdev
  before the generic runner or either VLS/VLA ELF. It reproduced
  `kernfs_get_inode+0xa8`, PID 81 `find`, VS Off, and trap word `0x85260207`.
  It yields no candidate correctness or performance data. Record:
  [`vls-v2-worker1-sample002-boot-panic-20261203.json`](hardware_review/characterization/vls-v2-worker1-sample002-boot-panic-20261203.json).
  Private archive SHA-256 is
  `3a37c7a252237c7536344f9d99b74f4d7043d764e547a92b3ab7e7935eb3e6cc`.
  Worker1 exact-task cleanup completed; postflight is idle.
- **Live read-only admission at 22:52 UTC:** both strict preflights passed
  using exact observed descriptor IDs only. Worker1 receipt SHA-256
  `05eb7503b90e3fd07c98416a53a4c3ab02ace17ed1febf04ba55180c1dddbc7d`
  reports idle, accepted AGFI/driver/shell/SDK, and 14,932,054,016 free bytes.
  Worker2 receipt SHA-256
  `3fad2d6276e9f402ccb88e040b1e729043f1cac490e2a539dc41ab939a1ee971`
  reports the same accepted platform and idle with 21,042,216,960 free bytes.
  The source-status preflight initially rejected because of older untracked
  exact generic-C descriptor/README pairs; passing their exact IDs to the
  unchanged validator admitted them. No descriptors, worker state, image,
  source pin, driver, or trigger helper was modified. These receipts expire
  after five minutes and do not authorize a later task. Host home had about
  1.7 GiB free and scratch about 57 GiB at the preceding live check.
- **Next work:** run the full generic-C adapter suite; finish this local
  checkpoint and push it. In parallel, feed CHIA the direct-strided two-boot
  results, reduction repeat/outlier, DIV/REM N=8 reproducibility, and s114
  diagnostic limitation. Select a short compiler decision with changed ELF,
  local cost/codegen evidence and QEMU correctness before a fresh, bounded
  hardware stage. Use each worker for a distinct, admitted batch only after
  fresh preflight; do not retry VLS, s114 or s2102. Treat the kernel panic and
  TraceRV transport work as parallel engineering, not a gate for cost-model
  experiments.

### Live execution checkpoint (Dec 3, 2026, 22:24 UTC)

Canonical branch is `codex/saturn-cost-model-implementation`; latest pushed
checkpoint is `f129f267d`. The working tree contains a narrowly scoped
source-status retention update for the exact latest reduction repeat and s114
diagnostic descriptors, with focused tests. The generic-C adapter suite passes
43/43 tests. This update only permits those two descriptor/README pairs during
strict status checks; it does not authorize reusing either stage.

- The exact VLS/VLA comparison bundle is present locally and in manager intake:
  archive SHA-256 `3e3fc18faed6279c08770fb18e888687a59f405cade80628db3bb2239bde6473`,
  manifest SHA-256 `dd2b79794513f4d646cbac2db0b3eb255d2d18cf2f137ad3895435005248cf6f`,
  parent ELF `f527a62c…b4b1ef2`, candidate ELF `a3569462…e525c23`.
- Read-only manager checks found no active FireSim/runworkload/infrasetup process.
  The last formal worker receipts at 22:01 UTC reported both workers idle; these
  are stale for dispatch. Current source admission initially rejected only the
  exact newly generated reduction-repeat and s114-diagnostic descriptor IDs.
  No worker, stage, image, or accepted artifact was changed. The exact-ID
  retention patch must be committed, transferred to a fresh isolated verifier
  package, and followed by fresh preflights before staging.
- Manager intake already contains the extracted v2 bundle and its archive hash
  matches the fixed manifest. Next bounded experiment is one fresh unique VLS
  stage on worker 1, using the generic-C stage/image path and all existing
  guards. Do not reuse the consumed 2026-12-02 stage. Keep a 900-second task
  watchdog, require counter gate, all expected result rows, correctness, clean
  shutdown and idle postflight. A timeout or boot failure remains a failed
  diagnostic, not a performance result.
- A reviewer emphasized that `SATURN_ROLE_BEGIN` is pre-fork/exec and CPU ticks
  alone do not prove kernel progress. For any future diagnostic ELF, distinguish
  exec success, `main` entry, per-kernel entry/exit, completed work units and
  guest process state; keep instrumented diagnostics separate from timing ELF
  builds. Simulator heartbeat is not guest progress.
- Both workers had ample reported free disk at the last preflight; scratch has
  32 GiB free and home 1.9 GiB. Recheck before transfer/build, avoid duplicate
  artifacts, and preserve all raw evidence outside Git.

### Live execution checkpoint (Dec 3, 2026, 22:14 UTC)

Canonical branch `codex/saturn-cost-model-implementation` was pushed at
`b22bcb4c8` before this checkpoint. Pending changes now record a second
successful reduction-v2 boot, the terminal outcome of a bounded s114 progress
diagnostic, and a CHIA follow-up proposal plus independent review. The current accepted FPGA/driver/bootbinary and
protected trigger helpers remain unchanged.

- **Reduction hardware repeat, worker 1 sample 002:** the exact fixed N=8
  bundle completed, passed both role-output checks, shut down cleanly, and
  postflight found worker 1 idle. The run used the same exact manifest, source,
  compiler revision, and scalar/Saturn ELFs as the earlier successful worker-2
  sample. Raw medians reproduced within 0.08% in the Saturn/scalar ratios:
  `reduce_sum` 15,391 versus 36,364 cycles (2.3627x) and
  `scalar_transfer_sum` 11,809 versus 21,031 (1.7809x). One scalar-transfer
  scalar trial was an outlier (64,660 cycles; the other four were 11,804–11,871)
  and remains in the raw record. The fixed role order was scalar then Saturn;
  target `rdcycle` semantics remain uncertified. This is repeatability evidence
  for these N=8 kernels, not a performance claim or global reduction cost.
  The sanitized records are
  [`reduction-cycle-v2-worker1-sample002-20261203.json`](hardware_review/characterization/reduction-cycle-v2-worker1-sample002-20261203.json)
  and the updated
  [`reduction-cycle-v2-hardware-results-20261203.json`](hardware_review/characterization/reduction-cycle-v2-hardware-results-20261203.json).
  Verified private raw archive SHA-256 is
  `70e003949e9eebb517ef2ee7c4b546a361aeb58884caab09f44263e70e4fffee`.
- **s114 progress diagnostic, worker 2 sample 003:** the fresh stage used the
  accepted image and a 900-second diagnostic watchdog. UART proves Linux init
  reached the workload runner, the runner entered, and the RVV probe passed.
  It then emitted `SATURN_ROLE_BEGIN` for the scalar ELF
  `2d2d40b0…c1463cb`; no role-progress CPU tick, role-end, collection, result,
  correctness, or clean-workload-shutdown evidence followed before watchdog
  termination. Crucial marker correction: in the runner source,
  `SATURN_ROLE_BEGIN` is printed immediately **before** the subprocess
  invocation. It records the launch point, not ELF `main` entry or kernel
  execution. Therefore this attempt narrows the prior S99run/setup ambiguity,
  but does not establish that the benchmark executed or explain the stall.
  FireSim's active status was not counted as guest progress. The run was stopped
  by its exact diagnostic watchdog, not counted as a timeout performance sample.
  The sanitized record is
  [`tsvc-s114-progress-diagnostic-sample003-20261203.json`](hardware_review/characterization/tsvc-s114-progress-diagnostic-sample003-20261203.json);
  raw UART/watchdog evidence is privately archived with SHA-256
  `361d4df3cc40bd2d50ead1da5016a77961f3c22ad64797f73a0ebd213b8bea37`.
- **Workers and storage:** a fresh formal read-only postflight at 22:01 UTC
  reports worker 1 idle with 17,121,710,080 free bytes and worker 2 idle with
  21,042,298,880 free bytes. No task is currently active. Home has 1.9 GiB
  free; scratch has 32 GiB free. Preserve existing experiment artifacts; no
  cleanup was needed for this milestone. Re-run per-worker admission before
  any new stage/task; the receipts above are no longer fresh for dispatch.
- **Next discriminating work:** do not rerun the consumed s114 stage or either
  old s114/s2102 full contract. If s114 diagnosis is resumed, first produce a
  separate diagnostic ELF with a marker emitted from `main` and coarse
  in-kernel phase/progress markers delivered outside the redirected result
  files; validate that the marker is observable locally before staging. Keep
  the runtime diagnostic separate from timing builds. In parallel, update the
  CHIA evidence packet with the reduction second-boot repeat and the s114
  diagnostic's limited inference, then select a short held-out compiler
  decision (memory N=64 or another admissible mechanism) using local trace,
  assembly, and QEMU gates before hardware admission.
- **CHIA feedback:** the existing Python 3.12/Codex proposer runtime was
  restored and called with a hash-bound packet covering the direct-strided
  two-boot result, reduction repeat, s114 diagnostic, and prior measurement
  proposal. It generated
  [`saturn-proposal-20261203t221215z-da0f4259.json`](hardware_review/characterization/chia-followup-reduction-s114-diagnostic-20261203/saturn-proposal-20261203t221215z-da0f4259.json)
  (SHA-256 `0316329d934be4ab8caf5079c1ec8adce53330d495deaef64606fbcaded91359`).
  It proposed another s114 process-progress measurement. Review deferred it: the
  last sample already enabled guest CPU ticks, and repeating that interval has
  low information gain; the manager cannot directly observe guest `/proc`;
  role-begin is pre-exec. The proposal also did not cite the reduction repeat.
  See its review in the same directory. No compiler, image, or task was
  changed by CHIA.
- **Outstanding caution and next work:** reduction evidence remains one small
  mixed-operation trip count with fixed role order and uncertified counter
  semantics. The timeout cause is unresolved. Do not repeat s114/s2102 or stage
  the same diagnostic. Prioritize a fresh, correctness-gated short kernel from
  the already validated VLS/VLA bundle or a locally prepared held-out memory
  trip count, then run an evidence-informed CHIA proposal that explicitly
  addresses the omitted reduction and the s114 diagnostic review. No new cost
  value is justified by the current results alone.

### Live execution checkpoint (Dec 3, 2026, 21:07 UTC)

Canonical branch `codex/saturn-cost-model-implementation` is at pushed commit
`99452f3c9`. This records the direct-strided two-boot repeat and CHIA's
evidence-informed follow-up; the focused generic-C suite passed 43 tests. Two
additional read-only reviewers could not run because their code-mode host was
missing; they made no changes and contacted no hardware.

- **What the long TSVC records establish:** both s114 and s2102 UART logs show
  Linux boot through `S99run` and FireMarshal's launch line. They contain no
  runner/role marker, correctness output, cycle row, PASS, or clean shutdown.
  The exact S99run command is `sh /root/saturn-generic-c/run.sh`. The archived
  s114 runner placed `SATURN_GENERIC_C_BEGIN` only after result-directory
  creation and an identity-file write; its absence could mean the script was
  never entered or that it stalled in these initial filesystem operations.
  Thus the records narrow the stall to the S99run-to-runner/setup boundary,
  but do not establish whether the workload ELF ran or identify a root cause.
  The growing simulator cycle count is not guest progress.
- **Workload-size check:** bound s114 source builds with
  `TSVC_ITERATIONS=10` and `LEN_2D=256`; its `BENCH_ITERS(200,256)` outer loop
  clamps to one iteration, for 32,640 triangular body iterations per call.
  This makes benchmark computation alone an implausible explanation for a
  multi-hour wait if the selected function was reached. It remains a static
  source bound, not evidence that the guest entered it. Raw UART and runner
  hashes plus source hashes are in
  [`tsvc-timeout-guest-progress-followup-20261203.json`](hardware_review/characterization/tsvc-timeout-guest-progress-followup-20261203.json).
- **Runner observability change:** the generic-C `SATURN_GENERIC_C_BEGIN`
  marker now prints before `test`, `mkdir`, or any guest filesystem write. The
  existing role begin/end and optional 60-second CPU-tick markers remain. This
  creates distinct observations for FireMarshal launch, shell-script entry,
  runner/probe setup, role invocation and role CPU-time advancement. CPU ticks
  still do not prove loop iterations, and instrumented runs remain diagnostic
  only. Local generic-C tests pass 43/43; the marker change is not yet present
  in an image or target run.
- **Hardware status:** the two latest direct-strided stage directories have
  terminal completion receipts, and the bounded recent-stage inventory showed
  no newer generic-C stage. Those are saved receipts, not a live worker
  preflight. Obtain a fresh per-worker formal preflight immediately before
  staging/dispatch.
  Worker1/worker2 have not yet been freshly re-admitted during this checkpoint.
- **Next experiments:** after pushing the runner change, use the generic-C
  lane for (1) one instrumented s114 diagnostic with a 900-second exact-task
  watchdog, role markers, and 60-second guest CPU ticks, and (2) a fresh
  reduction-v2 repeat on the other worker to add a second hardware mechanism.
  Build/infrasetup sequentially to avoid overlapping large image syncs; dispatch
  concurrently only after both images verify and each worker's fresh preflight
  passes. Preserve any no-marker/partial-output outcomes and stop only through
  the reviewed exact-task cleanup. Do not retry s2102 or interpret diagnostic
  cycles as performance. Follow with short held-out memory/arithmetic screens
  and feed correctness/codegen/timing back into CHIA.

### Live execution checkpoint (Dec 3, 2026, 20:53 UTC)

Canonical branch is `codex/saturn-cost-model-implementation`; previous pushed
checkpoint is `8d69926b4`. This checkpoint records a second valid hardware run
for the short direct-strided C batch, its cross-boot comparison, the CHIA
follow-up, and the guest-progress interpretation. These are exploratory
kernel results; no global coefficient is selected.

- **TSVC timeouts and guest progress:** the preserved s114/s2102 sample002
  attempts ran 23,909 s and 19,815 s. Their records contain only S99run
  launcher output, no result tree or rows, no successful FireSim completion,
  and no clean shutdown. The attempts remain unknown outcomes; rising target
  cycles are simulator activity, not evidence of guest or benchmark progress.
  The root cause is still unresolved. Do not rerun those full contracts
  unchanged. The current generic-C runner has guest-entry, RVV-probe,
  hash-bound role begin/end and collection markers; 60-second guest CPU-tick
  sampling is optional, diagnostic-only, and proves CPU time rather than
  loop iterations.
- **Current short guest marker validation:** worker2 sample002 of
  `direct-strided-boundary-v1` completed in 177.93 manager seconds. UART shows
  exact `SATURN_GENERIC_C_BEGIN`, VLEN=256 probe pass, all five hash-bound
  role begin/end pairs, collection success, FireSim pass, and clean powerdown.
  The full output oracle passed and all 30 target rows per role validated.
  This run used `progress_interval_seconds=0`; periodic CPU ticks were not
  sampled because this was a performance run. Role markers still establish
  which complete role invocations ran. This proves the current small generic-C
  guest can run; it does not diagnose the older TSVC attempts.
- **Cross-boot hardware repeat:** worker1 sample001 and worker2 sample002 use
  the same manifest and five exact ELF hashes on the accepted AGFI, driver,
  VLEN256/DLEN128 configuration. Both passed the full oracle, RVV probe, 30
  rows per role, clean shutdown and idle postflight. Per-role/per-kernel raw
  medians and ranges are in
  [`direct-strided-boundary-v1-hardware-repeat-20261203.json`](hardware_review/characterization/direct-strided-boundary-v1-hardware-repeat-20261203.json).
  Cross-boot median differences are at most 1.23% across 30 role/kernel
  groups. Request=2 matches scalar timing at stride176 N=8/16/32 and beats
  parent request=1 vector code by 65%, 55%, and 23%, respectively. Request=0
  vector direct stores remain slower than scalar at N=16/32. These results
  replicate a bounded hot-cache kernel observation; `rdcycle` semantics are
  unverified and this is not application performance or a global cost-unit
  calibration.
- **CHIA feedback:** prior-evaluation hash
  `50cf79065ebc9263f71f245d3a2edbecfb60b9241e6a8685c872a0ffd32b94dc`
  passed the existing hash-bound loader. `gpt-6-sol` assessed proposal
  `saturn-proposal-20261203t201251z-b0561648` as confirmed for its fixed
  stride176 prediction and generated
  `saturn-proposal-20261203t205152z-b6917639` (SHA-256
  `835f0f06b37c35513914b2cc3dbe09569d7e0261d64e342f134af322d795337b`).
  The follow-up is measurement-only and asks for matched s114/s2102 data. It
  selected no model value. Defer those long workloads until the requested
  short, batched C screens cover another trip/stride boundary and at least one
  additional mechanism; the proposal is preserved, not discarded.
- **Worker status:** worker2 guarded run completion returned 0; fresh
  postflight hash `9302000655572b440950b6fb9cf63ab871574839454f89eedf10496a9b60a9ae`
  reports idle and 23,232,139,264 free bytes. Worker1 fresh read-only
  preflight hash `b3abd043b776716584d9f28784d5b0e3414f68bda94fa974034db8afdad64524`
  reports idle and 19,311,366,144 free bytes. No task is active. The accepted
  AGFI/driver/bootbinary and trigger helpers are unchanged.
- **Evidence preservation:** manager-side worker2 stage, receipts, FireSim
  run log and result tree were copied to private scratch archive
  `direct-strided-boundary-v1-results-20261203/worker2-sample002/manager-evidence.tar.gz`
  (SHA-256
  `58558f88ffd7a4dd62f29e304a3f2db22f37cca08fd29ecba9c60bafbc4ff9e6`).
  Its 64 regular files were hash-compared against manager source files
  (manifest SHA-256
  `49764ed9853925578004332445f718fa0c7cd14eca6916d9611278b34037bf33`).
  Raw UART/guest evidence stays outside Git. The exact CHIA evaluation,
  role-projection receipts, proposal, and sanitized repeat record are
  committed with this checkpoint.
- **Next:** prioritize short batched C candidates with meaningful codegen
  boundaries, including a held-out memory stride/trip case and a compact
  additional mechanism (for example reduction or arithmetic). Feed GCC cost
  traces, codegen, correctness and raw target results back through the CHIA
  proposer. Keep s114/s2102 root-cause work parallel and bounded; any diagnostic
  must report guest markers separately from simulator heartbeat and use the
  reviewed exact-task stop plus idle postflight. Return to TSVC performance
  runs only after the short-kernel screens produce usable progress and timing
  feedback.

### Live execution checkpoint (Dec 3, 2026, 20:15 UTC)

Canonical branch is `codex/saturn-cost-model-implementation`, primary worktree
`/tmp/saturn-canonical`, pushed checkpoint `bdfa3dd8c`; the exact consumed-ID
retention fix below is pending its own commit. The direct-strided
short C batch has now completed on worker 1. The sanitized result, preserved
worker2 boot failure, CHIA proposal, and timeout plan are recorded in this
checkpoint; private raw UART and guest files remain outside Git.

- **s114/s2102 timeout status:** sample-002 tasks are stopped and classified
  as unknown-outcome timeouts, not benchmark failures. They ran about 6.64 h
  (s114) and 5.50 h (s2102); UART ended at S99run's FireMarshal launch with
  no guest-runner or exact-ELF role markers, output rows, or clean shutdown.
  The earlier observation that simulator cycles advanced proves only
  simulator activity. Those runs cannot establish that an ELF started or
  consumed CPU. The evidence does not identify the underlying hang. Do not
  rerun either full contract unchanged.
- **Progress signals:** generic-C guest output separates
  `SATURN_GENERIC_C_BEGIN`, RVV-probe pass, hash-bound role begin/end, result
  collection, FireSim completion, and clean shutdown. An opt-in 60-second
  `/proc/<pid>/stat` tick monitor is diagnostic-only and perturbs guest
  scheduling; rising ticks establish process CPU time, not loop iterations.
  Use runner/role markers plus tick deltas for a bounded s114 diagnostic if
  needed. Simulator heartbeat remains separate from guest progress.
- **Short direct-strided batch:** six fixed kernels (direct store at 1024-byte
  stride and load/add/store at 176-byte stride, N=8/16/32), 256 calls and five
  alternating raw/control trials per kernel/ELF. Five unique roles are scalar,
  stock Rocket, Saturn parent, request=2 and request=0; issue=1 is an exact ELF
  alias of stock and was excluded. Worker 1 completed the RVV probe, all five
  correctness checks, 30 timing rows per role, and clean shutdown. Sanitized
  cycles and ELF/provenance bindings are in
  [`direct-strided-boundary-v1-hardware-results-20261203.json`](hardware_review/characterization/direct-strided-boundary-v1-hardware-results-20261203.json).
  The readable per-kernel table and interpretation are in
  [`direct-strided-boundary-v1/README.md`](hardware_review/characterization/direct-strided-boundary-v1/README.md).
  For stride-176 N=8/16/32, request=2 scalar medians were 36.10/74.10/216.11
  cycles per call, versus Saturn-parent vector medians 104.16/165.12/282.28.
  The direct-store request=0 vector cases were slower at N=16/32. The small
  request=0-versus-parent N=16 stride-176 difference is within overlapping
  trial ranges. This is one successful hot-cache boot; raw `rdcycle` semantics
  are not independently certified, so this does not justify a global setting.
- **Second worker outcome:** the matched worker2 image hit a Linux kernel panic
  before generic runner entry. It produced zero workload/cycle rows and is
  retained separately as boot/platform failure evidence. Both workers passed
  idle postflight after their tasks; worker1 had about 19.3 GB and worker2
  about 25.4 GB free in those receipts. Obtain fresh strict preflight before
  any new task.
- **CHIA:** using the isolated existing CHIA/Codex runtime and `gpt-6-sol`, one
  hash-bound proposal consumed the direct-strided hardware summary, local
  codegen, s114 profitability boundary, and timeout record. It proposes a
  bounded request coefficient 1→2 sensitivity, predicting scalar code for
  the tested stride-176 loops while retaining direct-store decisions. It is
  saved under
  [`direct-strided-boundary-v1/`](hardware_review/characterization/direct-strided-boundary-v1/)
  as proposal `saturn-proposal-20261203t201251z-b0561648` (proposal SHA-256
  `cb760f78…bf55b69`, invocation/evidence manifest also recorded there).
  The coefficient has not been implemented or selected; next evaluate it on a
  second valid independent boot and a held-out case, then return the result to
  CHIA. Do not treat the worker2 boot panic as candidate evidence.
- **Next:** obtain fresh preflight, then perform one bounded worker2 repeat of
  the identical short batch to test cross-worker/boot repeatability. Preserve
  a short timeout. Separately, use the existing marker-enabled diagnostic
  mode for one s114 role under a short watchdog only if its exact bundle
  remains admissible; record runner start and CPU-tick changes, and stop on
  boot failure or no progress. This diagnostic cannot become performance
  data. Continue other short compiler-boundary kernels while diagnosing TSVC.
- **Staging guard follow-up:** an attempted stage-only preparation for the
  worker2 repeat correctly failed closed because its pinned FireSim tree still
  has the exact untracked descriptor and README from failed sample 001
  (`saturn-generic-c-ea03ea63c82b9723586aa870`). No stage directory, image,
  lease, or task was created. That exact ID is now added to the retained
  source-status-only list, with a test; the adapter suite passes 43/43. After
  this small fix is pushed, refresh only the isolated manager adapter copy,
  stage a fresh sample, and obtain current preflight before any build or run.
- **Independent review:** focused subagents were asked to audit the timeout
  evidence and hardware interpretation. Their code-mode host executable was
  unavailable, so they made no edits and did not touch hardware; the primary
  agent verified the private manager receipt hashes directly.

### Live execution checkpoint (Dec 3, 2026, 19:16 UTC)

Canonical branch is `codex/saturn-cost-model-implementation`, primary worktree
`/tmp/saturn-canonical`, current pre-checkpoint commit `d961505ea`. This
checkpoint adds a fixed short C direct-strided sensitivity batch; it has not
been staged or run on hardware.

- **s114/s2102 timeout interpretation:** their sample-002 tasks are preserved
  as unknown-outcome timeouts. UART ended at the S99run FireMarshal launcher;
  those guest versions did not emit guest-entry/role markers or target rows.
  Simulator heartbeat/cycle advancement therefore proves simulator activity,
  not benchmark start or progress. Do not repeat either full TSVC contract
  unchanged. Generic-C stages now have workload-entry, RVV-probe, exact-ELF
  role-entry/exit, and collection markers. Optional `/proc/<pid>/stat` user /
  system tick sampling is diagnostic only because its second guest process
  perturbs timing. The focused timeout agent could not read artifacts because
  its code-mode host executable is missing; it made no edits. No cause for the
  long runs is established.
- **New short direct-strided C batch:** `direct_strided_boundary_v1/` has
  `kernels.c`, `bench.c`, `build.py`, and a protocol/design README. It measures
  six cases (1024-byte direct store and 176-byte load/add/store at N=8/16/32),
  with 256 calls and five alternating-order raw/control trials per case and
  role. Five unique roles are fixed: scalar, stock Rocket tune, Saturn parent
  (issue=0/request=1), request=2, and request=0. The screening issue=1/request=1
  profile is byte-identical to stock (`6e991879…3f155d`) and is excluded from
  execution to avoid a duplicate ELF run. The five fixed ELF hashes and target
  contract are in
  [`direct-strided-boundary-v1.json`](microbench/generic_c_lane_v1/direct-strided-boundary-v1.json);
  manifest SHA-256 is `2d504355…7782819`.
- **Codegen result (local only):** stock/issue1 and parent leave the 1024-byte
  stores scalar; request=0 emits `vsse32.v` for N=16/32 but not N=8. For the
  176-byte load/add/store, stock vectorizes N=16/32 only; parent vectorizes
  N=8/16/32; request=2 scalarizes all tested cases; request=0 vectorizes all.
  All six compiled profiles passed the full-array oracle under QEMU VLEN=128
  and 256; `vlenb` was independently read back as 16/32 bytes. QEMU timing rows
  are protocol smoke only, not performance evidence. Vectorizer dumps contain
  multiple candidate-mode attempts; the checked-in codegen record retains
  those raw cost messages but reports final decisions from ELF disassembly:
  [`direct-strided-boundary-v1-local-codegen-20261203.json`](hardware_review/characterization/direct-strided-boundary-v1-local-codegen-20261203.json).
- **Local validation:** exact scratch bundle intake and ELF hashes passed
  `verify_bundle`; all five unique QEMU stdout streams passed the fixed 30-row
  parser at VLEN=128/256. Generic-C adapter tests pass 43/43 and structural
  proposer tests pass 35/35. QEMU cycles are explicitly excluded. The harness
  uses `fence iorw,iorw`, validates accumulated returns and every touched and
  untouched output element, and documents `rdcycle` semantics as
  uncertified. Raw target cycles are primary if a run is later admitted;
  control subtraction remains diagnostic. This hot-cache small-kernel probe
  does not predict cold-memory or application behavior.
- **Worker state:** a direct read-only check through the manager at 19:16 UTC
  found both workers idle on the accepted AGFI/driver/SDK. Worker1 had
  21,501,050,880 bytes free; worker2 had 27,611,385,856 bytes free. The manager
  SSH identity worked. This was a worker-state read, not formal platform/source
  preflight. The last strict per-worker preflight receipts are from 18:42 UTC
  and have expired; obtain fresh preflight against the exact new stage before
  any image construction or dispatch. No stage, image, reservation, or task
  was created in this checkpoint.
- **Storage:** home has 2.6 GiB free; scratch has about 32 GiB free. Keep build
  outputs and bundles on scratch. Do not copy raw QEMU dumps or licensed
  workloads into Git.
- **Agent state:** two focused review continuations were attempted for timeout
  evidence and C-batch methodology, but their shared code-mode host is still
  unavailable; neither edited files or touched workers. Continue local review
  directly rather than waiting on them.
- **Next:** push this locally validated fixed contract and report. Then perform
  manager-side bundle intake and fresh strict preflight for each selected
  worker. If all gates pass, run the bounded five-unique-ELF batch with normal
  guest markers, validate correctness and collection, and postflight. Do not
  rebuild the compiler, base image, trigger, driver, or FPGA image. If a worker
  run stalls, distinguish simulator heartbeat from runner/role markers and
  preserve unknown outcomes instead of calling them slow benchmark execution.
  After valid target feedback, update the evidence packet and have CHIA explain
  how those measurements alter its next structural or numerical proposal.

### Live execution checkpoint (Dec 3, 2026, 17:10 UTC)

Canonical branch `codex/saturn-cost-model-implementation`, worktree
`/tmp/saturn-canonical`; the previous committed checkpoint is `45551f859`.
The active issue-boundary TSVC runs that were still listed as running above
have now been stopped safely and classified as timeouts with unknown benchmark
outcomes:

- **s114 issue-boundary sample 002, worker 2:** exact image
  `8ae1b947693c86065abfa09541124bcc75f76b40ae2abe0de317e1de4df9042f`, plan
  SHA-256 `f45dc2d2d422a2b1393379583d6fb956702067c4065e87c6a0bac05cbed4d9de`.
  It ran from 10:17:40 to 16:56:09 UTC (23,909 s). UART ended at
  `launching firemarshal workload run/command`; no role output, correctness,
  target-cycle row, FireSim PASS, or clean-shutdown marker was collected. The
  reviewed exact-stage FireSim kill stopped the simulation; the FireSim
  process exited 137. The manager wrapper's returncode 0 records that the
  cleanup operation completed, not that the guest workload succeeded.
- **s2102 request-cost sample 002, worker 1:** exact image
  `cbac8d4ce38bf3c276b99b3706f55c28044bda510aff3e3b97f171f1906738f0`, plan
  SHA-256 `a2982d3ecb05202be21a766c11c5bbdd006f01d20e6ae859f1f838095c15a0a2`.
  It ran from 11:32:43 to 17:02:58 UTC (19,815 s). Its UART likewise ended at
  the S99run launcher and has no role/correctness/cycle/clean-shutdown result.
  The exact-stage FireSim kill stopped it; the FireSim process exited 137.
- These attempts are **not** correctness failures, compiler failures, RTL
  diagnoses, or performance data. Do not use them in CHIA feedback. Full
  sanitized identities, hashes, and limitations are in
  [`tsvc-s114-s2102-sample002-timeouts-20261203.json`](hardware_review/characterization/tsvc-s114-s2102-sample002-timeouts-20261203.json).
  Stage snapshots, results, UART, and kill logs were archived under the
  private scratch directory recorded in that receipt and each compressed
  archive was verified. Guest images and unique evidence remain preserved.
- Both workers passed fresh strict read-only postflight using the existing
  exact retained-descriptor list; no source pins, accepted image/driver, or
  verifier guard were changed. Worker 1 has 23,698,972,672 bytes free and
  worker 2 has 29,801,062,400 bytes free. The previously verified cleanup had
  recovered 5,368,725,504 bytes on worker 1 and 3,221,237,760 bytes on worker
  2. Exact postflight receipts are private in the archive referenced above.
- The fresh postflight initially failed because only the current stage ID was
  passed while the pinned FireSim worktree also contained previously reviewed
  retained descriptors. The retry used the generic lane's full bounded
  `stage_workload_allowlist` plus the exact current stage ID; it passed on
  both workers. I added only the two exact timed-out descriptor IDs to that
  bounded list and made `stage()` revalidate every workload against its newly
  generated exact stage name. No new wildcard or non-descriptor path is
  admitted. The generic-C lane unittest suite passes 39/39.
- **Next hardware work:** the fixed reduction-cycle-v2 bundle is already
  locally verified (manifest SHA-256
  `7cab87ad8071909024da8587b7fac74e4ce2df4f5a4afcc2750f568029fb9cdf`, private
  bundle SHA-256
  `084f720d36d756e69cd61a8618082b00ed8ec03436243656fe62f9908139975e`). It
  contains two distinct QEMU-correct N=8 ELFs (scalar and Saturn); Rocket is
  byte-identical to Saturn and excluded. Prepare fresh unique stages on the
  two idle workers, verify each exact bundle/platform/plan and fresh preflight,
  then use bounded one-batch pilots. Treat these as exploratory, not as a
  replacement for held-out TSVC or application validation. Do not retry the
  timed-out s114/s2102 contracts unchanged.
- CHIA follow-up has been redirected to the valid DIV/REM sample-003 evidence
  and existing cost/codegen records. It must avoid the rejected duplicate
  element=4 experiment and unsupported unsigned-only split; an s114/s2102
  timeout is explicitly non-evidence. Next CHIA call should propose a new
  reachable consumer or state that current structure is adequate. TraceRV and
  kernel-panic analysis remain parallel workstreams, not prerequisites.

### Live execution checkpoint (Dec 3, 2026, 16:34 UTC)

Canonical branch `codex/saturn-cost-model-implementation`, worktree
`/tmp/saturn-canonical`, HEAD `5e6d11e08` before this documentation update.
The numeric CHIA proposal/evaluation binding change is pushed. The structural
proposer has 33 passing tests; the generic-C lane has 39 passing tests.

- **s114 issue-boundary sample 002, worker 2:** existing manager adapter PID
  3972216 and FireSim PID 1414661 remain active; stage
  `tsvc-s114-direct-strided-cycle-v1-worker2-sample002-20261203`, image
  `8ae1b947…`. At 16:34 UTC the worker heartbeat read
  1,349,552,569,536 cycles / 22,578 simulated seconds. The UART reached
  `S99run` and FireSim's exact status reports the simulation still running.
  Its guest runner executes five correctness-gated roles sequentially and
  stores role output inside the guest until FireMarshal collection at clean
  exit. No per-role result, correctness receipt, cycle summary, completion, or
  postflight exists yet. The advancing heartbeat confirms simulator progress,
  not workload completion or performance.
- **s2102 request-boundary sample 002, worker 1:** existing manager adapter PID
  3992254 and FireSim PID 931078 remain active; stage
  `tsvc-s2102-request0-worker1-sample002-20261203`, image `cbac8d4c…`. At
  16:34 UTC the worker heartbeat read 1,079,760,667,694 cycles / 18,079
  simulated seconds. UART reached `S99run`; FireSim reports the task still
  running. Its two correctness-gated roles write results inside the guest
  until clean exit. No correctness, target-cycle, completion, or postflight
  receipt exists. This is simulator progress only.
- Both current worker filesystems remain available: 23 GB free on worker 1
  and 28 GB free on worker 2. The prior receipt-bound cleanup manifests and
  active images are preserved. No worker state was changed in this checkpoint.
- No new CHIA proposal was issued while the current s114/s2102 results remain
  unavailable. The existing DIV/REM proposal reviews and hash-bound evidence
  chain remain committed; the numeric CHIA follow-up interface requires exact
  candidate values in evaluation receipts. Two attempted independent source
  surveys could not read files because their shell-host executable was
  unavailable; they made no changes. Main-coordinator shell access works.
- Next: continue monitoring these exact two tasks without restarting them.
  When either completes, validate all role outputs, expected cycle rows,
  counter-scale gates, clean shutdown and fresh idle postflight before using
  its measurements in CHIA or dispatching reduction-cycle-v2. Keep local
  evidence analysis moving, but do not infer performance from heartbeat,
  elapsed simulation time, or the growing manager status log.

### Live execution checkpoint (Dec 3, 2026, 16:16 UTC)

Canonical worktree `/tmp/saturn-canonical`, branch
`codex/saturn-cost-model-implementation`, HEAD `8248e40dc` before this
checkpoint update. The fixed reduction-cycle-v2 contract/adapter/tests and
the CHIA evidence/review chain are committed and pushed at `8248e40dc`. The
focused generic-C suite passes all 39 tests. No worker task was started,
stopped, or changed while validating them.

- **s114 issue-boundary sample 002, worker 2:** same manager adapter PID
  3972216 / FireSim PID 1414661, image `8ae1b947…`, stage
  `tsvc-s114-direct-strided-cycle-v1-worker2-sample002-20261203`. At
  16:16:57 UTC its heartbeat reached `1,287,603,297,093` cycles / `21,546`
  simulated seconds. FireSim was `R+` at 99.9% CPU. It remains in the same
  `S99run` guest launch; no role result, correctness, cycle-summary, or clean
  shutdown receipt exists. This is simulator progress only.
- **s2102 request-boundary sample 002, worker 1:** same manager adapter PID
  3992254 / FireSim PID 931078, image `cbac8d4c…`, stage
  `tsvc-s2102-request0-worker1-sample002-20261203`. At 16:16:57 UTC its
  heartbeat reached `1,017,530,966,984` cycles / `17,042` simulated seconds.
  FireSim was `R+` at 99.9% CPU. It remains in `S99run`; no result,
  correctness/cycle summary, or shutdown receipt exists. This is not a
  performance result. The two jobs remain the only active hardware tasks.
- Worker filesystems had 28 GB free on worker 2 and 23 GB on worker 1 in the
  latest direct check. The verified cleanup manifests and active task artifacts
  remain untouched.
- **Reduction probe v2 is locally ready, not dispatched.** Fixed N=8 scalar
  and Saturn ELFs pass QEMU functional checks; the Rocket-tuned screening ELF
  is byte-identical to Saturn and excluded from the bundle. The Saturn trace
  vectorizes `reduce_sum` and `scalar_transfer_sum`, estimated VF=2, body cost
  3, scalar iteration cost 2, prologue/epilogue 4+4, threshold 8. The probe
  therefore sits exactly at the compiler's local threshold, but measures
  loads, adds, reduction, scalar result materialization, and wrapper overhead
  together. Raw cycles are primary and subtraction diagnostic only; hardware
  counter semantics remain unverified. Manifest SHA is
  `7cab87ad8071909024da8587b7fac74e4ce2df4f5a4afcc2750f568029fb9cdf`; the
  private bundle SHA is `084f720d36d756e69cd61a8618082b00ed8ec03436243656fe62f9908139975e`.
  Sanitized trace/codegen details are in
  `hardware_review/characterization/reduction-cycle-v2-local-record-20261203.json`.
- **DIV/REM evidence remains valid at N=8 only.** Sample 003 repeated the
  exact sample-001 manifest/ELFs and reproduced the primary ranking within
  0.08% for selected raw medians. For small u32 DIV, parent vector code is
  about 536 cycles/call while the scalarized element=4 role is about 163;
  small u64 DIV is about 536 vs 291. N=256 is partial because one role failed
  the counter-scale gate. These are preliminary harness results, not GCC cost
  units, a global coefficient recommendation, or proof of counter semantics.
- **CHIA has now consumed and revised its own proposals based on review.** Its
  first gpt-6-sol call redundantly proposed rerunning completed DIV/REM N=8
  roles; manual review rejected that. The second proposed a new unsigned
  DIV/REM category, but inspection of the exact GCC snapshot showed
  `adjust_stmt_cost()` already routes `TRUNC_DIV_EXPR`/`TRUNC_MOD_EXPR` through
  dedicated issue and estimated-element parameters; no signed/unsigned data
  justify another split, so that proposal is deferred. After those findings
  were returned as hash-bound supplemental evidence, the third proposal
  correctly reframed the active s114 issue=3 versus issue=4 run as a
  measurement-only test with performance direction unknown. Review accepts
  that interpretation, pending completion/correctness/counter/clean-shutdown
  gates. The proposal is
  `hardware_review/characterization/saturn-proposal-20261203t161345z-e3bf6323.json`.
  The three proposal records, two reviews, and evidence manifests are
  retained in `hardware_review/characterization/saturn-proposal-20261203*`
  and `divrem-followup-evidence-20261203*.json`. No model patch or coefficient
  change resulted; this is evidence-driven proposal refinement, not yet a
  completed optimization iteration. The structural proposer now accepts
  hash-bound follow-ups to measurement-only priors and numeric priors that bind
  exact parameter names/baselines/candidates; numeric evaluations must echo
  the candidate values. Structural priors still require an implemented-patch
  hash. The two historical numeric DIV/REM proposals lack structured parameter
  bindings and are preserved as history, not accepted for formal follow-up.
  The 33 structural-proposer tests and 39 generic-C adapter tests pass. This
  lets future s114 feedback and numerical CHIA experiments use the normal
  prior-evaluation path with explicit provenance.

Next: continue monitoring the same two hardware task handles until validated
terminal receipts; do not start reduction-v2 before one worker passes idle
postflight. Keep work local in parallel on CHIA evidence integration and
candidate preparation. Any next short experiment should batch measurements
and avoid retaining redundant ELF roles.

### Live execution checkpoint (Dec 3, 2026, 15:28 UTC)

This checkpoint records the same two active FireSim tasks; neither was
restarted, duplicated, or stopped. The canonical worktree is
`/tmp/saturn-canonical`, branch
`codex/saturn-cost-model-implementation`, at `b26e51a72` before this
documentation update. The worktree was clean at inspection.

- **s114 issue-boundary sample 002, worker 2:** manager adapter PID 3972216
  and worker FireSim PID 1414661 remain active. At 15:26 UTC elapsed time was
  5h09m; FireSim remained runnable at 99.9% CPU. The manager reports one
  simulation running. Its `runworkload.started.json` binds image `8ae1b947…`,
  workload `tsvc-s114-direct-strided-cycle-v1`, sample 2, plan SHA-256
  `f45dc2d2…`, and preflight SHA-256 `d457e653…`. No completion,
  guest-validation, cycle-summary, postflight, or clean-shutdown receipt is
  present. The guest reached `S99run`; output is redirected to its guest
  filesystem. This establishes active simulator progress, not workload
  completion or correctness.
- **s2102 request-cost sample 002, worker 1:** manager adapter PID 3992254 and
  worker FireSim PID 931078 remain active. At 15:26 UTC elapsed time was
  3h54m; FireSim remained runnable at 99.9% CPU. The manager reports one
  simulation running. Its `runworkload.started.json` binds image `cbac8d4c…`,
  workload `tsvc-s2102-cycle-v1`, sample 2, plan SHA-256 `a2982d3e…`, and
  preflight SHA-256 `0638973b…`. No completion, guest-validation,
  cycle-summary, postflight, or clean-shutdown receipt is present. Both roles
  remain bound to selector `s2102` and custom seed 17. Process CPU and log
  growth are not correctness or timing evidence.
- **Worker storage recovery completed on both workers.** A bounded inventory
  found 36 top-level guest images under worker 1 `sim_slot_0` and 49 under
  worker 2; their `rsyncdir` subdirectories occupied about 70.9 GB and 19.9 GB
  before cleanup. On worker 1, five completed 1-GiB rootfs copies were matched
  to stage/image receipts and retained manager copies by SHA-256, then removed
  only from `rsyncdir`. On worker 2, three completed 1-GiB copies were
  similarly receipt/hash-verified and removed only from `rsyncdir`. The
  current active images and all top-level worker copies were excluded.
  Worker 1 recovered 5,368,725,504 bytes; worker 2 recovered 3,221,237,760
  bytes. Available space is now 23,700,168,704 bytes (93% used) on worker 1
  and 29,810,622,464 bytes (91% used) on worker 2. Manifests are
  `worker1-image-cleanup-20261203.json` (SHA-256
  `628f0be92e67dbf9213f92dbea6fa6367a1eacc022627cc4ce00f068e4a43ba1`) and
  `worker2-image-cleanup-20261203.json` (SHA-256
  `ca5b6d0b0268049b074bdb9a490c55daf92fa8dab2f10dc592eef26eee63c19b`),
  retained on the manager and scratch. No active task or accepted platform
  artifact was modified.
- **CHIA proposal runtime restored on scratch.** A small isolated Python 3.12
  environment is at
  `/scratch/trazzaque/Corey/chia-proposer-runtime-20261203`; it uses the
  previously recorded CHIA versions Ray 2.54.0, MCP 1.27.1, Pydantic 2.12.4,
  and FastAPI 0.121.0. With `PYTHONPATH=/scratch/trazzaque/chia_262`,
  `chia.models.codex.CodexLLM` imports successfully and proposer CLI help
  resolves; host `codex-cli` is version 0.160.0. The authenticated model-call
  path has not yet been exercised. No credentials or session files were
  inspected or modified, and no new proposal was generated. Once valid pilot
  receipts arrive, require CHIA to assess its prior prediction using s114,
  s2102, and DIV/REM sample-003 evidence. The earlier proposal-only record was
  measurement-only and is not an optimization iteration.
- Both active tasks and manager stage receipts were checked read-only after
  cleanup. No new task, platform change, or dispatch occurred. Two
  reasoning-only subagent reviews completed; they supplied evidence-validity
  gates for the s114/s2102 interpretations and cleanup safeguards. Earlier
  shell-dependent agent audits remain unavailable and changed no files.

Next: continue polling the same task handles and manager status. Do not infer
workload progress from CPU or log growth alone. On completion, validate role
correctness, cycle gates, outputs, and shutdown; preserve raw receipts
privately; then perform fresh idle postflights. Keep both workers on their
current pilots until terminal receipts, then use CHIA for an
evidence-bound proposal→implementation→measurement→feedback iteration and
prepare short, batched memory, reduction, arithmetic, and VLS/VLA candidates
while retaining held-out workloads.

#### Workload-size interpretation

Read-only inspection of the exact ELF disassembly and checked-in runner
contracts resolved an ambiguity about the long wall time. In the s114 build,
`TSVC_ITERATIONS=10` and `LEN_2D=256`; therefore
`BENCH_ITERS(200, LEN_2D)` evaluates to one outer repetition, and each selected
s114 implementation plus its reference executes the triangular 32,640-element
loop once. The five-role stage runs both functions for each role. In s2102,
`100 * BENCH_ITERS(1, LEN_2D)` evaluates to 100 full 256×256 store passes
(6,553,600 element stores per role); its two roles therefore do substantially
more memory work. This makes the relative runtimes less surprising, but does
not explain the absolute duration or prove guest-level progress. Contracts:
`microbench/generic_c_lane_v1/tsvc-s114-direct-strided-cycle-v1.json` and
`microbench/generic_c_lane_v1/tsvc-s2102-cycle-v1.json`.

These contracts collect one measured invocation per kernel-selector and role
(s114 plus s114_ref for each s114 role; one s2102 invocation for each of its
two roles), with correctness checks outside the timed region. They do not
collect repeated timing trials. Thus any eventual role ranking is a bounded
pilot result, with no estimate of within-boot variation. Keep it exploratory.
For subsequent batches, use a
source-derived short-loop companion where it preserves the compiler decision
under study, and run a small number of balanced trials. Label that as a kernel
microbenchmark rather than full TSVC performance; do not change these active
stage contracts.

### Live execution checkpoint (Dec 3, 2026, 13:36 UTC)

This checkpoint refreshes the live status only; no task was restarted or
duplicated. The canonical branch is
`codex/saturn-cost-model-implementation`, HEAD `59b6d1d29` before this
checkpoint. Worktree was clean at inspection.

- **s114 direct-strided issue boundary, sample 002, worker 2:** manager task
  adapter PID 3972216 and FireSim PID 1414661 remain alive. At 13:36:27 UTC,
  worker heartbeat was `709869413165` target cycles / `11914` simulated
  seconds; FireSim remained `R+` at 99.9% CPU. The guest reached `S99run`.
  No completion, validated cycle summary, result, or collection receipt exists
  yet. Exact stage and five-role contract remain those recorded in the 13:10
  checkpoint. Do not duplicate or terminate it while progress continues.
- **s2102 request-cost case, sample 002, worker 1:** manager task adapter PID
  3992254 and FireSim PID 931078 remain alive. At 13:36:28 UTC, heartbeat was
  `439852950927` target cycles / `7412` simulated seconds; FireSim remained
  `R+` at 99.9% CPU. It reached `S99run`; no result/collection receipt exists
  yet. The exact manifest and installed script were previously checked and
  invoke only s2102 for both roles. Do not duplicate or terminate it while
  progress continues.
- Both worker filesystems remain pressured but usable: worker 1 has about
  18 GiB free (95% used), worker 2 about 25 GiB free (92% used). No files were
  removed. Keep the active images/tasks intact; perform the receipt-bound
  historical-image cleanup only after both tasks have completed and each
  worker passes idle postflight.
- Manager-side read-only process checks confirm the same two adapters and
  FireSim tasks; there are no newly dispatched tasks. The manager identity and
  accepted platform were not changed.
- At 13:43 UTC, both active simulator heartbeats had advanced again: worker 2
  reached `736084132993` cycles / `12351` simulated seconds, and worker 1
  reached `465998208736` cycles / `7848` simulated seconds. Both FireSim
  processes remained `R+` at 99.9% CPU. The UART ends after the expected
  `S99run` launcher message; the exact guest `run.sh` redirects each binary's
  output to files in the guest disk, so no later serial text is expected.
  This confirms simulator/target-clock progress but not yet completion or
  per-role workload progress; no final result, cycle summary, or collection
  receipt exists. Keep interpreting only after the run's correctness and
  counter gates validate.
- Next: poll these same task handles, preserve each completion and correctness
  gate, then use validated s114/s2102 feedback plus the prior DIV/REM evidence
  in the next CHIA iteration. In parallel, continue a bounded audit of the
  existing CHIA runtime/evidence schema and plan a short distinct memory or
  reduction experiment; do not stage it while both workers are occupied.

#### Integrity note on DIV/REM repeat

The file `hardware_review/characterization/int-divrem-v2-worker2-repeat-20261203.json`
records a different sample (sample 002) that panicked before workload launch;
it is not performance feedback. A prior handoff mentioned a successful
sample-003 repeat. Before citing that repeat, use its own task-bound summary
and correctness/counter-gate receipts, and keep the two sample identities
separate. The sample-002 failure is preserved as an infrastructure/guest
outcome, with zero valid cycle rows.

### Live execution checkpoint (Dec 3, 2026, 13:10 UTC)

This checkpoint supersedes the 12:10 snapshot below. No experiment was
restarted; both admitted FireSim tasks are still active.

- Canonical worktree `/tmp/saturn-canonical`, branch
  `codex/saturn-cost-model-implementation`, HEAD `957771d3d` before this edit.
- **s114 sample 002 on worker 2 remains active.** At 13:07:21 UTC its
  heartbeat was `605052904773` target cycles / `10167` simulated seconds.
  FireSim PID 1414661 was running at 99.9% CPU; manager run adapter PID
  3972216 remained alive. It has run about 2h50m, reached `S99run`, and has
  emitted no completion, cycle summary, collection, or result receipt. It is
  still the fixed five-role comparison (scalar, stock, request1, request3/
  issue3, request3/issue4), one trial each. Do not duplicate or interrupt.
- **s2102 sample 002 on worker 1 remains active.** At 13:07:21 UTC heartbeat
  was `335163010869` target cycles / `5666` simulated seconds. FireSim PID
  931078 was running at 99.9% CPU; manager run adapter PID 3992254 remained
  alive. It has run about 1h35m, reached `S99run`, and has emitted no
  completion, cycle summary, collection, or result receipt. I rechecked the
  exact manager-side bundle manifest (SHA-256
  `495078dbda03f0ce0bde35c6da880ba1fb8684666a0bfbcf3f2af4dcc2892225`) and
  image's `run.sh`: scalar-control and request0 each execute
  `program s2102 --init_mode=custom_seed=17`. A stale independent review
  suggested the selector was absent; that review does not match this exact
  manifest/image. This run is kernel-specific, not a full TSVC suite. Do not
  duplicate or interrupt.
- Both workers continue advancing and show no panic. Available space remains
  about 18 GiB on worker 1 and 25 GiB on worker 2. A manager-side read-only
  cleanup audit hash-verified five worker-1 historical manager rootfs copies
  against their image receipts: DIV/REM sample 001, stride176 smoke, stride176
  samples 003–006 (one shared image), and two s116 attempts. Their manager
  hashes are preserved; the stride176 smoke has collected `guest-result` and
  `uartlog`. No worker files have been removed, and no deletion will occur
  until both workers are idle and each stage's raw evidence is checked. This
  targets several GiB of obsolete duplicate worker images while preserving
  unique evidence. The existing `saturn_space.py` verifier is SPEC-specific
  and is not being applied to generic-C stages.
- CHIA runtime is ready locally (`codex` available; configured model
  `gpt-6-sol`, high reasoning). The existing proposal's rationale was a
  measurement-only s114 boundary check and did not evaluate the DIV/REM repeat
  as its hypothesis. Independent text-only review confirms DIV/REM N=8 sample
  003 repeats the selected sample-001 ranking within 0.08%; N=256 stays
  censored because one role failed the counter-scale gate. Do not translate
  cycles into GCC cost units or infer a global arithmetic parameter. After
  current workload rows validate, the next CHIA call should explicitly assess
  the prior prediction and cite both results, compiler cost traces, assembly,
  correctness and gate status before proposing one testable follow-up.
- Two delegated shell audits could not start because the subagent code-mode
  host is unavailable. One text-only CHIA review completed; its stale s2102
  selector caveat was resolved from the exact current stage files above. No
  worker state changed for delegation.
- Next: continue polling only the same task handles; validate correctness,
  target invocation-cycle rows and clean shutdown; perform idle postflights;
  remove only receipt-bound obsolete worker copies; then run the CHIA
  feedback iteration and prepare short, batched arithmetic/reduction/VLS
  candidates. Keep panic/TraceRV work parallel and non-blocking.

### Live execution checkpoint (Dec 3, 2026, 12:10 UTC)

This checkpoint supersedes earlier Dec 3 snapshots below. The user authorized
routine cleanup of verified obsolete worker staging copies, with unique
evidence and accepted platform artifacts preserved.

- Canonical worktree `/tmp/saturn-canonical`, branch
  `codex/saturn-cost-model-implementation`, HEAD `934ebe4c7`; clean before
  this coordination edit.
- **s114 sample 002 remains active on worker 2.** At 12:08:33 UTC the worker
  heartbeat was `393482564370` target cycles / `6640` simulated seconds. The
  manager still reports one live FireSim instance and one live simulation;
  guest reached `S99run`, with no completion/result/cycle summary yet. Its
  run has been active about 1h51m. The fixed contract runs only `s114` and
  `s114_ref` for each of five roles (scalar, stock, request1, request3/issue3,
  request3/issue4); the stage script and compiler flags were checked. Do not
  duplicate or interrupt it while its target heartbeat advances.
- **s2102 sample 002 remains active on worker 1.** At 12:08:33 UTC heartbeat
  was `123650682587` target cycles / `2140` simulated seconds. Manager still
  reports one live instance/simulation; guest reached `S99run`, with no
  completion/result/cycle summary. Its run has been active about 36m. The
  fixed script passes the `s2102` selector to both scalar-control and request0
  ELFs. It has no declared manager timeout; do not ad hoc terminate it. Both
  tasks are advancing and neither has reported a panic or correctness failure.
- Worker 1 has about 18 GiB free (95% used); worker 2 about 25 GiB free (92%
  used). A bounded read-only inventory found six generic-C rootfs images on
  worker 1 and eleven on worker 2, each 1 GiB; two are the active images above.
  Manager receipts map several older images to completed/incomplete s116,
  DIV/REM, and stride176 stages. No files have been deleted. After the live
  tasks finish and workers pass idle postflight, verify each candidate's exact
  manager image receipt, raw evidence retention, worker image hash, and absence
  of mount/loop references before removing only redundant worker copies under
  the runtime lock. Preserve manager copies and receipts. The existing
  `saturn_space.py` cleanup verifier is SPEC-specific, so do not use it blindly
  on generic-C stages.
- Existing CHIA tooling is available locally (`codex` on PATH; proposer model
  configured as `gpt-6-sol`, high reasoning). Do not invoke another proposal
  until current s114/s2102 outcomes are available; then require the next
  proposal to assess prior predictions, cite DIV/REM and the new workload
  measurements, and state a falsifiable next model/codegen hypothesis.
- Agent delegation was attempted for CHIA-state and s2102-contract audits;
  both agents could not start shell commands because the code-mode host
  executable is missing. They made no changes. Continue with direct bounded
  checks rather than repeatedly spawning blocked agents.
- Next: monitor these same run handles, collect and validate full correctness,
  target cycle and clean shutdown receipts, perform idle postflights, reclaim
  verified obsolete worker copies, then feed the completed evidence into CHIA.
  Use short, batched candidates for subsequent hardware iterations; retain
  s114 and s2102's single-trial results as exploratory until repeated.

### Live execution checkpoint (Dec 3, 2026, 11:45 UTC)

This is the newest verified worker state. Earlier Dec 3 snapshots below are
historical and are superseded where they describe pre-dispatch state.

- Canonical worktree `/tmp/saturn-canonical`, branch
  `codex/saturn-cost-model-implementation`, HEAD `ca3de7306`; the worktree was
  clean at the start of this checkpoint.
- **s114 sample 002 is actively running on worker 2** from stage
  `tsvc-s114-direct-strided-cycle-v1-worker2-sample002-20261203`, workload
  `saturn-generic-c-8ae1b947693c86065abfa095`, image
  `8ae1b947693c86065abfa09541124bcc75f76b40ae2abe0de317e1de4df9042f`.
  The manager owns run PID 3972216. At 11:45 UTC the worker heartbeat was
  `310807760065` target cycles / 5261 simulated seconds, UART had reached
  `S99run`, and the manager still reported the simulation active. No result
  rows had been collected. Leave this run alone; its five roles each invoke
  the selected s114 kernel and reference under the fixed contract.
- **s2102 sample 002 is actively running on worker 1** from stage
  `tsvc-s2102-request0-worker1-sample002-20261203`, workload
  `saturn-generic-c-cbac8d4ce38bf3c276b99b370`, image
  `cbac8d4ce38bf3c276b99b3706f55c28044bda510aff3e3b97f171f1906738f0`.
  The manager owns run PID 3992254. At 11:45 UTC the worker heartbeat was
  `40856598895` target cycles / 760 simulated seconds, UART had reached
  `S99run`, and there were no collected result files yet. A live audit confirmed
  the generated guest script passes `s2102 --init_mode=custom_seed=17` to both
  binaries, so it is bounded to s2102; a prior concern that it might launch all
  TSVC kernels was incorrect. Do not stop or duplicate this run. Preserve it
  through completion or its declared health timeout, then validate the full
  output hash, cycle rows, clean shutdown and postflight.
- Worker 1 had about 18 GiB free (95% used); worker 2 had about 25 GiB free
  (92% used). Both are productive and currently occupied. Do not run storage
  cleanup against active images or task directories. After tasks complete,
  continue targeted cleanup of clearly obsolete, receipt-verified artifacts
  before staging large new images; retain unique evidence and accepted files.
- No additional agent findings were produced: the subagent execution host is
  unavailable on this machine. This is an environment limitation, not a
  research blocker; continue with direct, nonduplicative local analysis.
- Recovery inventory found other worktrees that must be preserved. The
  original `/scratch/trazzaque/Corey` worktree is on
  `research/rocket-vector-cost-model` at `5b023ff21`, 38 commits behind this
  canonical branch, with 19 modified tracked paths and many untracked research
  artifacts/builds. Its adaptive proposer/search changes alone are 616 added
  and 129 removed lines; they are not yet reconciled against this branch. A
  `gcc-vls-modeaware-source-20261202/.gitignore` symlink loop prevents a clean
  status scan. Do not clean, reset or merge that tree without a focused review.
  `/tmp/saturn-s2102-adapter-worktree` is on `codex/s2102-fixed-contract` at
  `befad0d1f` with uncommitted adapter/tests; its s2102 manifest hash matches
  the canonical manifest, while its adapter differs because canonical has
  since accumulated other fixed contracts and guard changes. Preserve it as a
  historical implementation input, not as the running adapter.
  `/tmp/saturn-targeted-current` is detached at `3a24cb3b3` with untracked
  `microbench/compiler_kernels_c/` sources and notes. No contents were removed
  or changed during this inventory.
- Next: monitor the same two task handles and heartbeat/UART, collect their
  completion receipts, validate results, then update the CHIA evidence packet
  with both DIV/REM repeat evidence and these new workload outcomes. Use the
  existing CHIA runtime for a follow-up that explicitly judges prior
  predictions before proposing one falsifiable next change. Keep kernel-panic
  and TraceRV investigation separate from these performance tasks.

### Current continuation checkpoint (Dec 3, 2026, 11:30 UTC)

This checkpoint supersedes earlier continuation snapshots below. Keep those
snapshots as history; use this section for live state. The standing guidance is
[`SATURN_RESEARCH_CHARTER.md`](SATURN_RESEARCH_CHARTER.md), and the technical
roadmap is [`SATURN_COST_MODEL_PLAN.md`](SATURN_COST_MODEL_PLAN.md).

- Canonical worktree is `/tmp/saturn-canonical`, branch
  `codex/saturn-cost-model-implementation`, pushed base `f4e6c07c`. The only
  uncommitted files at this checkpoint are the three sanitized CHIA artifacts
  listed below and this coordination update. No compiler code has been changed.
- **s114 sample 002 is still active on worker 2.** It is the fixed five-role
  bundle: scalar, stock, Saturn request=1, request=3/issue=3 and
  request=3/issue=4. It started at 10:17:41 UTC under workload ID
  `saturn-generic-c-8ae1b947693c86065abfa095` and image ID
  `8ae1b947693c86065abfa09541124bcc75f76b40ae2abe0de317e1de4df9042f`.
  At 11:29 UTC the manager still reported one simulation active. No guest
  result/output file or completed timing row had appeared. Preserve this exact
  task and do not duplicate it. The counter-scale gate and full-array oracle
  remain mandatory; QEMU cycles are not performance data. Inspect the task's
  current UART/result and manager state before any next action.
- Worker 1 is running the **infrasetup copy phase** for a fresh s2102 sample
  002; no workload has been dispatched yet. Stage plan SHA-256 is
  `a2982d3ecb05202be21a766c11c5bbdd006f01d20e6ae859f1f838095c15a0a2`, image
  ID `cbac8d4ce38bf3c276b99b3706f55c28044bda510aff3e3b97f171f1906738f0`, and
  manifest SHA-256 `495078dbda03f0ce0bde35c6da880ba1fb8684666a0bfbcf3f2af4dcc2892225`.
  Its two exact role ELFs are scalar-control
  `c213663030289e2196c7cf40e624127a245b010ad2744c685afab416af7d17d1` and
  request0 `1dcb7bf4b46aaa5d2a9453897a67e67019ca89d405a35b98f0fa649dd85a05b3`.
  Both passed the fixed QEMU matrix oracle (FNV
  `acd96c78c2c8fb25`, sum 256); this is functional validation only. The fresh
  worker-1 preflight passed at 11:26:14 UTC with the accepted AGFI/driver/shell/
  SDK. FireMarshal installed only this exact descriptor/README in the pinned
  worker-1 FireSim root. The image-only `marshal -v build -I` succeeded;
  rootfs SHA-256 is `036d655f60e3654fd8b79acc67212c34c125a9b2804610be87b871b0f9d09f5a`
  and accepted bootbinary remains `dbdf30cae7e8c88d3242c24a97591582686a0dbcc985b8b9cf34a72739673eb8`.
  `verify_image` and the exact descriptor binder passed. The six trigger-helper
  hashes matched the previous no-op receipt and `make -q` returned 0 before
  and after image construction. No protected component was rebuilt.
- During worker-1 infrasetup, the remote copy process had written about 47.8 GB
  at 11:29 UTC; worker free space was about 19.3 GB and had risen since the
  preceding sample. Continue monitoring actual bytes/free space and process
  state. If free space approaches the reviewed 2 GiB floor, stop only this
  exact guarded infrasetup and verify idle; otherwise let it finish. After
  successful infrasetup, capture its receipt, verify the image identity, run a
  fresh worker-1 preflight, then dispatch exactly one s2102 pilot through the
  guarded adapter. Stop on a guest panic, failed correctness, timeout, or guard
  error; no retry. Worker 2 remains independently occupied by s114.
- FireMarshal recovery detail: `marshal` is not on PATH after sourcing the
  FireSim manager environment. The already-installed pinned FireMarshal Python
  3.10 environment is under the Chipyard `.conda-env`; source it with nounset
  temporarily disabled, then restore strict shell options. The correct install
  command is `python3 <FireMarshal>/marshal install <stage>/workload.json`;
  `-d` is not an install option. Keep `MARSHAL_FIRESIM_DIR` set to the plan's
  pinned FireSim root during install/build. The first two launcher attempts
  stopped before FireMarshal mutation; their errors are preserved in the
  sample-002 stage logs. The corrected install used the fixed manifest and
  exact IDs; no arbitrary allowlist change was made.
- The existing CHIA proposer runtime was recovered and called once with a
  hash-bound evidence packet. It produced proposal
  `saturn-proposal-20261203t105833z-4dd6278f` (SHA-256
  `5763512dda977d7f9e8b8b9795feba3601ceea4900a910076e441d3fecdd236d`) using
  `gpt-6-sol`. It recommends finishing the already-active s114 issue=3 versus
  issue=4 target comparison; it is measurement-only, not a cost-model change
  and did not initiate s114. The proposal did not cite DIV/REM, so that result
  must be part of a later evidence package and the next proposal must explain
  what it changes based on the measured s114 outcome. Sanitized packet and
  output files are
  [`chia-evidence-v4-divrem-memory-s114-20261203.json`](hardware_review/characterization/chia-evidence-v4-divrem-memory-s114-20261203.json),
  [`int-divrem-v2-worker2-sample003-chia-summary-20261203.json`](hardware_review/characterization/int-divrem-v2-worker2-sample003-chia-summary-20261203.json),
  and
  [`saturn-proposal-20261203t105833z-4dd6278f.json`](hardware_review/characterization/saturn-proposal-20261203t105833z-4dd6278f.json).
  DIV/REM N=8 sample 003 reproduces sample 001's ranking within 0.08% for
  selected cross-run medians, with all five roles correct and passing the
  counter-scale gate; N=256 remains partial with a failed counter gate. Do not
  convert cycles directly into GCC cost units or select coefficients from it.
- Worker-1 space recovery completed before this checkpoint: 16 GiB was
  recovered from four obsolete image/rootfs copies only after they matched
  retained receipts. A unique 982 MB TraceRV capture was copied to the manager
  archive and hash-verified; its original remains intact. Fresh postflight
  found worker 1 idle with about 20.5 GB free. Do not delete further artifacts
  without the same identity/backup verification.
- Kernel panic and TraceRV remain parallel engineering workstreams, not gates
  on the compiler campaign. Existing evidence is summarized in
  [`SATURN_GUEST_PANIC_INVESTIGATION.md`](SATURN_GUEST_PANIC_INVESTIGATION.md)
  and the TraceRV characterization records. The panic's initiating fetch/next-
  PC cause remains unproven; the TraceRV smoke failed its strict expected-PC
  sequence (1/13) and cannot explain fetch behavior. Do not retry consumed
  panic/TraceRV stages or change the accepted image/driver.
- Immediate sequence: (1) continue monitoring s114 and worker-1 infrasetup;
  (2) after infrasetup, fresh-preflight and run one s2102 sample-002 pilot;
  (3) validate output/counter gates and idle postflights; (4) summarize actual
  s114/s2102 evidence; (5) send those outcomes, cost traces and existing
  hardware records through the existing CHIA proposer for a concrete
  evidence-informed follow-up; (6) locally screen and hardware-evaluate the
  next distinct memory/reduction/VLS candidate. Do not stop the overall campaign
  after either current experiment.

This file is the single coordination record for Saturn cost-model work. Update
it when the source-of-truth branch, active experiment, worker assignment, or
handoff changes. Resuming agents should read it before editing or launching a
run. Standing research and engineering guidance is in
[`SATURN_RESEARCH_CHARTER.md`](SATURN_RESEARCH_CHARTER.md); read it on every
resume. This file is live execution state; `SATURN_COST_MODEL_PLAN.md` is the
technical roadmap.

### Current continuation checkpoint (Dec 3, 2026, 10:05 UTC)

- Canonical checkout `/tmp/saturn-canonical` is clean at pushed commit
  `079ec0d0a`. That checkpoint contains the validated local s114 five-role
  candidate, its fixed bundle contract and parser/tests, plus the DIV/REM
  sample-003 feedback already summarized below. The generic-C lane has 37
  passing focused tests. Local QEMU established correctness for the s114
  artifacts but its counter-scale gate failed; QEMU cycle values are not
  performance measurements.
- **s114 sample 001 staging is consumed at the FireMarshal install gate.** Its
  manager stage plan is
  `/home/ubuntu/cs262_compiler/saturn-spec-lane/staging/tsvc-s114-direct-strided-cycle-v1-worker2-sample001-20261203/plan.json`
  (SHA-256 `c66bb5eabe047f4c7a2f6e2c0f4ef24aaef64b81ba69337826df03b0754c4385`).
  It correctly binds FireSim to
  `/home/ubuntu/cs262_compiler/saturn-spec-lane/worker2-pinned-preflight-20261202/sims/firesim`,
  but the interrupted `marshal install` used the shared checkout's
  `software/firemarshal/marshal-config.yaml` value (`../../sims/firesim`) and
  installed descriptor `saturn-generic-c-938d98e82ad7b6d4016a3ffd` in the
  shared tree at
  `/home/ubuntu/cs262_compiler/chipyard-saturn-19a07f6/sims/firesim/deploy/workloads/`.
  Descriptor SHA-256 is
  `8ee724a802ef111f30eda7c95b60e960503fbbc24b04060eb97382b72138d68c`; its
  README SHA-256 is
  `6d3d861d33303c7f2740a8effc3e5b9994b44e07e4c033cced4870f7b73966a1`.
  Neither file exists in the plan-pinned root. Preserve the mismatched stage,
  log and shared descriptor pair; do not construct an image, bind artifacts,
  dispatch, delete, or retry this stage. The FireMarshal install log SHA is
  `79e44f987b99548a13a821b27b30220b987054c53172b19eeb0aab8e5e4be633`.
  No image, FPGA task or worker mutation was started.
- Source cause is now identified from the pinned FireMarshal code: its
  `wlutil.py` maps `MARSHAL_FIRESIM_DIR` to `firesim-dir` after loading
  `marshal-config.yaml`, so the environment wins. The command sourced
  `sourceme-manager.sh`, whose `env.sh` leaves `FS_DIR` pointing at the shared
  checkout; no `MARSHAL_FIRESIM_DIR` override was applied to the install.
  Before a new stage's install, set `MARSHAL_FIRESIM_DIR` to that plan's exact
  pinned root and use FireMarshal's read-only config resolution to assert the
  resolved `firesim-dir` exactly matches. For later FireSim operations, source
  the reviewed manager environment and explicitly assert `FS_DIR`, `CL_DIR`,
  and `PATH` are bound to the stage's pinned root. Do not edit FireMarshal
  config, the pinned source, or any allowlist to work around this.
- Manager process inspection found no active FireMarshal, FireSim, QEMU,
  infrasetup or runworkload process. The latest historical read-only worker
  preflights were worker2 at about 09:55 UTC (idle, 28.8 GB free) and worker1
  at about 10:00 UTC (idle, 3.36 GB free); both have expired and must be
  refreshed before any guarded task. Worker1 remains unsuitable for a large
  guest transfer. Current raw evidence and manager receipts stay private.
- Panic/TraceRV remain parallel, unresolved engineering work: the panic's
  initiating cause is unproven, and the strict TraceRV retired-PC check failed
  1/13 expected PCs. Neither is evidence against s114 and neither blocks an
  independent admitted cost-model experiment. CHIA has not yet consumed the
  latest DIV/REM or s114 feedback; no proposer job was started in this
  checkpoint.
- Next safe route: preserve sample001 as failed at install/root binding, make
  a distinct s114 sample stage from the exact verified bundle, validate
  FireMarshal's resolved root before install, then obtain fresh source/worker
  admission. Continue only if the descriptor lands in the pinned root, image
  construction uses the existing accepted base/bootbinary with no-op trigger
  helpers, and the guarded image verification passes. If those gates pass,
  run only one bounded worker2 pilot and preserve correctness/counter-gate
  failures without retry. Keep worker1 idle unless capacity and independent
  admission later justify it.

### Current continuation checkpoint (Dec 3, 2026, 09:36 UTC)

- Canonical worktree: `/tmp/saturn-canonical`, branch
  `codex/saturn-cost-model-implementation`, pushed base `407f36d08`; current
  s114 implementation/report changes are uncommitted. Read
  [`SATURN_RESEARCH_CHARTER.md`](SATURN_RESEARCH_CHARTER.md) and this plan
  before resuming. DIV/REM sample 003 is committed and preserves repeatable
  N=8 results plus inconsistent N=256 gate failures; no global coefficient
  follows from it.
- TSVC `s114` now has a locally coherent five-role comparison. Scalar, stock,
  Saturn request=1, request=3/issue=3, and request=3/issue=4 were built with
  one compiler/source epoch. Exact ELF, source and patch hashes are fixed in
  [`tsvc-s114-direct-strided-cycle-v1.json`](microbench/generic_c_lane_v1/tsvc-s114-direct-strided-cycle-v1.json).
  The ordered-cycle patch applies to the exact baseline hashes and reproduces
  the patched source hashes. The private bundle passed `verify_bundle`; all
  five QEMU runs exited 0 and both `s114` and `s114_ref` arrays matched FNV
  `d749dbf1df3a9309`. QEMU's cycle-scale gate failed on all five roles and
  suppressed timing rows; those emulated cycles are not performance data.
  The selector-prefixed `NOT_TIMED` rows exposed an adapter parser mismatch;
  it is fixed and tested. All 37 generic-C lane tests pass. Assembly confirms
  stock/request=1/request=3-issue=3 use e32,m1 `vlse32.v`, `vle32.v`,
  `vfadd.vv`, `vse32.v`; scalar and request=3/issue=4 use scalar loads,
  `fadd.s`, and stores. This is a profitability candidate, not a coefficient
  recommendation. See
  [`s114-direct-strided-cycle-preparation-20261203.md`](hardware_review/tsvc-rvv-pilot/s114-direct-strided-cycle-preparation-20261203.md).
- Private bundle and complete build/QEMU receipt are on scratch. No manager
  stage, guest image, or target task has been created for s114. The last
  formal worker preflight was 09:08 UTC and is expired; both workers were idle
  then, worker2 had about 28.8 GB free, and worker1 about 3.36 GB. Obtain fresh
  admission before staging. Worker2 is the only viable generic-C target and
  its image transfer must not overlap another task.
- TraceRV and kernel-panic work remain parallel. The TraceRV smoke failed its
  strict retired-PC sequence (1/13 PCs) and is not panic evidence. The startup
  exception's initiating cause is unresolved. Do not replay consumed s116,
  s2102, VLS, or TraceRV stages. These issues do not block s114 or independent
  cost-model experiments.
- CHIA has not consumed sample 003 or s114 evidence. Local and known manager
  Python environments lack the configured Ray/Codex runtime. Resume only
  through the documented existing proposer environment; do not install a new
  runtime or fabricate a proposal. Continue independent GCC traces meanwhile.
- Home has 3.8 GB free and scratch about 33 GB free. Keep binaries, bundles,
  logs, and raw manager results on private scratch. Next gate: fresh worker2
  preflight and exact stage-only plan. Construct/run only if source status,
  accepted bootbinary/base hashes, and trigger no-op checks pass. If the target
  scale gate fails, retain correctness only and move to another mechanism.
  No hardware action has started in this checkpoint.

### Previous continuation checkpoint (Dec 3, 2026, 09:08 UTC)

- Canonical checkout is `/tmp/saturn-canonical`, branch
  `codex/saturn-cost-model-implementation`, currently at `ae395dc48` before
  this checkpoint. The only preexisting worktree change was the new sanitized
  DIV/REM sample-003 report. Charter and technical roadmap remain in force.
- DIV/REM v2 sample 003 completed on worker 2 with the exact sample-001
  manifest and ten ELFs. All N=8 roles passed correctness and counter scaling
  and have 80 matched rows each. Its primary rankings reproduce sample 001;
  selected cross-run per-call medians differ by less than 0.08%. This closes
  the bounded N=8 measurement repeat, not coefficient calibration. N=256 is
  partial: `n256-element3` failed the counter gate at 2.895x for doubled
  counter work and has zero timing rows; the other four roles passed. Sample
  001's failed N=256 role was instead `n256-saturn-scalar`. Preserve both
  failures; do not pool or infer a stable N=256 matrix. Full sanitized rows,
  ten ELF hashes, platform/image/run identity, and private evidence hashes are
  in [`int-divrem-v2-worker2-sample003-20261203.json`](hardware_review/characterization/int-divrem-v2-worker2-sample003-20261203.json).
  Raw UART and manager logs remain private. `rdcycle` semantics are unverified;
  full-width-class input distributions are confounded. Do not select a global
  coefficient from this result.
- The sample-003 stage finished with clean shutdown and idle postflight. A
  fresh, read-only formal preflight at 09:08 UTC independently confirms both
  workers idle with the accepted AGFI/driver/shell/SDK and no reservation.
  Worker 2 has 28,791,160,832 bytes free and is the viable next target.
  Worker 1 has only 3,363,393,536 bytes free; treat it as unavailable for a
  generic-C image transfer until safe space is recovered. The preflight
  receipts are private manager records and expire after five minutes. No task
  is currently dispatched.
- TraceRV and kernel-panic work remain parallel. The committed fixed TraceRV
  contract/parser passed its local 33-test generic-C suite, but its one target
  smoke failed the strict retired-PC sequence (only 1 of 13 expected PCs); it
  is not panic evidence and must not be retried. The Linux startup panic remains
  unresolved; its prior signatures and branch analysis do not establish an RTL
  root cause. Neither workstream blocks compiler experiments.
- Next target: prepare a fresh, fixed generic-C s114 direct-strided comparison
  using the already-built scalar, stock, request=1, request=3/issue=3 and
  request=3/issue=4 artifacts where the source/ELF identities match the
  admitted full-array oracle. Existing QEMU evidence hashes all 65,536 FP32
  outputs against `s114_ref`; issue=3 vectorizes the affected loop at cost
  31, while issue=4 reaches cost 32 and scalarizes it. Issue=5 is ELF-identical
  to issue=4. This is compiler/codegen evidence only; no target timing exists.
  Build a short fixed timing/validation contract, check all exact ELF hashes
  and target output parsing, then stage only on worker 2 after fresh admission.
  Keep held-out s2102, reduction and VLS/VLA candidates separate; do not resume
  s116, s31111's timed-out full task, old VLS/TraceRV stages, or stride-176
  vector retries.
- CHIA has not yet consumed sample 003: the required proposer environment is
  currently unavailable on the research host (`ray` is missing), and the
  existing manager-side environment must be checked through its documented
  entry point rather than silently replaced. Preserve sample 001/003 cycle
  summaries and GCC traces for the next evidence-bound proposal. Continue
  local candidate development while resolving that runtime invocation path.
- Local validation completed this checkpoint: all 33 generic-C lane tests
  pass. No accepted hardware artifact or active task changed. Commit and push
  this coherent checkpoint before starting the next hardware stage.

### Current continuation checkpoint (Dec 3, 2026, 08:22 UTC)

- Canonical checkout is `/tmp/saturn-canonical` on
  `codex/saturn-cost-model-implementation`, based on pushed commit `a19a722ce`;
  it was clean before recording this checkpoint. The charter remains standing
  guidance. Continue to treat this file as live state and the plan as roadmap.
- TSVC `s31111` sample 001 is complete as a **timeout with no workload result**.
  The fresh worker2 stage/image passed guarded construction and admission on
  accepted AGFI/driver. The guest reached `/init` and S99run, but after 1,910 s
  no per-role output or completion marker appeared. The exact task was stopped
  using the reviewed FireSim kill path; manager cleanup returned 0, then rsync
  reported no result directory. Do not describe this as workload success,
  correctness, a kernel panic, or a cost-model result. See
  [`tsvc-s31111-sample001-timeout-20261203.json`](hardware_review/characterization/tsvc-s31111-sample001-timeout-20261203.json).
- Worker2 postflight passed at 08:08 UTC: idle, no reservation, accepted AGFI
  and driver, 30,980,829,184 bytes free; postflight SHA-256
  `730980b7…09015f7e`. No manager FireSim/QEMU process remained in the
  read-only process check at 08:10 UTC. Worker1's current preflight confirms capacity remains low, so avoid large
  staging there.
- Fresh formal read-only preflight passed both workers at 08:18 UTC using the
  exact current verifier modules and exact observed descriptor IDs. Worker1
  receipt SHA-256 `6d590c06…e42a106c` reports idle, accepted AGFI/driver/
  shell/SDK and 3,363,471,360 free bytes. Worker2 receipt SHA-256
  `69c6ead4…f0772cba` reports idle with the same accepted components and
  30,980,796,416 free bytes. Source status contained only the two known exact
  descriptor IDs per pinned tree. Re-run preflight immediately before future
  dispatch. Receipts remain in the manager's private preflight area.
- The generic-C verifier now retains worker2's exact s31111 timeout descriptor
  `saturn-generic-c-056e8a376589f9758de2aa6b` for source-status verification
  only. A focused test accepts that exact JSON/README pair while rejecting an
  arbitrary ID and extra workload-tree files; all 33 generic-C lane tests pass.
  This does not authorize reuse of the consumed stage.
- The s31111 manifest is hash-valid and all five logical roles pass the local
  exact oracle, but its 20,000-outer-iteration workload is not suitable for the
  current 30-minute target budget. Preserve the failed attempt; do not repeat
  the same stage or treat the timeout as performance feedback. No coefficient
  change follows.
- Keep panic and TraceRV investigations parallel. The panic cause remains
  unknown; TraceRV's strict retired-PC contract failed. Neither blocks a
  smaller, admitted compiler experiment.
- Next research action: use the already successful DIV/REM N=8 hardware result
  as preliminary CHIA feedback, and screen a shorter distinct memory/VLS or
  reduction kernel locally before choosing the next target batch. Maintain a
  held-out kernel set; do not dispatch until exact bundle/ELF identity,
  QEMU oracle, stage/image checks and fresh worker preflight pass. Prefer
  worker2; coordinate a new stage and avoid another long all-role TSVC run.
- No other task is active. No accepted hardware artifact or compiler was
  modified during s31111 staging/execution. Raw manager/UART evidence remains
  private; hashes and the validated outcome summary are recorded in the
  characterization report.

### Previous continuation checkpoint (Dec 3, 2026, 07:15 UTC; superseded)

- Canonical worktree is `/tmp/saturn-canonical`, branch
  `codex/saturn-cost-model-implementation`, pushed HEAD
  `3ec946487851422cbf545e08cf96e2b210ac7aca` before this checkpoint. The
  TraceRV fixed contract/parser is committed and its generic-C test suite
  passed 32/32. TraceRV guest execution itself completed, but strict retired-PC
  validation found only 1/13 expected PCs; do not weaken or repeat that
  consumed trace stage.
- DIV/REM v2 sample 1 remains exploratory successful target feedback (N=8
  role set); sample 002 panicked in Linux startup before workload launch and
  has no valid performance rows. No coefficient change is justified. Preserve
  that distinction and keep DIV/REM retries paused pending a discriminating
  measurement/control hypothesis.
- Recovered the consumed VLS v2 sample-1 guest failure. It completed image
  construction/infrasetup but panicked before workload dispatch at
  `vfs_statx+0x4e` (PID 51 `mkdir`, cause 2, EPC
  `ffffffff801c4e50`, `stval=0x67110007`, VS Off). The exact branch bytes at
  EPC-2 decode as `bge a4,zero,+8`; saved a4 is negative. If that branch was
  the dynamic predecessor, neither its not-taken `+0x50` fallthrough nor its
  taken `+0x54` target reaches the observed `+0x4e` EPC. This second bound
  branch-interior site strengthens, but does not prove, the stale RVC/next-PC
  or redirect hypothesis. No workload correctness or cycles were produced;
  stage is consumed. See the updated panic report and
  [`vls-v2-boot-panic-20261202.json`](hardware_review/characterization/vls-v2-boot-panic-20261202.json).
- TraceRV still does not expose the dynamic predecessor: its expected-PC
  contract failed, so do not call it panic evidence. No RTL root cause is
  established, and panic analysis is not a prerequisite for independent
  compiler/kernels work.
- Fresh formal read-only preflight passed both workers at 07:14 UTC using the
  current checked-in acceptance/verifier modules and exact retained generated
  descriptor IDs. Worker 1 is idle with 3,363,524,608 bytes free; worker 2 is
  idle with 33,179,136,000 bytes free. Receipt SHA-256s are `8bebef54…cf75f0`
  and `48730fcd…b30305e`. Accepted AGFI, driver, shell and SDK matched; no
  lease remained. The preflight package/receipts are under the manager's
  private `/tmp/saturn-readonly-preflight-20261203-0705/`; no worker task,
  image, platform artifact, or accepted hardware component changed.
- A correctness-ready TSVC `s31111` generic-C bundle is already prepared at
  `/scratch/trazzaque/Corey/s31111-generic-c-intake-v1/`; its manifest hash
  exactly matches the fixed contract, and the validator verified its admitted
  files. The five logical roles pass the existing QEMU oracle; Saturn and
  explicit-intrinsic selectors share an ELF, leaving four unique binaries.
  There is no target result yet. The older full FireMarshal TSVC path remains
  blocked on a missing base artifact, but the generic-C path should be
  evaluated as a fresh, unique stage only after its exact workload-only build
  action graph and image guard are checked. Worker 2 is the practical target;
  worker 1's current free space is too low for a large transfer.
- Keep work parallel: continue local CHIA evidence-bound follow-up and cost
  tracing while evaluating the s31111 generic-C stage. If stage construction
  requests a protected/base/trigger rebuild, stop at the guard and move to a
  different ready kernel rather than spending the campaign on infrastructure.
  Future hardware jobs still require a fresh task-specific preflight, exact
  lease, correctness gates, clean shutdown, and idle postflight. No coefficient
  may be selected from a failed guest boot or a single unconfirmed sample.

### Previous continuation checkpoint (Dec 3, 2026, 05:50 UTC; superseded)

- Canonical worktree is `/tmp/saturn-canonical`, branch
  `codex/saturn-cost-model-implementation`, pushed HEAD `2ca31dabf8f154f804d34a4efacd20e798d56ea9`, clean at checkpoint. The charter remains the standing guidance; this file is live execution state and the plan is the roadmap.
- TraceRV smoke ran once on worker 2 against accepted AGFI `agfi-012e92467d7d2149a`, accepted driver/bootbinary and a workload-only image. Guest correctness marker and clean shutdown passed; trace contract failed. Sanitized evidence is in [`tracerv-transport-smoke-20261203.json`](hardware_review/characterization/tracerv-transport-smoke-20261203.json), raw trace stays private.
- The exact trace had 6,144 beats, 429 valid PCs, 5,715 zero tail beats; only 1 of 13 expected PCs appeared. Run-ID manager log confirms the expected trigger plusargs/start/end. Selector 2 means PC-trigger mode. The collector makes 16 32-bit BAR peeks per nominal 512-bit token, but available source does not establish deployed AXI ARSIZE or dequeue semantics. Treat data loss as an unproven hypothesis, not a diagnosis.
- The implementation now handles the observed multi-domain ClockInfo header and empty zero beats, while strictly rejecting the missing PC sequence. The pinned Sv39 PC field has 40 meaningful bits; all 349 distinct high-half captured kernel PCs map to instruction starts after sign extension against the bound debug ELF. This establishes coherent-looking PC values but not that they belong to this trigger interval/run or why expected user PCs are absent.
- The kernel panic remains unresolved. Evidence: S10mdev `find`, cause 2, EPC `ffffffff80232224`, `kernfs_get_inode+0xa8`, trap word `0x85260207`, VS=Off and saved a4=0. The bound preceding branch would target +0xaa if taken; this does not explain +0xa8 or identify the initiating fault. Do not claim an RTL root cause and do not retry the panic workload or TraceRV stage.
- DIV/REM v2 N=8 is useful one-boot feedback: element4 scalarization is faster than parent/e3 for several kernels. N=256 remains a partial subgroup because the Saturn-scalar scale gate failed; no coefficient is selected. CHIA follow-up recommends a fresh, new-stage N=8 repeat of same-tune scalar/parent/e3/e4 with counter 1x/2x/4x checks, exact identical inputs, result readback and post-timing oracle; split numerator and divisor distributions in any later new contract. N=64 remains held out. TraceRV supplies no cycle-counter or cost-model evidence.
- Latest postflights after TraceRV found both workers idle (worker2 receipt `851a6bbc…`; worker1 `a36ae643…`), but these are historical snapshots, not current admission. No hardware task is active to our knowledge. Obtain a fresh formal preflight before any stage/dispatch. Prior work logs indicate source-status admission can reject stale exact generated descriptor IDs; resolve by exact provenance and the reviewed verifier-copy path only, never by weakening the accepted check. Worker1 previously had little free space; verify current capacity before considering it.
- Current execution priority: use the CHIA-recommended DIV/REM N=8 repeat only after fresh admission, local hash/cost/QEMU revalidation, a new unique stage and safe image gate. Do not repeat consumed stages or invoke base/trigger/compiler/FPGA rebuilds. In parallel, continue local GCC cost-trace and CHIA proposal work; identify a separate non-consumed candidate and held-out set. Use worker2 first if only one stage is ready; use worker1 only if fresh free-space and independent lock/preflight are sufficient.
- A bounded, read-only source audit on the manager found 494 untracked FireSim paths: the 234 exact SPEC descriptor/README pairs and 13 generic-C descriptor/README pairs. The TraceRV pair is exactly `saturn-generic-c-2b6e21c4a28fc84a30102c2d.json` (SHA `a7373d43…1a9ea197`) and its `README` (SHA `5294229e…7e8c279`); no additional path for that ID exists. The committed adapter now retains this single exact completed stage ID for source-status verification only. This does not authorize reuse or dispatch. The other 12 generic IDs already have exact bounded entries. Manager FireSim HEAD is still `b7927ea…`; current source status is not yet an admitted worker preflight.
- No worker task, image, platform artifact, compiler, or dispatch was started in this resumed session. The next hardware gate is to run the current hash-verified verifier copy against the manager's exact worker2 platform lock and obtain a fresh read-only preflight. If it passes, stage a **new unique DIV/REM v2 sample** for the measurement-only CHIA follow-up; preserve old consumed stages. Stop on source-pin, base/trigger-build, disk-space, image, or preflight guard failure. This new stage is only a reproducibility experiment; no coefficient change follows without repeatable raw-cycle ordering and valid counter controls.

### Previous continuation checkpoint (Dec 3, 2026, 03:52 UTC; superseded)

### Earlier recovery checkpoint (Dec 3, 2026, 03:31 UTC; historical)

- Canonical source is `/tmp/saturn-canonical`, branch
  `codex/saturn-cost-model-implementation`, parent `32c518f0f`. This checkout
  contains uncommitted DIV/REM v2 feedback, panic findings, adapter changes,
  and a TraceRV retired-PC transport smoke. Do not use the separate dirty
  `<private scratch path>` repository checkout as the commit source.
- The TraceRV candidate had a boundary bug found in independent source review:
  the selector-2 trigger state is registered, and stream enqueue uses its old
  value. A beat at the configured start PC is therefore not captured. The
  contract now starts at the caller `jal` (`trace_call`, 0x100b0), which arms
  capture; the first probe instruction (0x100e4) is the first expected record.
  The return site (0x100b4) remains the end and is captured before disable.
  The probe was rebuilt and all fixed source/ELF/symbol/encoding hashes were
  updated. The adapter test now models this one-cycle arm/end behavior. The
  reviewed `TracerVBridge.scala` hash (`302a23c5…`) matches both manager-side
  pinned FireSim `b7927ea` roots, establishing file-level identity for this
  trigger behavior (the full AGFI build is not independently reconstructed).
  The smoke validates retired-PC transport only, not fetch/redirect cause or
  BAR-to-PCIS ARSIZE.
- TraceRV local verification: all 32 generic-C lane tests passed after the
  boundary correction; actual fixed-bundle intake validated the rebuilt ELF,
  symbol addresses, RVC instruction bytes, assembly hash, and manifest hash.
  The private bundle tar SHA-256 is `09999a17…52ae1cb`; its manifest SHA is
  `fbcc5b76…c9288ee` and ELF SHA is `63db2d1f…491e1787`. Raw trace bytes
  remain private. No descriptor was staged, no manager
  allowlist/source tree was changed, and no image/task operation occurred.
- Both workers were checked live with the existing read-only `REMOTE_CHECK`
  under their runtime locks: worker 1 and worker 2 are idle with the accepted
  AGFI, driver, F2 SDK and shell. Available home-directory space is about
  5.5 GiB; scratch has about 33 GiB. This is a worker-state check, not a fresh
  formal platform preflight. Read-only provenance now binds those two source-status entries to the
  consumed DIV/REM v2 sample, both with the same manifest SHA
  `089455fc…a07308f` and the same ten ELF hashes. Worker 1 stage/image prefix
  `8683e46b` completed guarded setup then panicked before workload; its exact
  installed descriptor and README hashes are `00a77511…a1ccd4` and
  `544b2886…c92542ae`. Worker 2 stage/image prefix `807dc455` completed the
  workload and clean shutdown; its descriptor and README hashes are
  `e8bdaafe…6c7b12cb` and `8b0c4457…28c78321`. For each root, current source status
  contains only that exact descriptor JSON and README pair for the ID. The
  canonical adapter now records only these two exact IDs as consumed, with
  explicit no-retry comments; tests reject arbitrary names and extra files.
  Commit `1cd778b06` is pushed. Fresh formal read-only preflight then passed
  both workers using the exact source-status list; the private receipt JSONL
  SHA-256 is `910c5648…78fbdb57`. Both reported idle with accepted AGFI, driver,
  SDK and shell; the checks hold no lease afterward. Free space was about
  3.36 GB on worker 1 and 37.53 GB on worker 2. Other source roots remain at
  accepted FireSim HEAD `b7927ea504c501194eaec3e993c415f2270170f8`. Do not retry
  either consumed DIV/REM stage.
- DIV/REM v2 hardware feedback and the full kernel-panic evidence are retained
  in the entries below and their linked sanitized reports. The N=8 DIV/REM
  result remains one-boot preliminary feedback; the N=256 Saturn-scalar role
  failed its scale gate and contributes no timing. CHIA proposed a
  measurement-only follow-up, not a selected coefficient or implemented
  optimization. Worker 1's startup panic does not establish a DIV/REM cause.
- Focused review and local validation are complete: generic-C lane tests pass
  32/32, structural-proposal tests pass 12/12, `verify_bundle()` accepts the
  rebuilt private ELF, and `git diff --check` is clean. `pytest` is not installed
  in the system Python, so the repository unittest suites were invoked directly.
  The next checkpoint is this coherent commit/push; later hardware work requires
  source-status resolution and fresh formal preflight. No hardware task is
  currently running.

### Latest update (Dec 2, 2026, 23:43 UTC)

- Dedicated guest-panic investigation is active in
  [`SATURN_GUEST_PANIC_INVESTIGATION.md`](SATURN_GUEST_PANIC_INVESTIGATION.md).
  The worker1 register dump confirms `a4=0`; if the bound `blt` at `+0xa6`
  was its dynamic predecessor, the branch is not taken and should continue at
  `+0xaa`, not the reported `+0xa8`. This sharpens but does not prove an
  instruction-length/RVC or wrong-path hypothesis. Other explanations still
  include indirect control flow, runtime text/fetch corruption, a stale
  exception, and EPC/instruction association errors.
- Newly checked the exact Linux panic path: under normal control flow,
  `Fatal exception in interrupt` is emitted by the `in_interrupt()` branch,
  which includes NMI/IRQ/softirq nesting and bottom-half-disabled state. Since
  this investigation already suspects control-flow corruption, the literal is
  not a raw counter measurement and could itself be reached incorrectly. This
  is unexpected for the sleepable `find`→VFS→kernfs lookup path. Capture raw
  preempt/IRQ/BH state at first trap entry and at panic before inferring why.
- Corrected the instruction interpretation detail: `ei8` in
  `vluxseg5ei8.v` is the index width, not the loaded data SEW. The panic has VS
  Off and does not establish the active `vtype`.
- TracerV source review now strongly suggests a collector defect. Accepted F2
  AXI and stream widths are both 512 bits, so `StreamWidthAdapter` is
  pass-through; each AXI read handshake consumes a full trace token, and low
  address bits do not select token lanes. Yet `simif_f2.cc` assembles 64 bytes
  using sixteen 32-bit `fpga_pci_peek` calls at `addr+4*i`. If each peek
  creates an independent AXI response handshake, the collector drains sixteen
  whole tokens and retains only each response's 32 bits. This fits sparse
  trace records but remains unproven until BAR-to-PCIS mapping, response count,
  and known-token behavior are confirmed. It would corrupt telemetry, not cause
  the guest panic. The bridge records retired PCs/cycles, not fetch PC, RVC,
  redirect/kill, or replay. A trace run remains inadmissible without a fixed
  trace-enabled generic-C contract; no task was dispatched.
- Designated hardware coordinator refreshed read-only preflight on both workers:
  worker1 idle, receipt SHA `78640e34…`, 3.36 GB free; worker2 idle, receipt
  SHA `66a2a215…`, 37.53 GB free. Existing generic-C contracts do not enable
  trace output, so a diagnostic cannot be admitted yet. No worker state or
  accepted artifact changed.
- Independent reviewers agree that the interior-halfword exception is
  established while its initiating cause is not. The hardware coordinator
  found that the existing generic-C contracts do not enable TracerV output and
  no exact trace contract is admitted; a fresh run cannot validate transport
  yet. It is checking a safe source-level collector validation path and
  whether a reviewed trace-only manifest can be prepared without weakening
  admission.
  No job was dispatched; accepted artifacts remain untouched. No panic stage
  will be retried.
- Focused investigation roles: `adaptive_measure_review` audited exact Linux
  CSR/panic semantics and sleepable kernfs context; `adaptive_controller_review`
  is challenging the branch+2/RVC versus wrong-path-exception hypotheses and
  the trace-reader contract; `hardware_vls_pilot` owns read-only FireSim/guest
  evidence and the local trace-smoke implementation. A separate new-agent
  spawn failed at the agent persistence layer, so existing focused agents were
  reused rather than duplicating sessions.
- Parallel cost-model follow-up continues from the successful worker2
  DIV/REM-v2 measurements. CHIA review identifies a bounded hypothesis (the
  element=4 increment flips N=8 e32 from RVV to scalar and improves the
  one-boot result; e64 already changes at element=3), while explicitly keeping
  counter uncertainty, one-boot scope, operand-distribution confounds, and the
  missing N=256 scalar timing. The next evidence packet should compare parent
  and element=3 as well as element=4 and test competing causes; no coefficient
  is selected. See `SATURN_CHIA_CAMPAIGN.md` and the v2 pilot report.

### Prior target-pilot update (Dec 2, 2026, 23:25 UTC)

- Canonical branch `codex/saturn-cost-model-implementation` is pushed through
  `32c518f0f`. This tree now has a follow-up change in progress to retain
  independently valid DIV/REM role subgroups if another role's counter gate
  fails; tests pass locally. New sanitized reports are being added for the
  target pilot and guest panic investigation. Keep private ELFs, raw UART,
  manager paths and receipts on scratch/manager.
- Both workers are idle after exact postflight. Worker 1's one admitted DIV/REM
  attempt panicked during Linux `S10mdev` before workload launch. Worker 2's
  one independent attempt completed all ten role correctness checks and shut
  down cleanly. The worker1 exception exactly matches the prior s116/MCF
  startup tuple: cause 2, reported `kernfs_get_inode+0xa8`, EPC
  `ffffffff80232224`, trap word `0x85260207`, PID 81 `find`. The trap bits
  decode as indexed unordered segmented byte load (`vluxseg5ei8.v`) if they
  are the fetched instruction. An independent RVV bitfield audit corrected the
  initial mistaken strided-load interpretation: mop=01 is unordered indexed.
  Read-only source and byte comparison bind Linux's
  `status/badaddr/cause` to saved SSTATUS/STVAL/SCAUSE and the debug vmlinux to
  the accepted bootbinary. Its embedded Image and all 21 allocated file-backed
  sections match. The exact `vluxseg5ei8.v` class at EPC traps as expected
  with VS Off.
  At `kernfs_get_inode+0xa6`, the bound `blt` has only `+0xaa` fallthrough or
  `+0xe0` taken target; no symbol, direct branch/jump or relocation points to
  `+0xa8`. This establishes unexpected control-flow/fetch state before the
  trap, not the initiating defect. Rocket source suggests wrong RVC/next-PC or
  stale fetch/redirect state; trap lacks the branch and frontend signals.
  Do not claim the RTL root cause or blame DIV/REM. See
  [`SATURN_GUEST_PANIC_INVESTIGATION.md`](SATURN_GUEST_PANIC_INVESTIGATION.md).
- Target timing: N=8 is a complete matched five-role group (80 rows/role),
  with the counter sanity ratio near 2x for doubled work. The element=4
  scalarizing role is substantially faster than the neutral parent in this
  one-boot pilot: roughly 536 versus 163 cycles/call for small u32 DIV, 536
  versus 291 for small u64, and 536 versus 63 for the full-width-class cases.
  Control subtraction does not change rankings. At N=256, four roles
  (Rocket scalar, parent, element3, element4) passed individually and have
  matched row schedules; Saturn-scalar failed its counter gate at 1.291x and
  has no rows. Preserve the complete N=8 and partial N=256 groups separately.
  This is preliminary workload-wrapper timing, not pure instruction latency,
  not GCC cost units, and not a selected/confirmed coefficient. Full details:
  [`int-divrem-v2-target-pilot-20261202.md`](hardware_review/int-divrem-v2-target-pilot-20261202.md)
  and machine-readable per-role summary.
- An independent code audit found `counter_work` plus its wrapper instruction-
  identical across N=256 ELFs; the single failed scale gate is not explained by
  role-specific compiler code. The valid roles remain independently useful.
  The adapter now records a partial matched subgroup rather than discarding
  all valid rows; `hardware_cycle_semantics_verified` remains false.
- Rootfs comparison is complete: both task images have 2,141 logical entries
  and differ only in generated stage identity (`run.sh` identity JSON and
  `stage-identity.json`); init scripts, `S10mdev`, BusyBox, `find`, bundle
  manifest and probe match. This removes a workload/startup-content difference
  as the obvious cause but leaves worker and run-to-run effects confounded.
- CHIA received the v2 target results (complete N=8 five-role group; partial
  N=256 four-role subgroup and failed scalar counter gate, with raw per-call
  ranges) and generated a measurement-only follow-up to validate the counter
  boundary and repeat existing N=8 binaries. No patch, model revision, build,
  or hardware task was created. The proposal and independent review are now
  preserved at
  [`generated-proposal-v3.json`](hardware_review/characterization/int-divrem-element4-followup-20261202/generated-proposal-v3.json)
  and [`proposal-review-v3.md`](hardware_review/characterization/int-divrem-element4-followup-20261202/proposal-review-v3.md).
- Independent Rocket source review found a falsifiable wrong instruction-
  length/RVC or stale fetch/redirect hypothesis; it is not an established RTL
  bug. The coordinator confirmed the Linux CSR source and kernel byte binding.
  Current generic-C worker identity/nonce is embedded in rootfs and plan
  validation requires plan/lease/receipt worker equality, so the same current
  staged image cannot cross workers without a separate, reviewed identity
  split. No agent changed source or hardware. New subagent creation still
  fails at the persistence layer; existing agents were assigned Linux, RTL,
  and experiment-design reviews. One review agent could not access its
  execution host.
- Both workers remain idle. No third run is queued. Next diagnostic gate is
  determine whether exact-image cross-worker admission can preserve all current
  hash/lease/worker checks; otherwise prepare a worker-neutral image-content
  identity with distinct external execution receipts. Capture branch predicate,
  decoded RVC, frontend request/response PC, redirect/replay and kill/enqueue
  only if the accepted image has sufficient observability. No consumed stage
  may be retried.
- Both worker postflights passed after the run. Worker 1 free space is about
  3.36 GB and worker 2 about 37.53 GB; no active FireSim task remains. Preserve
  the worker1 panic and N=256 failed counter gate as separate evidence.

### Latest update (Dec 2, 2026, 21:56 UTC)

- Canonical worktree `/tmp/saturn-canonical`, branch
  `codex/saturn-cost-model-implementation`, parent `64ad9d08a`; this update is
  being validated for the next milestone commit. Do not edit the separate
  dirty `<private scratch path>` checkout.
- The manager verifier was refreshed in isolated `/tmp` from the canonical
  adapter. Focused manager tests passed 26/26, and fresh read-only preflight
  passed both workers: worker 1's isolated lock and worker 2's shared-root
  lock both verified the accepted AGFI, driver, shell, and SDK and reported
  idle. No image, driver, bootbinary, base-rootfs, or FireSim source was
  changed. Private preflight receipt hashes are held by the hardware agent.
- A new DIV/REM v2 bundle is ready at
  `<private scratch path>` (private; ten
  static ELFs). Fixed manifest SHA-256 is
  `089455fceb5c62f000c89250b286e72b784e2dba140b73d3ecadc9e15a07308f`.
  It compares Rocket scalar, Saturn-tune scalar, neutral parent, element3,
  and element4 at N=8 and N=256, each with small and full-width unsigned
  operands. Existing exact GCC/cc1 binaries were used; no compiler rebuild.
  All ten QEMU runs passed correctness, but their `rdcycle` scaling failed
  and the harness emitted no timing rows. QEMU cycles are not performance
  data.
- DIV/REM v2 orders the `rdcycle` boundary with `fence iorw,iorw`, consumes
  output streams before stopping, and has a known-work scaling gate. The gate
  is only a broad sanity check; `hardware_cycle_semantics_verified` stays
  false. The adapter now treats a clean target gate failure as a valid
  correctness-only result (zero timing rows), rather than a guest failure.
  It rejects contradictory status/ratios, malformed correctness receipts,
  partial timing rows, and role groups with mixed gate outcomes. The 27-test
  generic-C adapter suite passes; local bundle hash verification and all ten
  QEMU transcripts pass through the updated parser.
- CHIA was invoked twice through its supported proposer using the real V3
  seed. The second proposal is numeric issue=1/element=4, with performance
  direction unknown and no implementation patch. It explicitly retains
  small-operand scope and competing early-out hypothesis in the evidence
  packet. It is not approved or hardware-evaluated. Local N=256 and signed
  checks are compiler/QEMU evidence only; no new performance claim.
- The designated hardware coordinator has fresh preflight and exact bundle
  receipts. They are refreshing the isolated manager verifier from this
  commit and will then stage/dispatch only this bundle through the established
  generic-C path, using both workers only if independent locks admit safely.
  No task has been dispatched yet. Stop if the guarded stage requests a
  protected rebuild. The next useful result is target counter-gate outcomes;
  only passing roles produce timing rows. If target timing is produced, report
  raw cycles as preliminary measurements and do not translate cycles into
  GCC units.
- Other prepared VLS, memory, reduction, TSVC, and s2102 artifacts remain
  untouched. Cactu, MCF, NAB, and SPEC campaigns remain deferred.

## Source of truth

### Latest update (Dec 2, 2026, 21:36 UTC)

- Canonical worktree `/tmp/saturn-canonical`, branch
  `codex/saturn-cost-model-implementation`, HEAD `64ad9d08a` before this
  update. The tree was clean at resume; new uncommitted research artifacts are
  identified below. The dirty `<private scratch path>` checkout is not the
  canonical edit tree.
- The exact source-status blocker is now understood. The manager's copied
  generic-C verifier is stale and omits five exact retained descriptor IDs
  from the current shared FireSim root. The source root HEAD and all protected
  FireSim paths remain at accepted pins; only generated descriptor JSON/README
  pairs are untracked. The current checked-in verifier admits those five IDs
  while keeping per-ID path matching exact. Hardware coordinator is preparing
  the current verifier in an isolated manager `/tmp` package, with no FireSim
  source, lock, image, driver, bootbinary, or native adapter changes. Fresh
  preflight has not yet been rerun; no dispatch is authorized until it passes.
- The existing cycle wrapper's `fence rw,rw` does not explicitly order the
  `cycle` CSR against memory/I/O: RISC-V classifies cycle-CSR reads as device
  input. Historical target rows remain preliminary and unchanged. Any new
  timed ELFs should use a versioned wrapper with CSR/memory ordering, explicit
  observable result readback, and a known-work counter scaling check.
- Independent RTL/GCC review found a plausible scalar/vector DIV confounder in
  available Chipyard snapshot `f503763b0c702ac3c423e58d8cc9d0975796a8c2`:
  Rocket `WithNHugeCores` sets scalar `divEarlyOut=true`, while Saturn's vector
  divider constructs `MulDivParams` with default `divEarlyOut=false`. The
  snapshot is not proven to match the AGFI. Existing low-magnitude operands
  may favor scalar early-out; test matched full-width inputs before generalizing
  element-cost results. See
  [`hardware_review/int-divrem-operand-width-hypothesis-20261202.md`](hardware_review/int-divrem-operand-width-hypothesis-20261202.md).
- New local-only validations, no target timing: signed N=8 e32/e64 DIV/MOD
  passes QEMU; element4 changes these signed kernels from RVV to scalar because
  the current hook is not unsigned-only. N=256 unsigned screening passes QEMU;
  `u32_div_single` stays RVV at element0/3 but becomes scalar at element4. The
  source and machine-readable receipts are under
  `microbench/integer_divrem_cost_v1/signed_scope.c` and
  `hardware_review/characterization/int-divrem-v1/`.
- Existing CHIA proposer was invoked twice using the supported V3-seed path.
  The revised numeric issue1/element4 proposal remains conditional, uses
  performance direction `unknown`, and has no implementation patch or
  hardware dispatch. It preserves the actual V3 parent rather than claiming
  fabricated chaining from the earlier measurement-only proposal. Reviewer
  requires N=8 full-width input evaluation, signed target scope check, and a
  genuinely new N=256 target holdout. Proposal and review are in
  `hardware_review/characterization/int-divrem-element4-followup-20261202/`.
- Current assignments: `hardware_vls_pilot` owns isolated verifier refresh,
  fresh preflight, counter-boundary validation, and any later hardware dispatch;
  `adaptive_chia_review` completed the CHIA proposal/review; `intdiv_gcc_trace`
  completed independent RTL/GCC/timing interpretation. No agent may dispatch
  except the designated hardware coordinator. Keep VLS, s2102, s31111, memory,
  and reduction artifacts untouched until a compatible admitted run is ready.
- Storage snapshot at resume: `/scratch` about 33 GiB free; Home about 3.8 GiB
  free. Do not create compiler builds; use the existing exact GCC and keep
  generated binaries/logs in scratch.

### Latest update (Dec 2, 2026, 21:18 UTC)

The overarching research goal remains active; the DIV/REM pilot is an intermediate
result only.

- Canonical worktree: `/tmp/saturn-canonical`, branch
  `codex/saturn-cost-model-implementation`, HEAD `07d3df73a`. The tree was
  clean at resume. Do not use the dirty `<private scratch path>` repository
  as the canonical edit tree.
- The successful generic-C path remains the current known-good guest route.
  Fresh manager admission is not yet restored: a read-only preflight through the
  available manager-side `saturn_spec` verifier rejected the hardware source
  status before dispatch. This must be resolved without relaxing source checks.
  The exact manager SSH form remains
  `ssh -i <configured manager SSH identity> -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=yes ubuntu@<manager address>`.
- Latest recorded stage-specific postflights found worker 1 idle at 20:02 UTC
  and worker 2 idle at 20:21 UTC; these are not fresh admissions. No dispatch
  until the designated hardware coordinator obtains a current passing preflight.
- Focused assignments: `hardware_vls_pilot` owns the source-status diagnosis,
  fresh preflight, cycle-counter validation, and (only after admission) one
  correctness-gated DIV/REM repeat plus the element=4/larger-trip-count batch;
  `intdiv_gcc_trace` analyzes the actual target/compiler/assembly differences
  and falsifiable hypotheses; `adaptive_chia_review` reviews the target outcome
  and proposes a substantive evidence-grounded CHIA model revision. Only the
  hardware coordinator may dispatch. The coordinator leaves the second worker
  unused unless a separately admitted independent experiment is ready.
- Next sequence after admission: counter semantics control; repeat baseline and
  element=3; test N=8 e32 single-DIV element=4 plus a larger held-out trip count;
  then evaluate existing VLS/VLA, memory and reduction candidates through the
  same generic-C path. TSVC batch evaluation follows after per-kernel timing and
  correctness are verified. Do not retry consumed stages or rebuild the
  accepted image/driver/bootbinary/base rootfs.
- Storage snapshot at this update: `/scratch` has about 33 GiB available and
  Home about 3.8 GiB. Preserve existing builds and results; put new large
  private artifacts on scratch and avoid redundant compiler builds.

### Latest update (Dec 2, 2026, 20:51 UTC)

- The generic-C lane now has a successful end-to-end hardware smoke on worker 1
  and a successful five-role DIV/REM pilot on worker 2. The smoke exercised the
  accepted VLEN256/DLEN128 platform, returned all expected rows, and shut down
  cleanly. The DIV/REM run passed pre/post correctness for all five ELFs,
  collected 40 rows per role, reported FireSim `*** PASSED ***`, shut down
  cleanly, and passed idle postflight. Its whole-boot count is context only.
- The sanitized DIV/REM target table and per-trial data are in
  `hardware_review/int-divrem-target-feedback-20261202.md` and
  `hardware_review/characterization/int-divrem-v1/target-divrem-sample-001-20261202.json`.
  On this one boot, element=3 scalarized several N=8 kernels; their raw target
  cycles approached the scalar-control ELF. The u32 single/pair cases stayed
  vector and changed little. This is useful performance feedback, not a
  confirmed speedup or a coefficient calibration: `rdcycle` semantics remain
  unverified, there is no between-boot replication, and some code shapes also
  changed. Raw cycles are primary; adjusted values are diagnostic.
- CHIA produced a hash-bound **measurement-only** follow-up: validate cycle
  counter semantics and independently repeat existing DIV/REM comparisons
  before proposing a coefficient change. We reviewed it as appropriately
  conservative. It did not implement a model change, dispatch a job, or select
  a coefficient. The proposal and critical reading are preserved with the
  DIV/REM evidence.
- Compiler/build readiness is confirmed for this C experiment. The isolated GCC
  15.1 compiler is xgcc SHA-256 `7138d76a…d3b9f5`, cc1 SHA-256
  `86ff9ab7…16ad4ace`, with the candidate patch SHA-256
  `d3e0a869…f3f828617`. The initial full build attempt failed on an unresolved
  Saturn gather-cost symbol; the subsequent retry/install logs have no link or
  make error markers, and the installed driver hash matches xgcc. All five
  locally QEMU-passing role ELF hashes exactly match those dispatched on F2.
  Sanitized identity receipt:
  `hardware_review/characterization/int-divrem-v1/compiler-build-readiness-20261202.json`.
  Earlier hard-link-cloned candidate build trees remain unsafe and untouched.
- Current stage postflights report worker 1 idle at 20:02 UTC and worker 2
  idle at 20:21 UTC; a read-only process check found no active FireSim task.
  A fresh preflight attempt with the existing manager-side `saturn_spec`
  verifier refused before dispatch because its source-status check sees the
  pinned hardware checkout as changed. No worker state was changed. Treat
  availability as unconfirmed until the current accepted verifier passes a
  fresh preflight; do not weaken the source check. The
  focused hardware agent is comparing VLS/s116 guest construction against the
  generic-C route; failed stages remain consumed and must not be retried as-is.
- Next useful DIV/REM falsification is the existing element=4 N=8 e32 single-DIV
  boundary, paired with parent/scalar controls and at least one larger held-out
  trip count, after cycle-counter validation and fresh admission. Do not infer
  GCC units from hardware cycles. Continue local cost-model research while the
  bounded guest-path comparison proceeds.


### Latest update (Dec 2, 2026, 19:04 UTC)

- The DIV/REM compiler sensitivity campaign is complete as a local decision
  screen: neutral defaults match parent `.text` at N=2–128, and all 70
  issue/element profiles pass QEMU. It remains uncalibrated; no nonzero
  coefficient has been selected and historical DIV/REM hardware cycles were
  not converted into GCC cost units. The exact two-file source delta is now
  preserved at `candidates/saturn-int-divrem-cost-v1/`; it is a vector-side
  replacement cost. Source tracing confirms the scalar fallback stays at
  generic `scalar_stmt` weight because the target adjustment is only called
  with a vector type. The observed profitability boundaries are one-sided
  sensitivity, not a calibrated scalar/vector cost ratio.
- A distinct generic-C target-cycle pilot is prepared from the fixed v1 DIV/REM
  kernels. It admits five QEMU-validated, code-distinct static ELFs: scalar
  control, neutral Saturn parent, issue=4, element=2, and element=3. The bundle
  manifest SHA-256 is `489e3b6d…`; exact ELF hashes and commands are in
  `microbench/generic_c_lane_v1/integer-divrem-cost-sensitivity-v1.json`.
  The timed harness performs pre/post correctness oracles, 40 rows per role,
  alternating raw/control order, and treats raw `rdcycle` as primary while
  retaining subtraction as diagnostic only. QEMU cycle values are not
  performance evidence. Hardware counter semantics remain unverified.
- The local generic-C adapter suite passes 23 tests, and `verify_bundle()`
  confirms the scratch bundle against the fixed manifest. Commit `66cbd3401`
  and all five ELF hashes were verified on the manager. Worker 1 passed fresh
  read-only preflight; workload-image construction completed and matched the
  staged overlay and accepted bootbinary. Three descriptor checks exposed
  path-root ambiguity; the final stage-receipted correction passed the exact
  imported adapter's resolver and hash checks. Guarded infrasetup then stopped
  before FPGA/worker dispatch because the pinned FireSim deploy checkout lacks
  `config_build_recipes.yaml` (private manager log SHA
  `1ebd66c4…`, completion SHA `f91c1a22…`). No workload launch or target timing
  occurred. Read-only postflight confirms worker 1 idle/no reservation (SHA
  `323c9f4e…`). The stage is consumed; do not retry it or alter the accepted
  platform. Both manager FireSim trees are at `b7927ea…`; the complete tree
  contains this gitignored generated YAML at SHA `acfbeb8f…`, while the pinned
  tree lacks it. The file has no absolute paths or credential-like keys. A
  fresh stage may restore only this exact same-commit file by exclusive create
  with a source/target hash receipt; do not overwrite or copy other manager
  state. A new local helper now binds generated descriptor paths from exact
  image receipts instead of hand-counting parent traversals; its focused suite
  passes 24 tests. A new stage is required before any further attempt.
- A bounded guest comparison is recorded in
  `hardware_review/guest-construction-diff-20261202.md`: failed VLS/s116 and
  generic-C lanes share the accepted base platform artifacts; their task
  overlays differ. The generic-C route has reached kernel execution in the
  stride-176 experiment, while the cause of pre-workload panics is unresolved.
  Reuse that generic-C FireMarshal base/entrypoint for new distinct kernels;
  do not retry failed VLS/s116 configurations or broaden this into RTL work.

### Latest update (Dec 2, 2026, 17:30 UTC)

- The one fresh arithmetic-boundary pilot is complete and invalid as a
  workload measurement: the guest panicked before FireMarshal workload launch,
  so there are no job-init markers, parent/candidate rows, or workload-cycle
  counts. FireSim returned 0 and printed `*** PASSED ***` after
  `3,570,486,467` whole-simulation cycles; this is not benchmark correctness
  or timing. Infrasetup succeeded and postflight passed with worker 2 idle on
  the accepted AGFI/driver/shell/SDK. No retry was made. Private evidence is
  under the staged sample's `guest-failure-evidence/`; evidence-index SHA
  `17e539c0…`, manager UART SHA `ee265808…`, watchdog UART SHA
  `0596abb4…`, failure-record SHA `1ab60fb7…`, postflight SHA `da02b075…`.
- The DIV/REM build incident is isolated from all further compilation. A new
  source tree was extracted from verified GCC 15.1.0 archive revision
  `1b306039ac49f8ad91ca71d3de3150a3c9fa792a` (archive SHA
  `b45e06e72a265b129f0f68fc81b7be06c931e5ff7c2d47bafcd45c573eda96ad`).
  The first clean-archive build exposed that the candidate's `riscv.cc` also
  depends on the existing Saturn GCC patch layer. It failed at compile time
  because target-cost enum and hook declarations were absent; it produced no
  compiler. The corrected source overlays eight existing Saturn baseline
  files whose contents differ from the upstream archive (`target.def`,
  `target.h`, `targhooks.cc/.h`, `tree-vect-stmts.cc`,
  `tree-vectorizer.cc/.h`, and `riscv-cores.def`) plus the three hash-pinned
  DIV/REM candidate files. Files were freshly extracted or copied, not
  hard-linked. Configure passes with a separately built ISL
  0.24 prefix. A fresh `make -j8 all-gcc` is running in
  `<private scratch path>`;
  no candidate compiler or kernel result exists yet. Leave the old VLS build
  tree untouched.
- The intended DIV/REM screen remains a neutral-default identity check, then
  N=2–64 plus held-out N=128, with an integer-add negative control and QEMU
  correctness. The hardware pilot's boot panic does not answer the compiler
  cost hypothesis; continue with local compiler diagnostics once the fresh
  build completes.

### Latest update (Dec 2, 2026, 17:16 UTC)

- The user-supplied SSH invocation succeeds:
  `ssh -i <configured manager SSH identity> -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=yes ubuntu@<manager address>`.
  The manager responded as `ip-192-168-1-124`. This verifies connectivity;
  it does not by itself establish current worker availability.
- The fresh generic-C stage failed closed before `infrasetup`: its installed
  descriptor names a nonexistent workload-specific `-bin` bootbinary. The
  accepted `br-base-bin` is a regular file and matches the image-receipt SHA
  (`dbdf30ca…`). The rootfs path and SHA also match the receipt
  (`10ddb2af…`). This is a descriptor reference defect, not evidence of an
  image, rootfs, or ELF mismatch. The designated hardware coordinator has
  been asked to apply only the previously reviewed `common_bootbinary`
  correction to a fresh stage, with exact hash checks, fresh preflight, one
  guarded attempt, and postflight. No hardware task has yet been dispatched.
- A DIV/REM candidate build attempt exposed that its purported isolated GCC
  copies were hard links to the VLS build tree. The stopped attempt shared
  5,530 inodes (3.846 GB logical); configure/generated state is now
  inconsistent. The original `cc1` and `xgcc` still match their recorded VLS
  hashes. Do not incrementally build in that tree or restore files without a
  known pre-attempt snapshot. No kernel, QEMU, or hardware run used this
  candidate. Detailed audit and inode/hash manifests remain at
  `<private scratch path>`.
- Subsequent GCC candidates must use a real independent copy or verified
  copy-on-write clone and prove distinct inodes before configuration/build.
  This does not block source analysis or cost-model hypothesis development.

### Latest update (Dec 2, 2026, 17:04 UTC)

- The research goal remains active and broader than VLS. The prepared local
  candidate/artifacts and consumed r5 receipt remain preserved. Manager access
  has been restored through the user-supplied identity; fresh worker-2
  preflight passes. A new stage is being prepared, with no build or dispatch
  yet.
- The earlier `~/.ssh/aws_ec2_id_ed25519` path was absent. The user then supplied
  `<configured manager SSH identity>`; the designated coordinator connected using only
  that identity with `IdentitiesOnly=yes`, `BatchMode=yes`, and strict host-key
  checking. The observed host fingerprint matched the recorded
  `SHA256:u0sG2Ieo5O8CDVshnLRm3sYP5DeMH7Jjnc7Ep8KKVSs`.
- Read-only manager inspection confirmed the platform lock's pinned FireSim
  root and exact accepted adapter hash. The adapter uses
  `root=Path(.../sims/firesim/deploy)`, which differed from the previous
  fail-closed binder's constant layout. No remote files were modified. The
  local binder now supports this exact AST shape while platform verification
  still pins the adapter content hash; the full 22-test generic-lane suite
  passes. The manager's `main` checkout is stale and lacks the current
  `saturn_spec` package, so the designated coordinator copied the exact
  checked-in read-only preflight modules and acceptance records into a unique
  `/tmp` package. Fresh worker-2 preflight passed: idle, no reservation,
-  accepted AGFI/driver/shell/SDK, 45.18 GB free. Its private receipt SHA-256
  is `ed7d804d60abe91e26d711f916074e94bf4c8750873a680f6a349661031ee768`.
  The existing v2 arithmetic-boundary intake archive and extracted bundle are
  hash-valid, with both parent/candidate ELFs matching the fixed manifest. The
  consumed r5 stage remains untouched and will not be reused.
- The untracked descriptor `saturn-generic-c-e17cd238679d890cb1772dae` is now
  identified as the preserved s2102 sample-002 failed-infrasetup stage. Its
  stage plan, all overlay hashes, workload descriptor, and image receipt match;
  it has no runworkload receipt and is not a successful guest run. The exact ID
  is added to the bounded retained-stage allowlist with an explicit no-retry
  comment. No remote file changed. The full 22-test lane suite still passes.
  The existing arithmetic-boundary v2 bundle is intact and distinct from the
  consumed r5 stage. A fresh stage-only plan has been created and
  `verify_stage()` passed. It binds sample 1, image ID
  `5f675ed8800c27c3e965e14ea98222dd5aee07cb34bb29246708631163c7150e`, the
  accepted v2 manifest and parent/candidate ELF hashes, and the pinned worker-2
  FireSim root. Plan SHA-256 is
  `003f9a2f262de4bf48e1800971a9822f68bc7d383c0a2e28a79d456a60736d50`.
  The manager wrapper imports its guard from the exact copied `/tmp` package;
  keep that copy intact through this pilot. No image or runworkload receipt is
  present yet. The designated coordinator is obtaining fresh preflight and
  proceeding with the single guarded parent/candidate pilot; no old stage is
  reused.
- Independent source reviews are complete for integer DIV/REM, reductions,
  and segmented memory. Reports are
  [`hardware_review/int-divrem-cost-review-20261202.md`](hardware_review/int-divrem-cost-review-20261202.md),
  [`hardware_review/reduction-cost-research-20261202.md`](hardware_review/reduction-cost-research-20261202.md),
  and [`hardware_review/memory-segmented-cost-research-20261202.md`](hardware_review/memory-segmented-cost-research-20261202.md).
  The compiler-opportunity screen is
  [`hardware_review/compiler-opportunities-20261202.md`](hardware_review/compiler-opportunities-20261202.md).
  The coordinator has synthesized their cost composition. No new target run or
  performance claim is present.
- The new technical synthesis is
  [`hardware_review/composition-and-open-hypotheses-20261202.md`](hardware_review/composition-and-open-hypotheses-20261202.md).
  It proposes residual accounting for segmented service and opcode-specific
  iterative DIV/REM costing, rejects an unsupported global reduction transfer
  coefficient change, and identifies the need for mixed-operation data before
  fitting overlap. This is a proposal, not an implementation or performance
  result.
- The detailed reduction review is preserved at
  [`hardware_review/reduction-cost-research-20261202.md`](hardware_review/reduction-cost-research-20261202.md)
  (SHA-256 `a811f4f0749d962113f14a524f70c610a11626e118667555347ca6864e01ab4d`).
  Its key conclusions are summarized in the synthesis.

### Active checkpoint (Dec 2, 2026)

#### Latest continuation state (16:05 UTC)

- The corrected r5 mode-aware VLS timing bundle passed private intake and a
  fresh worker-2 preflight. Its guarded guest build used the existing accepted
  base image and bootbinary; the host-init check was a no-op. The reviewed
  descriptor correction was verified in the isolated worker-2 source tree.
- The single guarded infrasetup attempt failed before simulation because the
  FireSim wrapper ran from the shared deploy root while the admitted descriptor
  and source guard were bound to the isolated worker-2 root. Rsync then could
  not find the workload bootbinary in the shared-root descriptor. No
  `runworkload`, guest workload, or target-cycle measurement occurred.
- Postflight confirmed worker 2 idle, with no reservation or simulator. The
  constructed rootfs remains in its rsync directory, and both descriptors were
  left untouched. No protected image, driver, bootbinary, or trigger helper was
  rebuilt or modified. Do not retry this consumed stage; a future attempt needs
  a separately reviewed runner/source-root contract and fresh admission.
- The local mode-aware VLS candidate remains correctness- and codegen-qualified
  only. Its 14 QEMU cases, including held-out N=128, are functional evidence;
  they do not establish a Saturn performance improvement. The prior r4 harness
  remains superseded because compiler specialization removed its control loop.
- A local correction now makes the generic-C staged adapter bind its copied
  `FIRESIM_DIR` to the admitted platform's `chipyard_root/sims/firesim`, the
  same checkout used by descriptor installation and the worker guard. It fails
  before stage creation if the accepted adapter source layout is unexpected;
  the generated root is recorded in the plan and rechecked. The focused lane
  suite passes 21/21 tests. This verifies the stage-generation contract with
  synthetic fixtures, not the private manager's exact adapter file; that
  source-content check must pass during a fresh stage before any new admission.
- No new manager or worker operation was attempted. This shell has no
  accessible manager SSH identity, so remote adapter inspection and a fresh
  formal worker preflight remain outstanding. The consumed r5 stage remains
  unusable, and no target-cycle result exists.
- Home NFS remains at 346 MiB free. The 14 completed child-session logs have a
  verified archive at
  `<private scratch path>`;
  originals remain untouched pending approval of that exact cleanup list.
  The key historical NAB/MCF summary numbers are already in
  `SATURN_ADAPTIVE_RESULTS_2026-11-28.md`; their home result files total only
  about 38 MiB, so they are not a material storage recovery path.

#### Latest continuation state (14:10 UTC)

- The current-profile integer DIV/REM diagnosis is published in
  [`current-profile-divmode-diagnosis-20261202.md`](hardware_review/characterization/int-divrem-v1/current-profile-divmode-diagnosis-20261202.md)
  with a machine-readable record beside it. The `int_div` N=64 binaries were
  reproduced using the existing GCC 15.1 compiler and matched all three
  previously recorded ELF hashes exactly. All three pass the QEMU functional
  check at VLEN256; no target timing was collected.
- The trace shows a meaningful code-shape difference: Rocket selects scalable
  `RVVM1DI` at estimated VF2; Saturn's width estimate gives the scalable
  candidate VF4, then GCC's known-trip-count VLS heuristic selects fixed
  `V16QI` VF2. The selected Saturn binary emits AVL2 and loops twice as often
  as Rocket at VLEN256. Both emit `vdivu.vv` and charge it as one generic
  `vector_stmt` unit. The trace's “can be unrolled” estimate is not a fully
  unrolled final loop.
- A matched local N=2/4/8/16/32/64 screen is now complete; all 18 scalar,
  Rocket and Saturn builds pass QEMU. N=128 remains held out. Both vector
  profiles use fixed AVL2 for `int_div` through N=32; the mode difference
  appears at N=64, where Rocket uses a scalable loop and Saturn a fixed-AVL2
  loop. At N<=32, the `int_div` assembly is straight-line with N/2 vector
  divisions. Machine-readable identities and details are in the diagnosis
  JSON. The private compile log and artifacts are at
  `<private scratch path>`.
- A bounded GCC parameter control (`--param=max-completely-peel-times=15`)
  on the Saturn N=64 role selects scalable VLA instead of fixed VLS, passes
  QEMU, and produces the exact Rocket ELF hash. GCC's default is 16. Saturn's
  width estimate gives scalable VF4, so `64/4=16` activates its VLS-unrolling
  heuristic; Rocket VF2 gives `64/2=32`, so it does not. The fixed VLS mode
  is VF2, which would need 32 iterations. This strongly identifies a
  mode-estimation mismatch in the heuristic, not a performance regression.
  The next structural prototype should keep scalable likely VF separate from
  fixed VLS VF in that estimate, then recheck N=2–64 plus held-out N=128.
- This is compiler/codegen evidence, not a performance result. Existing
  iterative DIV/REM measurements motivate testing opcode-specific costing,
  but do not determine GCC units or a coefficient. Next: prototype a
  mode-aware VLS estimate that uses fixed VLS VF separately from scalable
  likely VF, then locally validate the full trip-count screen including
  held-out N=128. Evaluate DIV/REM costing afterward with integer add/multiply
  controls.
- The reproduction, trip-count screen, command lines, QEMU logs, full dumps
  and disassembly are in `<private scratch path>`
  and `<private scratch path>`.
  Earlier artifacts were not overwritten. No FireSim worker was touched;
  worker availability remains the older snapshot below, not a fresh check.
- Home remains full; new experimental files were kept on scratch. Do not
  remove archived session originals or research artifacts without the
  requested approval. The canonical research worktree remains
  `/tmp/saturn-canonical` on
  `codex/saturn-cost-model-implementation`.

#### Latest continuation state (13:38 UTC)

- The s114 sensitivity and scope audit are published through `08c6440` on
  `origin/codex/saturn-cost-model-implementation`. The CHIA proposal review
  and intervention-classification fix are published in `caca324`; the latest
  storage-state note is published in `548998c`.
- New local s114 coefficient sensitivity is recorded in
  [`s114-issue-request-sensitivity-20261202.json`](hardware_review/tsvc-rvv-pilot/s114-issue-request-sensitivity-20261202.json).
  At request=3, issue=3 yields vector-body cost 31 versus scalar iteration
  cost 4 for the selected estimated VF8 trial; issue=4 raises body cost to 32
  and GCC rejects at `32/4 >= 8`, changing the final s114 loop from RVV plus
  scalar fallback to scalar-only. Issue=5 costs 33 but emits the exact same
  ELF as issue=4. Issue=3 and issue=4 pass the existing full-array QEMU oracle
  against `s114_ref`; issue=5 correctness is reused only by byte-identical
  ELF. This is compiler decision/correctness evidence, not hardware timing or
  evidence that scalar or vector is faster. A full vectorizer-trace scope scan
  finds 104 repeated issue-cost records over 10 function/loop sites; the
  vectorization-summary diff changes only s114. This does not establish that
  all other instruction streams are identical, which were not fully audited.
- Private build commands, full dumps, disassembly and QEMU output are
  preserved at `<private scratch path>`;
  hashes are recorded in the JSON. No hardware worker was touched. The last
  worker availability snapshot remains the 12:18 UTC read-only preflight
  described below; no newer availability is claimed.
- The s116, s2102 and stride-176 closure decisions are unchanged. No retry or
  RTL investigation was performed.
- A bounded linked-ELF symbol-size audit of the existing s114 issue=3/4/5
  executables found 282 TSVC function symbols; only `s114` changed size from
  issue=3 to issue=4 (316 to 206 bytes, 102 to 62 disassembled instructions).
  Issue=4 and issue=5 remain byte-identical. This does not prove same-size
  functions have identical instruction streams; the `s114` shrink shifts link
  addresses and raw call/address references. Record:
  [`issue-cost-symbol-size-audit-20261202.json`](hardware_review/characterization/tsvc-s114-followup/issue-cost-symbol-size-audit-20261202.json).
  No target performance implication follows.
- A third tool-free CHIA proposal call (`gpt-6-sol`, high reasoning) consumed
  the hash-verified issue-sensitivity packet. Its generated record and an
  independent review are preserved under
  [`tsvc-s114-followup`](hardware_review/characterization/tsvc-s114-followup/).
  The proposal arithmetic and citations check out, but it recommends a
  coefficient screen largely overlapping prior stride-176 results and is
  mislabeled `structural`: it changes existing coefficients and adds no cost
  representation. Classify it as numeric calibration, leave it unimplemented,
  and do not treat it as performance evidence or a structural-optimization
  result.
- The mismatch exposed a proposer bug: the adapter hardcoded all proposals as
  structural. The local adapter now requires an explicit `structural`,
  `numeric`, or `measurement-only` intervention class and records it
  faithfully. Focused validation passed 28 tests. The original CHIA result is
  preserved unchanged as historical output; no compiler, queue, or worker
  state was changed.
- A read-only filesystem check during this checkpoint found the home NFS
  volume full (60 GiB used, 0 available) and scratch at 54 GiB available.
  Targeted size inspection did not return directory totals. No research,
  compiler, session, or hardware artifacts were removed. Keep new large
  artifacts on scratch; do not write into home until space is recovered
  through the approved archive-and-verify process.
- A narrower follow-up measured `~/.codex/sessions` at 13 GiB and identified
  32 December child-agent rollout logs over 100 MiB (8,543,853,406 logical
  bytes; 7,824,769,024 allocated bytes). Their session metadata identifies
  them as children of this research thread or its nested s114 review; the main
  conversation is excluded. A mode-0700 scratch archive and manifest were
  created outside Git. The archive passed zstd integrity, SHA-256 checks for
  all 32 source logs, and `tar --compare` against the originals. Its SHA-256
  is `c4533b6be2a9c3ace88c6d036938f7ccf7ca80c9ba813b6c9dcb5118a355a3df`.
  Originals remain in home pending explicit approval of the exact cleanup
  list; no home space has been reclaimed yet. The private manifest is in the
  scratch storage-backup directory.
- The older checkpoint details below are retained as historical receipts;
  the continuation state above supersedes their older branch and worker-status
  snapshots.
- s116 is closed after reviewed exact-task cleanup; preserve the panic record
  and do not retry or investigate its RTL failure.
- The sole authorized s2102 retry ended before image creation or FireSim
  dispatch: the reviewed guard rejected FireMarshal's request to build
  `br.a7a9.img`. Preserve its failure receipt and sample-3 timeout separately.
  Do not edit the guard, substitute a base image, or retry.
- The last read-only worker checks at 12:18 UTC found both workers
  idle and unreserved. Worker 1 passes isolated source admission at accepted
  pins but has no initialized FireMarshal submodule, exact `br.bb66.img`, or
  stage/image for s31111. Worker 2 is idle with 46.25 GB free; its current
  s31111 stage remains worker-2-bound and has no rootfs/image receipt. No new
  dispatch is admissible.
- Exact s31111 current-profile tracing is recorded in
  [`s31111-current-profile-cost-trace-20261202.json`](hardware_review/characterization/s31111-current-profile-cost-trace-20261202.json).
  The four-element reduction loop is rejected by loop vectorization at the
  measured cost/thresholds, and later inline/BB SLP emits identical normalized
  Rocket/Saturn instruction streams (115 instructions). This is a compile-time
  null result, not target timing.
- Existing TSVC pilot10 scalar, stock, Saturn and bypass ELFs now pass the
  local QEMU `s122`/`s122_ref` checksum comparison with standard arguments
  `n1=n3=1`. Static stock/Saturn disassembly differs: Saturn adds a conditional e32,mf2
  cleanup loop (205 versus 168 static instructions). Hash-bound compiler dumps
  show both use scalable estimated VF [4,4]; a representative SLP trial models
  stock with epilogue cost 11/thresholds 4 and 5, Saturn with cost 19/thresholds
  8 and 8 (the dumps include multiple mode trials). A hash-recorded rerun reproduced all 12 stock and 9 Saturn s122 cost blocks and byte-identical objects; command files and full dumps remain private on scratch. The roadmap now treats s2102 as closed; there is no remaining retry authorization. For the standard 32,000
  iterations, VLEN256 e32,m1 VLMAX is 8 and the extent is divisible by 8, so
  the mf2 path is likely dormant if the main loop runs at VLMAX; this is an
  inference, not dynamic path evidence. Record:
  [`s122-qemu-correctness-codegen-screen-20261202.json`](hardware_review/tsvc-rvv-pilot/s122-qemu-correctness-codegen-screen-20261202.json).
  QEMU's printed rdcycle values are emulated and are not performance data. The standard s122 case is not prioritized for hardware timing; s114 remains the stronger existing direct-strided target candidate pending an exact admitted image path.
- Current-profile reduction tracing did not reproduce the historical
  `4/2/VF2` cost observation; the historical cause remains unknown. The
  proposed active-lane request model is also not actionable: pinned GCC
  callers pass estimated `cnunits`, with no active-VL/remaining-trip input.
  These findings are preserved as negative evidence; neither proposal has been
  implemented or hardware-tested.
- No FireSim workload is active. Continue with local compiler screening and structural model work that does not require an image build; treat s122 as a low-priority codegen observation unless a full-array-validated non-unit-stride case makes its narrower tail path reachable. Do not repeat
  s116, s2102, or stride-176 attempts.

- The preceding checkpoint began at canonical commit `607b344`; its compiler-trace work was committed and pushed through `3f7f8d4`, and the s122 screen was published at `ded0a51`. The s2102 and s31111 state below is retained as a historical detailed receipt; the latest continuation summary above supersedes any conflicting instruction in that older narrative.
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
  `<private scratch path>` is at `5b023ff` and 70 commits behind canonical;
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
- `<private scratch path>` is a separate clone on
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
| TSVC-RVV `s116` pilot | Retry-03 sample-3 panicked before workload launch and was stopped. UART archive is at `<private manager path>`; UART SHA `7cd073ca78a4202ffbb25ee06136408dd70bb0fdf4db6e49d91f6c0c0ce9c3e6`; failure receipt SHA `b6fd043226f2ba107dbe07bf3c2e8a1dbf2670cbc84af14fd646df2453aaa946`. Post-stop remote check found no matching PID and worker idle. A later manager `returncode: 0` completion receipt does not override the archived panic evidence. | Preserve the failed attempt. Do not retry or investigate the RTL failure in this campaign. |
| TSVC-RVV `s2102` | Sample 3 reached its 30-minute bound with no recoverable per-role output/checksum or target-cycle evidence; preserve it as a timeout with unknown runner outcome. The single authorized sample-4 runner-only stage passed its focused tests and shell validation, but the guarded build stopped before image creation or dispatch when FireMarshal requested prohibited `br.a7a9.img` `buildBaseImage` (private failure receipt SHA-256 `0f6176bf74004d263203d1afcbf5805ef292a1c67587398cdc361aa962fb90b1`). Worker 2 passed idle postflight (receipt SHA-256 `abb3312fe80d27889d5dccaa01b8cb724cb4508ec98c5620dd5a7db3558e5c94`). Matched request=1/request=0 binaries remain QEMU-correct; request=0 emits `vsse32.v`, request=1 is scalar. | No FireSim task or timing result exists. The one retry authorization is consumed. Do not edit the guard, build a substitute base image, or retry. |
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

- Coordinator (`/root`): continue local GCC consumer/source analysis, compare
  hash-bound generated code, integrate current focused reviews, and publish
  sanitized results. Do not repeat closed hardware experiments.
- Hardware coordinator (`/root/nabx2_admission`, completed for this
  checkpoint): worker 1 and worker 2 are idle/no reservation. Worker 1 has
  accepted isolated source admission but no initialized FireMarshal checkout
  or exact `br.bb66.img`; worker 2's s2102 attempt stopped at the reviewed
  base-image guard and its s31111 stage has no rootfs. Coordinator retains
  exclusive authority for any future worker operation; no current dispatch
  is authorized or ready.
- Reduction trace reproduction (`/root/reduction_trace_repro`, complete):
  current-profile trace did not reproduce historical 4/2/VF2. Preserve its
  summary and private raw dumps; no patch, build or hardware run.
- CHIA proposal follow-up (`/root/chia_s2102_followup`, complete): the
  active-lane request proposal was reviewed and rejected as unsupported by
  current GCC cost consumers. No implementation or target evaluation.
- Local screening (`/root/tsvc_screen_next`, complete): identified s114 as the
  strongest existing memory decision case and s122 as a possible additional
  data-movement/width case; coordinator ran the standard-argument QEMU check
  for s122 and preserved its limitations.
- Alternative model review (`/root/cost_model_alt`, complete): suggested
  independent direct-strided load/store coefficients based on one-boot E64
  data. Treat as a future hypothesis only; no new parameter or GCC rebuild is
  justified until target codegen/performance distinguishes load and store
  behavior on a matched kernel.
- Hardware-path feasibility (`/root/nabx2_admission`, complete): no fresh
  s114/s2102 stage and exact image path can run on either worker without the
  prohibited base-image build. Worker 1 lacks the initialized FireMarshal
  checkout and exact image; worker 2 has no new s31111 rootfs, and s2102's
  prior rootfs belongs to the closed timeout attempt.

No subagents or FireSim tasks are active. Immediate priorities are to select a
compiler decision with a reachable GCC cost consumer, extend matched local
cost/codegen/correctness screening, and pursue the reviewed generic-C lane only
if an exact admitted image path becomes available. Keep `s242` plus a memory
case held out. Any future target run needs a newly admissible exact
image/stage path and fresh exclusive preflight; do not weaken the reviewed
guard or substitute artifacts.

#### Latest continuation state (15:39 UTC, 2026-12-02)

- The first manager-ready timing pair (r4) is preserved but superseded before
  hardware. Independent assembly review found `measure_case.constprop` for the
  known empty-control object; that clone removed the control loop/call, so its
  subtraction was invalid. The designated coordinator stopped before any image
  build or dispatch, preserved the private r4 stage as superseded, and verified
  worker 2 idle with no reservation. Accepted rootfs, bootbinary, and driver
  hashes were unchanged.
- Corrected r5 marks the shared timing helper `noipa`. Parent and candidate
  disassembly each contain one `measure_case` function and the retained
  512-iteration indirect `jalr` loop; there is no `constprop` clone. Both r5
  ELFs pass the N=64 correctness oracle under QEMU and the v2 parser accepts
  all 35 rows. The exact pair is parent
  `f527a62c54ba08382583d308416fb73efa3ada8196cb0c90247614d03b4b1ef2` and
  candidate `a356946231e2844be21ca10e073663ff2d9d2fbe595955b633953817de525c23`.
  QEMU cycles are functional-only. The v2 contract binds these ELFs and the
  validator checks exact row count/order/cycle arithmetic. All 20 generic-C
  adapter tests pass, both captured QEMU transcripts pass the v2 validator,
  and the generated run shell passes `sh -n`.
- The exact private v2 bundle passed local intake verification. Contract hash
  is `dd2b79794513f4d646cbac2db0b3eb255d2d18cf2f137ad3895435005248cf6f`;
  archive SHA-256 is
  `3e3fc18faed6279c08770fb18e888687a59f405cade80628db3bb2239bde6473`.
  Runner SHA-256 is
  `73fabb7bb796f6def7e8b17dbcf42fc3d4beaa91580fcfc8ab911e436b71e2df`.
- The existing designated hardware coordinator is to verify/pull the v2
  commit, intake the exact private bundle, run fresh formal preflight, and
  stage only this named workload through the existing guards. No new image
  build, dispatch, or target cycles are recorded for r5 yet. Stop if any
  guarded step requests a base-image/trigger rebuild; preserve the accepted
  bootbinary and driver.
- Private current pair, disassembly, vectorizer dumps, and QEMU transcripts:
  `<private scratch path>`.
  The superseded r4 artifacts remain separately under the r4 path. Scratch has
  47 GB available; home remains full. Keep large artifacts on scratch.
- Canonical worktree: `/tmp/saturn-canonical`, branch
  `codex/saturn-cost-model-implementation`. Commit `108dbf6` is the current
  pushed parent; v2 source, contract, provenance and status corrections are
  local pending commit/push. No target-cycle result exists.

#### Previous continuation state (14:53 UTC, 2026-12-02)

- Local mode-aware VLS-unroll prototype is complete in
  [`saturn-mode-aware-vls-unroll-v1`](candidates/saturn-mode-aware-vls-unroll-v1/README.md).
  It changes the VLS-unroll iteration estimate to the target `POLY_VALUE_MIN`
  vectorization factor, with a zero-safe fallback/skip. The source patch,
  evidence JSON, and review caveats are saved in that candidate directory.
- The isolated GCC 15.1 build and 14 matched Rocket/Saturn tune binaries
  passed build and QEMU correctness for N=2,4,8,16,32,64 and held-out N=128.
  At N=64, Saturn now estimates VLS VF2 (32 iterations, above the default
  peel limit 16), selects VLA instead of fixed VLS, and generates runtime-AVL
  loops. This changes all seven kernel functions in the boundary microbench;
  it is a broad mode-selection effect, not a DIV-only change. Rocket `.text`
  matches its prior control at N=2–64; the two candidate N=64 tune-role ELFs
  are identical. There are no target cycles or performance claims yet.
- Private compiler outputs, vectorizer dumps, QEMU logs and assembly are on
  scratch under
  `<private scratch path>`.
  The original shared GCC source/build, FPGA artifacts and worker state were
  not modified. One initial isolated configure/build attempt failed because
  the generated ISL include directory was missing; the corrected build passed.
- Next: request a fresh read-only worker admission/preflight through the
  designated hardware coordinator. If an exact accepted image and invocation-
  cycle collection path are available, run one matched Saturn control/candidate
  pilot; otherwise continue local mode/cost traces and keep this candidate
  unevaluated. Do not start a DIV cost coefficient experiment until the
  mode-selection candidate has target feedback or a clear admission blocker.
- Designated read-only admission check is assigned to
  `/root/hardware_vls_pilot`; it has not reported a fresh preflight or launched
  a task yet. The canonical tree remains clean at `c741bf1` before adding the
  follow-up CHIA evidence packet.
- The sanitized CHIA follow-up manifest now carries the prototype record and
  prior DIV/REM hardware summary. The proposal call could not run from host
  Python because Ray is absent. The existing `trazzaque-spec-chia:local` image
  has Ray 2.54 but does not contain the Codex CLI required by `CodexLLM`; no
  credentials were mounted and no proposal record was generated. Resume via
  the configured CHIA/Codex environment when available; do not bypass it by
  synthesizing a proposal.


#### DIV/REM sensitivity and guest-path comparison (2026-12-02)

- The clean isolated GCC candidate was checked against its known-good parent on
  the new integer DIV/REM kernel suite. At neutral issue=1/element=0, assembled
  `.text` is identical for N=2,4,8,16,32,64,128; both compiler variants pass
  the QEMU output oracle at every N. The 70-profile sensitivity grid (issue
  0/1/2/4, element 0..4, two combined settings; e32/e64 single DIV/REM,
  independent pairs, dependent chains, and scalar recurrence) also passes all
  QEMU checks. This is codegen/correctness evidence only. No coefficient has
  been selected and no new target timing is claimed. See
  `hardware_review/int-divrem-cost-sensitivity-20261202.md` and its compact
  machine-readable record. The complete compiler dumps, assembly, ELFs and
  QEMU outputs remain on scratch.
- The hook's tested slope is one estimated 8-lane factor per e32 DIV/REM
  statement and one 4-lane factor per e64 statement; dependent and independent
  operations currently receive identical per-statement charges. The scalar
  quotient recurrence remains non-vectorized due to a non-associative reduction.
  Follow-up target comparisons should retain single-operation e32/e64 kernels
  as calibration and independent-pair/dependent-chain kernels as held out. Do
  not infer cycles or GCC units from each other.
- A bounded read-only audit compared failed VLS and s116 guests with s2102 and
  the prior generic-C stride-176 path. The accepted base rootfs, `br-base-bin`,
  Linux/BusyBox config, initramfs, and AGFI match in the inspected receipts;
  the task rootfs overlays differ. VLS/s116 panicked before workload dispatch,
  while s2102 reached its dispatch marker (complete result receipt not found)
  and generic-C stride-176 executed/captured scalar and Saturn-x1 roles
  (Rocket control status 2). These records do not isolate the panic cause. All
  use a 1-GiB rootfs disk size; no guest-RAM-size difference was found. Reuse
  the exercised generic-C FireMarshal base/entrypoint for future generated
  kernels when a fresh stage is admitted; do not retry VLS as-is. Details are in
  `hardware_review/guest-construction-diff-20261202.md`.
- The read-only hardware agent is complete. No hardware task, image, driver,
  worker, or descriptor changed during this work. The prior VLS failure remains
  closed, and all conclusions about its panic are unresolved.

#### Application pilot recovery and storage checkpoint (2026-12-04 12:20 UTC)

- The first MCF/NAB application pilots remain invalid for different reasons.
  MCF worker1 sample 2 reached the executable but the generated bundle supplied
  expected `inp.out` as `inp.in`; status 255 and 1,774,430 cycles are not a
  performance sample. NAB worker2 sample 1 panicked in `S10mdev` before the
  benchmark launch marker. The UART reports an illegal instruction in
  `do_raw_spin_unlock+0x88` at guest uptime 1.273 s. This is a guest/platform
  failure, not evidence about NAB codegen or the prior TSVC timeout. Full
  sanitized identities and exclusions are in
  [`SPEC_APPLICATION_EVALUATION_20261204.md`](SPEC_APPLICATION_EVALUATION_20261204.md).
- Corrected MCF scalar, stock, Saturn-parent/integrated-V2, and numerical-only
  bundles now use the official `inp.in`, both expected outputs, exact QEMU
  checks, and strict bundle intake. Parent and integrated-V2 MCF ELFs are
  byte-identical; do not schedule duplicate target work. There is still no
  valid SPEC performance result. NAB likewise has no valid target result.
- Fresh strict preflight using the old manager checkout fails because that
  checkout is on `research/rocket-vector-cost-model` with unrelated dirty
  files and an older `preflight(platform_path)` interface. Its source-status
  mismatch is the exact untracked workload-descriptor set, not a changed
  FireSim pin: both worker FireSim trees remain at
  `b7927ea504c501194eaec3e993c415f2270170f8`. The canonical verifier admits a
  stage's own exact descriptor ID and exact retained descriptor/README paths;
  it must be run from an isolated package copy, without editing the shared
  manager checkout or broadening allowlists.
- A direct read-only worker check confirmed both workers idle on the accepted
  AGFI `agfi-012e92467d7d2149a`, accepted driver SHA
  `5d3353ea8e6bf2891555da3d7b29122b1143a2e3d8c61a2a55741f1fd0bc94bd`, and
  SDK `80b34d3c25aff03353c0b4f2d304bb6067a5011d`. At 12:18 UTC worker1 had
  4,017,614,848 bytes free and worker2 had 7,945,396,224 bytes free. No
  descriptor, image, accepted artifact, or worker file was changed in this
  checkpoint.
- The exact failed stages and both private evidence archives passed the
  canonical isolated verifier. Cleanup commit `b669423ab` adds a narrow
  evidence-bound mode to `saturn_space.py`; seven focused tests pass. The
  helper used fresh per-worker preflight, acquired the existing exclusive
  worker lock, checked the physical worker/AGFI/SDK/driver and idle state, and
  deleted only each failed run's two workload-named rootfs copies. Manager
  images, stage receipts, raw evidence, accepted platform artifacts and all
  other worker files remain preserved. The worker copy modified by each guest
  was identified by a digest mismatch and removed only because the exact
  failed attempt and archived failure were independently bound; the untouched
  rsync copy matched the receipt digest.
- Worker1 reclaimed 4,294,975,488 allocated bytes and passed idle postflight
  at 8,312,565,760 bytes free. Worker2 reclaimed 4,294,983,680 bytes and passed
  idle postflight at 12,231,950,336 bytes free. Both still report the accepted
  AGFI, driver, shell and SDK. Hash-bound cleanup receipts are preserved
  privately as `mcf-stock-cleanup.json` (SHA-256
  `cc6ec9a2afa051a557bf90a1164bd903aac66118434854cbe53057d992152ea9`) and
  `nab-stock-cleanup.json` (SHA-256
  `5b227fb6e7b3d7d191a282b29ccf71ae228c47090367aa13fa8156bd020e8461`). The
  evidence archives remain unchanged and their transferred copies match the
  original hashes recorded above.
- The canonical verifier package was staged under a unique manager `/tmp`
  directory from commit `b669423ab`; its source archive SHA-256 is
  `9f71d5d0816c8379967a4b5f94a4b1dd7d6a1ae319565c6360f070efab9b174b`. The
  manager checkout was not changed. Its older strict preflight remains
  incompatible; do not use it for new admission. Future application stages
  must use the isolated canonical verifier and a fresh stage-specific receipt.
- Next: prepare a fresh corrected MCF stock stage with a new workload/image
  identity and compare it to a distinct compiler variant only after the stock
  invocation passes both official output oracles and clean shutdown. In
  parallel, prepare the separate NAB stock attempt with a fresh identity; do
  not reuse either consumed pilot. Only a correctness-passing target run may
  enter CHIA application feedback. Continue kernel-level CHIA work and
  decision-boundary evaluation while FireSim stages are prepared.

#### TSVC validation batch attempt (2026-12-04)

- Batch v1 sample 2 was staged and run once on worker 2 after QEMU passed its
  twelve role/kernel checks. The guest entered Linux, but the target run is
  invalid: scalar `s000` faulted while the marker stream reported `s4115_ref`,
  scalar `s112` emitted progress for loops beyond its requested pair, and the
  stock `s000` role stopped before a complete initialization marker. The
  900-second manager invocation timed out; simulator heartbeat was not treated
  as guest progress. No cycle samples were accepted.
- The exact admitted driver was stopped through the reviewed hash-bound
  diagnostic cleanup. Worker 2 strict postflight passed and worker 1 fresh
  preflight passed. Current free space is about 5.54 GB (worker 2) and 3.89 GB
  (worker 1). No second worker task was dispatched.
- Identities, exclusions, and private evidence hashes are in
  [`hardware_review/TSVC_VALIDATION_BATCH_20261204.md`](hardware_review/TSVC_VALIDATION_BATCH_20261204.md).
- Next gate: resolve the selector/marker mismatch and stock initialization
  stall, then prepare a smaller exact-kernel batch with QEMU marker-contract
  tests. Do not reuse this consumed sample or claim a performance result.

#### Original portable TSVC multi-kernel batch and guest progress-channel failure (2026-12-05)

- The canonical checkpoint `b19313422` added a fixed seven-ELF batch of
  standalone original portable-C TSVC kernels s000, s111 and s112. It contains
  no TSVC-RVV selector or explicit RVV reference kernel, uses distinct scalar
  and GCC-auto-vectorized executables, and checks full arrays after each
  timed region. The exact local bundle passed the fixed manifest/hash checks;
  all 79 generic-C lane tests passed.
- One guarded worker-1 task ran the batch guest to clean shutdown and passed
  the Saturn VLEN=256 probe, but all seven executable attempts exited 126
  before their TSVC main-entry markers. No oracle or target-cycle records
  exist; discard all batch performance interpretation. The validator rejects
  the role statuses and marker sequence. Whole-boot cycles and simulator
  heartbeat are not workload evidence.
- Source inspection identified a likely harness failure: the fixed driver
  returns 126 if its `progress_init()` cannot open `SATURN_PROGRESS_DEVICE`;
  the runner sets `/dev/console`. The s000 scalar ELF is byte-identical to the
  same ELF that passed in the previous worker-2 s000 pilot, and the attempted
  guest verified its copied hash and mode before invocation. The output/stderr
  are empty and there are no main-entry markers. This strongly implicates the
  progress-channel open rather than TSVC kernel execution, but no `errno` was
  captured, so an ELF exec failure has not been formally excluded.
- Old successful worker-2 s000 and failed worker-1 batch rootfs hashes differ
  (`781d532a…a86d7` vs `0b96ab92…ac681e`); this is not an exact-image
  cross-worker comparison. They use the same accepted base-rootfs
  (`593aacae…c4ee5c`), bootbinary (`dbdf30ca…673eb8`), ext4 UUID and byte-
  identical `/etc/inittab`, `/etc/fstab`, `rcS`, `S10mdev`, `S99run` and
  BusyBox. Both on-disk `/dev` listings are also byte-identical and contain no
  static console node. Runtime device-node state was not captured. Worker 1
  success of same ELF + worker 2 failure is suggestive of environmental
  variability but cannot yet separate worker from stage image.
- Exact raw evidence is archived privately on scratch at
  `tsvc-original-batch-run001-failure-20261205/evidence.tar.gz`, SHA-256
  `c6baee51829f18baf1fc1b1ae32e16b49d0e11ee911dd1594d4ef392227588ed`.
  Both workers passed fresh read-only postflight after the task; worker 1 had
  3,725,664,256 bytes free and worker 2 had 2,273,435,648 bytes free. No
  accepted image, driver or FPGA artifact changed. The detailed sanitized
  record is
  [`original-portable-tsvc-batch-local-20261205.md`](hardware_review/tsvc-rvv-pilot/original-portable-tsvc-batch-local-20261205.md).
- Next: add a fixed guest progress-channel diagnostic (including path and
  captured errno) and create a narrowly guarded exact-image cross-worker replay
  path. Do not retry this consumed stage. Keep the historic S10mdev kernel
  panics distinct from this runner-stage 126 result.
- Delegation remains unavailable: a focused `spawn_agent` call failed while
  persisting the agent relationship. Existing completed agents reported the
  command execution host unavailable; no files or hardware state changed from
  those agents. The exact 210-file completed-session archive is verified, but
  its source files remain pending the user's explicit deletion approval. Home
  remains full; raw experimental evidence and builds stay on scratch.

#### Standalone original portable s2102/s31111 continuation (2026-12-05)

- The worker-2 seven-ELF original-C batch result is already preserved; this
  continuation did not retry or alter it. The earlier worker-1 status 126 is
  still not fully attributed: its captured record lacks the open return value
  and errno, so open failure is plausible but ELF `exec` failure was not
  formally excluded. The seven-ELF worker-2 run demonstrated that the same
  batch contract can enter all seven programs, pass their full-array oracles,
  and shut down cleanly on that run. Treat the batch as correctness/execution
  evidence only; one sample/role does not establish timing validity or reliable
  cross-worker behavior.
- The s31111 adapter contract is now wired end-to-end locally: manifest and
  source hashes, scalar-result output parsing against a fixed independent
  reference and input FNV, exact role-bound main/init/kernel/oracle/shutdown
  marker ordering, inherited-stderr progress to guest UART while the role is
  running, and per-role oracle comparison.
  Its support function assigns `STDERR_FILENO` directly and returns success;
  it does not open `/dev/console` or another progress path. The generated
  runner sets only the role name for this contract, redirects benchmark stdout
  to its result file, leaves stderr inherited for live UART progress, and
  passes `sh -n`.
- Private s31111 bundle: `/scratch/trazzaque/Corey/tsvc-original-s31111-bundle-v1-20261205/`.
  Manifest SHA-256 `c42d4d2edb7088cc04e583ac816a65baf5b669b26953790896868820f133588a`;
  scalar ELF SHA-256 `44f711312afceed07bd9b5c9e46f2823ee50a7fa361ba62bb2a3feca9b8c40e7`;
  stock ELF SHA-256 `5c5ddaa07710d387157e605aa519d200f65f0f811fbc35e8b56fff26e687f40a`.
  Adapter `verify_bundle()` accepts the exact files and static RISC-V ELFs.
  Stock and Saturn ELFs are byte-identical; roles are scalar-only and stock
  auto-vectorized. This is a fixed bounded extraction, not standardized TSVC.
- Local validation: all 85 generic-C lane tests pass; `git diff --check`, fixed
  manifest/source hashes, bundle intake, and runner shell syntax pass. Earlier
  host-only s31111 oracle testing passed. No RISC-V/QEMU result or new target
  run exists for s31111. The local s2102/s31111 screen remains in
  `hardware_review/tsvc-rvv-pilot/original-portable-s2102-s31111-local-screen-20261205.json`.
- Current manager read at 2026-12-05 05:11 UTC found an active SSH archive
  transfer of two worker image files and no direct FireSim/marshal/QEMU task
  process. It did not perform a fresh formal worker preflight; last recorded
  postflight says worker 2 idle, while worker 1 admission remains blocked by
  source-pin/status mismatch. Do not dispatch or infer fresh availability while
  the archive copy is active. Remote Ray services are resident, so process-list
  absence alone is not a worker-admission receipt.
- Delegation retry also failed to persist an agent relationship. The already
  completed platform-failure and TSVC-batch agents independently report their
  execution host unavailable; they changed nothing. Continue local screening
  and contract validation without duplicating those investigations. Home
  remains full; scratch has room for builds and private bundles.
- Next: once the archive transfer finishes, obtain fresh per-worker read-only
  admission receipts. If worker 2 passes and the exact s31111 stage is admitted
  without rebuilding protected artifacts, run a bounded correctness-only
  pilot before considering its cycle output. Otherwise add the new fixed roles
  to a future multi-kernel bundle, with independent semantics and no timing
  claims until the measurement gate passes. Continue local screening of other
  original portable kernels meanwhile.

#### Recovery after transfer and TSVC target samples (2026-12-05 13:36 UTC)

- The earlier archive transfer is no longer active. A read-only process check
  found no active `scp`, `rsync`, FireMarshal, QEMU, infrasetup, or runworkload
  task; the manager's long-lived Ray services remain resident. Both recent
  sample tasks completed with return code 0 and clean idle postflight:
  s2102 request0 sample 3 on worker2 and s31111 sample 3 on worker1. Their
  results are already recorded in the sample-003 JSON reports; this recovery
  did not dispatch duplicate work.
- The s2102 sample-003 record has matching full-matrix output hash and zero
  mismatches for scalar and `request0`. It reports 197,275,789 versus
  37,961,194 target cycles for the 100-sweep standalone kernel. The request0
  ELF emits `vsse32.v`; only the direct-strided request-cost setting differs.
  This is a one-sample, fixed scalar-then-candidate pilot with no scale gate or
  certified cycle semantics; treat its large difference as exploratory, not a
  confirmed model improvement.
- The s31111 sample-003 record has matching result and zero mismatches for
  scalar and stock. It reports 2,977,835 versus 1,898,527 target cycles in the
  fixed order. Stock and Saturn-tuned ELFs are byte-identical, so it is a
  vector-versus-scalar baseline result, not an incremental Saturn-model gain.
  It is also exploratory: one sample per role, no counter-scale check, and no
  independent counter certification.
- Both workers passed fresh read-only preflight at 13:35 UTC using the exact
  retained generic workload IDs and the isolated verifier package. Worker1 is
  idle with 59,515,801,600 bytes free; worker2 is idle with 8,733,097,984 bytes
  free. Platform locks are unchanged (worker1 SHA
  `53de3b6e1abb8b30773374565077e333939c36dcb6c19d473baa2235a283f8b8`, worker2
  SHA `7de40eba01b2e49a0c815c7ac9f8f0205fca8332f048bc5ca129afef73cfb2a5`).
  Fresh receipts are private under manager `/tmp/saturn-live-preflight-20261205-1326/`;
  they expire after 300 seconds and authorize no dispatch by themselves.
- Worker2's earlier source-status mismatch was one exact generated descriptor
  from the consumed s112 sample-001 panic. The local verifier now retains only
  that exact ID for descriptor/README source-status checks; a nearby ID is
  rejected by the new focused test. This is not retry authorization. The
  isolated manager verifier has the same source-status SHA as this worktree.
  `git diff --check`, Python compilation, and direct exact-ID/nearby-ID checks
  pass. Pytest is not installed in the available host Python environments, so
  the new pytest test has not yet been run through pytest.
- Home has 9.6 GiB free and scratch has 90 GiB free. The approved 210-member
  completed-session archive still passes `zstd -t`; all original session files
  in its manifest were already absent at the last inventory. No further
  session or research files were deleted. The verified archive remains at
  `/scratch/trazzaque/Corey/storage-backup/codex-completed-subagents-2026-12-05/`.
- CHIA follow-up: the first new fixed reduction-finalization charge was
  rejected because the N=8 trace already accounts for the reduction and
  scalar extraction. A second proposal suggested `vec_to_scalar=2`; evidence
  review found that exact value had already been screened in MCF at -1.889%
  versus its paired control (unconfirmed historical result). A third CHIA
  call received that result and retained the proposal only as a bounded N=8
  TSVC sensitivity test with s31111 held out; it did not propose a new
  structure. Proposal, review, source trace, hardware evidence, and the exact
  hash-bound evidence manifest are preserved in
  `hardware_review/characterization/chia-reduction-followup-20261205/`.
  No compiler candidate has been built for this proposal yet.
- Next: (1) validate the exact Saturn VLS/VLA `vec_to_scalar_cost` consumer and
  pinned GCC source identity, then screen candidate value 2 locally for N=8,
  s31111, and transfer controls; do not treat the historical MCF result as a
  confirmed regression or the TSVC result as global evidence; (2) use the
  existing original-portable batch pipeline and full-suite screen to select a
  broader 10–20-kernel set with scalar controls, compiler-decision contrasts,
  correctness oracles, and unchanged negative controls; (3) stage only a new
  fixed bundle with current worker receipts, preferring worker1 while worker2
  storage remains lower; (4) keep boot-panic and TraceRV work independent of
  these performance experiments. Do not retry the consumed s112 stage.
- A local scratch preservation copy of both sample-003 manager stages,
  collected guest result directories/UARTs, and exact FireSim run logs passed
  `tar -tzf`; 115 members, archive SHA-256
  `7d39b9ff787623eefcd4c7bbfb64454172bc93d2a749924b901b82087f1961ec`, at
  `/scratch/trazzaque/Corey/tsvc-target-captures-20261205/s2102-s31111-samples-20261205.tar.gz`.
  Existing per-experiment raw archives remain canonical; this is a recovery
  copy, not a new result identity.

### Resume after TSVC archive transfer and stale receipts (2026-12-05 08:05 PT)

- The previously active manager archive transfer has completed. Read-only
  manager inspection at 15:52 UTC found no active `scp`, `rsync`, FireMarshal,
  infrasetup, runworkload, or QEMU task. The two original-portable TSVC v2
  attempts are complete failed-boot stages, not active tasks. Their sanitized
  failure reports and private evidence archives remain preserved; do not retry
  either consumed stage.
- Fresh formal read-only preflight passed both workers at 15:53 UTC with the
  exact retained generic-C stage IDs. Both are idle on accepted AGFI
  `agfi-012e92467d7d2149a`, driver SHA
  `5d3353ea8e6bf2891555da3d7b29122b1143a2e3d8c61a2a55741f1fd0bc94bd`, SDK
  `80b34d3c25aff03353c0b4f2d304bb6067a5011d`, and shell `0x10212415`.
  Worker1 has 57,317,662,720 bytes free (platform-lock SHA
  `53de3b6e1abb8b30773374565077e333939c36dcb6c19d473baa2235a283f8b8`);
  worker2 has 6,543,179,776 bytes free (platform-lock SHA
  `cf02c794741cae1d77cfcecc3b5724f4f040023de248e31309591292b0361ad0`).
  The 300-second receipts are private in manager `/tmp/saturn-live-preflight-current/receipts/`;
  verified receipt hashes are worker1 `6441b821c2a9d332c1cde70a73a4844141c27e98dc7fa2b3fe53d877d2d60b28`
  and worker2 `51e6b2e8850e546aa88ff53179a080ae283f7b5f102bb4c885b582d9943b59fe`.
  These receipts establish availability only; they do not authorize any task.
- The two generated TSVC v2 descriptor/README pairs remain retained by exact
  IDs only: worker1 `saturn-generic-c-076c6e62b68c8af9e421caf7` and worker2
  `saturn-generic-c-6d5d7f9d471c43ed4fa1bfd3`. Local strict lane checks and
  the 89 generic-C tests pass; nearby IDs remain rejected. Worker1 can be used
  for the next correctness-ready stage. Worker2's 6.1 GiB free space is a
  constraint; recover its obsolete failed-stage image copies only through a
  reviewed, receipt-bound cleanup path. No image or task was changed in this
  checkpoint.
- CHIA's reviewed follow-up now has an implementable structural candidate:
  split the existing direct-strided request multiplier for stores from the
  existing load parameter, defaulting the new option to 1 for exact parent
  parity. The patch adds `riscv-saturn-direct-strided-store-request-cost`
  and replaces only the `vector_strided_request_store` consumer under the
  existing Saturn costing gate. The corrected patch passes dry-run against an
  isolated source copy; no GCC source/build outside scratch was modified.
  The V2 profile helper, parent profile, request-zero profile, schema and
  focused tests are present. Profile tests pass 12/12. The CHIA proposal is a
  sensitivity hypothesis motivated by one exploratory s2102 result, not a
  performance claim. The compiler build is in progress in the isolated
  `/scratch/trazzaque/Corey/saturn-store-request-split-v1-build-20261205/`
  workspace (`make ... all-gcc`, existing session 78589); no candidate ELF,
  decision trace, QEMU result, or new hardware result exists yet. Do not start
  a duplicate build.
- TraceRV source semantics are now pinned more precisely: accepted Chipyard
  root `19a07f6b8d4d1db81f5561d9aeceb2cdc43407fe`, FireSim `b7927ea504c501194eaec3e993c415f2270170f8`, and
  `TracerVBridge.scala` SHA
  `302a23c5873d1f21889e799b2578c7d6285a1db510467989b8a8881c5137db70`.
  Selector 2 arms/disarms on exact dynamic retired-PC matches, not a numeric
  PC interval; the probe's call at `0x100b0` arms and return-site event at
  `0x100b4` stops capture after the higher-address compressed probe body.
  This clarifies the manifest and does not diagnose fetch/redirect cause. The
  TraceRV, structural-proposal and generic-C test sets pass 24, 89 and 12
  focused checks respectively (125 total); `git diff --check` passes.
- Independent review delegation remains unavailable: the attempted store
  model reviewer reported the command host missing before execution, made no
  edits and ran no hardware. Continue with coordinator review and record this
  limitation rather than launching duplicative agents.
- Current home free space is 9.3 GiB; scratch has about 84 GiB free. The
  verified completed-session archive remains on scratch. The only current
  active local experiment is the isolated GCC build. Next: finish that same
  build, verify the new parameter/default and compile matched parent/store0
  s2102 plus direct-strided load controls, validate correctness and emitted
  code, then decide whether a fresh worker1 pilot is worth staging. In
  parallel, expand original portable TSVC kernel selection using the existing
  full-TU screen; do not treat the two v2 boot failures as a reason to stop
  TSVC or as performance results.

### Checkpoint: store-request split reaches matched local validation (2026-12-05 08:28 PT)

- The interrupted archive transfer is no longer active. A read-only manager
  process check at 16:13 UTC found no `scp`, `rsync`, FireMarshal,
  `infrasetup`, `runworkload`, or QEMU task (the only process match was the
  query shell itself). The earlier seven-ELF and v2 batch failures remain
  preserved; neither consumed stage was retried.
- The isolated compiler build completed in scratch. It contains the new
  store-only Saturn parameter with default 1. `xgcc` SHA-256 is
  `bd095a366498d505322bb8adddc4a984f5936476961c557b4452746edda35683`; `cc1`
  is `145f1cec5b272789134bdd9d1f203a350694d168ecc4c178dc9dbd2f1dca1fa5`.
  The new parent s2102 ELF is byte-identical to a rebuild by the prior
  compiler with the same inputs/support objects (`3133b17c…f6c32e83`), which
  validates default-1 parity for this probe.
- In the same source/kernel/support build, setting only
  `riscv-saturn-direct-strided-store-request-cost=0` produces ELF
  `f762919cc192a75a1e49bf94012404ed9b22054182123207ba1e1326eeddf91d`.
  Parent assembly is `7718fd13…20a58e8` and contains no strided vector store;
  request-zero assembly `81277885…de2639` contains `vsetvli e8,mf4` and
  `vsse32.v` (EEW32, EMUL=m1), stride 1024 bytes. The compiler trace shows a
  selected candidate path moving from vector body cost 9 at estimated VF 8
  (rejected) to cost 1 (selected). Earlier alternate vector-mode attempts
  remain in the dump; do not conflate them with the final codegen decision.
- Scalar, parent, earlier shared-request-zero control, and store-request-zero
  ELFs pass the full 256x256 identity matrix under the extracted QEMU 8.2.2
  user emulator. Expected/actual FNV is `acd96c78c2c8fb25`, mismatches 0.
  QEMU cycles were discarded. This is correctness and decision evidence only,
  not target performance evidence.
- A new exact generic-C contract
  `tsvc-original-s2102-store-split-v1` binds the fixed kernel/support source,
  new reproducible role build script, CHIA patch, v2 profiles and the two
  exact ELFs. The offline bundle hash is
  `addc00a9e75aa00f9d97d3bd0364694f345b0e60da3b29a9ab799fd0d8d4d647`; parent
  and candidate hashes are listed above. The adapter verifies the model patch
  and profile hashes and admits only this exact fixed manifest. Focused
  generic-C, profile and TraceRV tests pass (113 total); Python compilation,
  manual bundle verification and `git diff --check` pass.
- Independent subagent review remains unavailable because the execution host
  fails before repository access. No manager or worker state was changed beyond
  read-only status checks and retrieval of the matching worker1 platform-lock
  JSON. That lock SHA is `53de3b6e1abb8b30773374565077e333939c36dcb6c19d473baa2235a283f8b8`;
  it is a snapshot, not a current worker receipt. Current live formal preflight
  still must be refreshed through the isolated manager verifier immediately
  before stage/install/task operations. Worker1 remains the preferred next
  target because worker2 has lower free space. No candidate stage or hardware
  task has been created for this pair.
- Next: push this local validation milestone; refresh the manager verifier
  from that exact commit; obtain fresh read-only preflight; stage the exact
  two-ELF pair with the locked-rootfs workload-only image path; run the bounded
  pilot only after image and source-status gates pass. Afterward, reuse the
  original portable TSVC compiler screen to expand the multi-kernel batch and
  continue CHIA's feedback from the measured result. Do not promote the
  store-request coefficient from this single s2102 boundary.

### Checkpoint: local store-request candidate is coherent (2026-12-05 08:36 PT)

- Recovered the staged local work without touching accepted worker images or
  consumed task stages. The tracked patch was converted to a whitespace-clean
  minimal unified diff, then applied to a scratch copy and byte-compared with
  the GCC candidate source. Patch SHA is now
  `f281780e87e809a51e2537b057f29b42527f52ab125f48db437921273ec6089a`.
  The exact fixed workload contract and candidate metadata were updated to
  bind that hash. Existing parent and request-zero ELF identities did not
  change.
- The refreshed private bundle directory is
  `/scratch/trazzaque/Corey/tsvc-original-s2102-store-split-v1-20261205-patchfix/`;
  the old copy is retained unchanged as a historical receipt. Its manifest is
  SHA `281f400857729fe1b96dbbe5498d79f4cce2eed814c907d55f5a79bb7440b96a`,
  and `adapter.verify_bundle()` accepts the exact two ELF hashes
  `3133b17c…f6c32e83` (parent) and `f762919c…eeddf91d` (store-request-zero).
- Re-ran generic-C adapter, V2 profile, and TraceRV-focused tests: 113 passed.
  `git diff --check` passes. The fixed contract's offline bundle verification
  and the isolated patch application check pass. QEMU oracle evidence is
  unchanged and remains correctness-only; no fresh hardware measurement has
  been made.
- Manager process inspection at 16:34 UTC found no archive transfer, FireMarshal,
  infrasetup, runworkload, QEMU task, or active worker operation. This confirms
  the transfer is no longer active, but the existing worker receipts are stale.
  No fresh formal preflight has been run in this checkpoint. The candidate has
  not been staged, constructed, or dispatched. Next hardware gate is to refresh
  the isolated manager verifier from the pushed commit, run a new read-only
  formal preflight on worker1, and only then create a fresh unique stage if the
  fixed bundle and all image/source guards pass. Worker2 is deferred because its
  free space was last reported near 6 GiB.
- Do not interpret the new store request coefficient as a validated improvement.
  The only new evidence so far is a GCC profitability boundary plus QEMU
  correctness; the previous hardware sample used a different ELF identity.
  If admitted, compare this exact parent/candidate pair once, preserve all
  outcomes, and stop on any base/trigger rebuild request or boot failure.
- Independent CHIA evidence/proposal artifacts and the broader portable TSVC
  batch pipeline are included in this checkpoint. The next local workstream is
  to use the full-suite screening to choose a broader, compiler-sensitive
  portable TSVC batch (including s2102/s31111 where correctness permits), with
  original scalar semantics and distinct optimization/validation/held-out
  labels. Do not resume SPEC campaigns or consumed failed stages.

### Checkpoint: s2102 store-request target pilot completed (2026-12-05)

- The exact parent/store-request0 s2102 bundle completed on worker 1 using the
  locked-rootfs overlay path and the accepted Saturn AGFI/driver. The manager
  run returned 0; the guest passed S10mdev, entered S99run, emitted all six
  benchmark phases per role, passed both full-array oracles, and shut down
  cleanly. Worker 1 passed idle postflight. Its postflight recorded about
  55.1 GB free; the manager root filesystem had about 63.1 GB free. A read-only
  manager process check found no active transfer, FireMarshal, QEMU, or
  workload task. These are observations; formal receipts must be refreshed
  before any new stage or dispatch.
- The parent reported 197,276,028 `rdcycle` counts; store-request0 reported
  38,018,730. Both outputs have FNV-1a64 `acd96c78c2c8fb25`, zero element
  mismatches, and status 0. This is an 80.73% reduction in reported cycles
  (5.19x ratio) for one parent-then-candidate pair in one boot. Treat it as
  promising exploratory feedback only: no scale gate, reverse order, or
  independent-boot repeat was included, and final counter semantics are not
  certified. Do not promote the coefficient from this sample.
- Sanitized result and provenance are in
  `hardware_review/tsvc-rvv-pilot/s2102-store-request-split-pilot-20261205.json`.
  Raw manager evidence remains private in the verified scratch archive named
  there (SHA-256 `bb57cf8e108d8c5878d94666f98a43f62d5cf53f80b0615ab40d98d8dcb27e2f`).
  The run-stage identity is consumed; do not reuse it.
- The pilot exposed a validation plumbing gap: single-kernel original-portable
  TSVC runner stderr held valid progress records, but the runner did not relay
  them into UART, so the ordinary UART validator could not see benchmark
  progress. A narrow runner change now cats each captured role stderr before
  its role-end marker; a focused test verifies ordering and that it does not
  open `/dev/console`. The full generic-C lane, profile, and TraceRV test set
  passes (114 tests). This changes future guest evidence only; the completed
  pilot was independently checked against its archived stderr, result, UART,
  clean shutdown and postflight.
- The existing proposal runtime (`chia-proposer-runtime-20261203`, `gpt-6-sol`,
  high reasoning) was run with a SHA-bound evidence packet. Its first response
  redundantly proposed the already completed store-request split. After that
  outcome was added to the evidence packet, the second response proposed a
  different structural hypothesis: model matched per-element store demand as
  common to scalar and vector alternatives, while retaining the request cost
  in absolute accounting. CHIA cited the exact cost boundary (eight store
  request cost units versus scalar iteration cost 1 at VF 8) and the pilot.
  This is a substantive proposal-to-feedback step, not an implementation.
  Review allows a local cost-trace/prototype only: equal request counts do not
  prove equal Saturn latency or throughput, and cancellation could remove
  legitimate path differences or double-count scalar stores. Review and
  proposal records are in
  `hardware_review/characterization/s2102-store-request-pilot-20261205/`.
- Latest local screening still identifies s2102's 1024-byte-stride store and
  the s31111 four-element reduction helper as compiler decision boundaries
  under vectorizer bypass. Screening is not runtime or performance validation.
  Continue the original portable TSVC batch pipeline with multiple kernels;
  use s2102 plus distinct load/indexed/reduction controls, and label
  optimization, validation and held-out sets before tuning further.
- Next: commit and push the runner relay/test and this result checkpoint; then
  refresh read-only preflight for both workers. Stage a short multi-kernel
  portable TSVC batch only after exact image/source admission and worker disk
  checks pass. The older QEMU NAMd processes seen locally are not modified by
  this work; do not terminate them without determining ownership/task scope.

### Recovery checkpoint: worker-2 disk cache reclaimed; batch-v2 boot failure separated from benchmark (2026-12-05)

- The previously active artifact transfer has completed. A manager process
  inspection found no active archive transfer, FireMarshal operation, QEMU, or
  workload process. The prior worker receipts were stale; fresh formal
  read-only preflight was therefore run for both workers after cleanup.
- Under the existing exclusive worker lock, cleanup removed exactly nine
  `rsyncdir` image-cache files only after verifying each was a regular file
  byte-identical to its same-name retained top-level image. No stage, receipt,
  accepted image, base image, driver, or workload artifact was removed. The
  verified post-cleanup free space rose from 6,543,036,416 to 17,280,491,520
  bytes (10 GiB reclaimed). The sanitized per-file manifest is
  `hardware_review/storage/worker2-rsyncdir-cache-cleanup-20261205.json`;
  its source receipt hash is recorded in that file and raw manifest remains on
  scratch. Worker 1 also passed fresh idle preflight.
- Fresh preflight found both workers idle and accepted platform hashes intact:
  worker 1 receipt `1b750d1c…070bc7`, about 55.13 GB free; worker 2 receipt
  `6a21c254…7ff3b8b6`, about 17.28 GB free. The receipts are short-lived and
  are not reusable for a later stage; refresh immediately before manager work.
- Both standalone portable-batch-v2 attempts failed during Linux startup,
  before the runner's `main-entry` marker. Worker 1 and worker 2 UART records
  show an early illegal-instruction trap with VS off during startup; no kernel
  ELF ran and no cycle rows were produced. Keep these as boot-failure evidence,
  not TSVC correctness or timeout evidence. Do not consume/retry those stages.
  The known s2102 single pilot remains a distinct successful exploratory target
  result recorded above; it does not establish reliable batch boot or final
  performance.
- Current immediate work: build a reusable *local* extraction/build/trace
  pipeline around the pinned original portable TSVC source and existing
  standalone contracts. Select a 10–20 kernel screening set using prior
  full-TU cost/codegen evidence, preserve separate calibration/validation/
  held-out labels, and QEMU-check exact resulting ELFs before packaging. Keep
  the previous s114/s116 and s2102/s31111 failures separate; they are not
  prerequisites for progressing with other kernels. Only dispatch when a
  fresh platform receipt and exact guest admission pass.

### Checkpoint: s2102 measurement repeat gate and CHIA request algebra (2026-12-05)

- Exact provenance audit confirms original stock Rocket GCC, Saturn tune-only
  parent, and scalar-only s2102 executables are byte-identical under the
  matched compiler/source/flags: all SHA-256
  `3133b17cc9b60a78ad2eac61dacff0a6dfe945359bf9e2db33ca0f40f6c32e83`.
  The store-request0 candidate is the distinct ELF
  `f762919cc192a75a1e49bf94012404ed9b22054182123207ba1e1326eeddf91d`.
  Thus the previously reported pair is a valid immediate-parent comparison,
  and stock equivalence is established by exact binary identity rather than a
  separate redundant hardware execution.
- Read-only current manager check found no rsync/scp/FireMarshal/infrasetup/
  runworkload/QEMU process. The worker-2 duplicate cache copies were already
  removed and 10 GiB recovered. Previous formal receipts are now stale.
  Attempting preflight with the old isolated manager verifier showed that its
  source-status list predates the last s2102 pilot; worker 1 has one extra
  untracked descriptor only, `saturn-generic-c-4106e61a876b4a8b21dba40c`.
  Its exact stage plan, image receipt, run completion (return 0), oracle, and
  idle postflight are present in the preserved s2102 archive. Worker 2's
  current descriptor IDs are already covered by the canonical exact-ID list.
- The canonical source-status registry now retains only that completed s2102
  descriptor for source audit; a focused test accepts its exact descriptor/
  README pair and rejects a neighboring ID. This does not authorize stage
  reuse or retry. The adapter shipped in the manager's old temporary package
  is stale (SHA `3bdea16b…e24339a2` versus canonical `611fa136…0e42f6`), so it
  must not be treated as current. Next obtain a fresh preflight using the
  exact current checked-in verifier package in a new isolated `/tmp` directory;
  do not alter FireSim roots, accepted artifacts, or broad allowlists.
- Source-ground review of CHIA's shared scalar/vector request-demand proposal
  found an algebraic issue: GCC calculates `saving_per_viter = SIC * VF -
  VIC`. For the recorded s2102 trace, SIC=1, VF=8, VIC=8, hence savings are
  exactly zero. If the same per-element demand D=8 is subtracted from both
  alternatives, the residual is still 0 versus 0; cancellation alone cannot
  change the decision. A meaningful structural revision must identify a
  hardware-supported non-common residual (for example, request grouping or a
  distinct scalar/vector service rate) while retaining issue/entry overhead.
  The source-ground algebra and double-count guards are recorded in
  `hardware_review/characterization/s2102-store-request-pilot-20261205/shared-demand-algebra-audit.json`.
  No compiler patch or hardware claim follows from this audit.
- The bounded subagent-host diagnostic reproduced the same failure on trivial
  `pwd`: agents resolve a missing Code Mode host at
  `/home/eecs/trazzaque/.vscode-server/extensions/openai.chatgpt-26.51123.91003-linux-x64/bin/linux-x86_64/codex-code-mode-host`.
  A different installed version (`openai.chatgpt-26.1123.101703-linux-x64`)
  contains a host binary, so this is a versioned path mismatch, not proof the
  machine has no execution host. Do not symlink or alter the VS Code extension
  without a separately reviewed repair; continue directly with local work.
- Next hardware design: first establish target-cycle scale/completion checks
  for the exact s2102 code without making the repeat excessively long. Use
  fresh independent boots and reverse role order on the repeat, retain full
  matrix oracle/progress markers, and preserve raw samples. If the old manager
  path still requests protected image/base/trigger work or the guest fails
  before workload entry, stop that attempt and continue local CHIA/TSVC work.
  Do not promote store-request0 from the existing one-boot result alone.

### Checkpoint: s2102 scale-gate sample 000 stopped incomplete (2026-12-05)

- The exact parent/store-request0 scale bundle ran once on worker 1 under
  stage `tsvc-original-s2102-scale-v1-worker1-sample000-684c75f5` (image
  `f895ea59…ffedecb1`, plan SHA-256
  `8d2382dca415332a455bf9ed9dadf1c7f09e92dc66f72ae7ffb46d7e81b544e4`). The
  accepted AGFI/driver and base rootfs hashes remained unchanged; guarded image
- The accepted AGFI/driver and base rootfs hashes remained unchanged; guarded
  image construction and infrasetup completed successfully. The run was
  stopped through the existing hash-bound exact-driver cleanup after 22m18s:
  the guest UART had been quiet for 19m42s, the parent had reported all three
  scale-oracle passes, and no parent role-end or candidate role marker appeared.
  The cleanup archived UART, revalidated the exact driver PID/hash, and sent
  SIGTERM. Manager return code 0 means cleanup completed, not workload success.
- Parent UART markers report the full-array oracle passed at 25, 50 and 100
  sweeps, then `main-complete`; the progress stream was corrupted where an
  Oops interleaved it. No stdout result, detailed cycle rows, validated scale
  gate, candidate execution, collection, or clean workload shutdown exists.
  Therefore this is an incomplete attempt, not correctness-complete timing or
  a parent/candidate comparison.
- The guest UART contains an Oops at guest time 2.050s (`cause=instruction
  page fault`, process `cat`, return address in `perf_event_exit_task`), followed
  by “Fixing recursive fault but reboot is needed” and “scheduling while
  atomic.” The output relay in the old runner also uses `cat`, but evidence does
  not establish that this was that relay or that it caused the stall. Preserve
  the incident as a correlation, not a root-cause finding. Sanitized result:
  [`s2102-scale-sample000-stall-20261205.json`](hardware_review/tsvc-rvv-pilot/s2102-scale-sample000-stall-20261205.json).
- The verified private archive is `s2102-scale-sample000-stalled-20261205/evidence.tar.gz`
  on scratch (SHA-256 `b455cf28…ebcd12283`); UART SHA-256 is
  `6a4613e1…b7dd878`. Fresh read-only postflight passed idle with accepted
  image/driver/platform pins and 48,550,416,384 bytes free; receipt SHA-256
  `e4409a3d…1997f149`.
- The runner issue is fixed for future stages in commit `185adecfc`: original
  portable TSVC stderr now flows directly to inherited UART during execution,
  while stdout remains captured for parsing. This avoids the delayed `cat`
  relay and exposes live progress; the active image was not changed. All 98
  generic-C lane tests pass locally. Use only a fresh stage to evaluate this
  runner change; do not retry the consumed sample 000 image/stage.
- Next: work from the new runner and a fresh exact stage after reviewing the
  live-progress implementation. Preserve this attempt as incomplete and do not
  feed it cycle data to CHIA. Continue local TSVC screening and cost-model
  analysis while the next candidate is prepared; worker 1 is idle, but any new
  task requires fresh source-bound preflight and worker-1 image admission.

### Checkpoint: s2102 scale-gate sample 001 completed (2026-12-05)

- The new live-stderr runner completed one exact parent/store-request0 pair on
  worker 1 under image `f3f12c1f9e0628989e2b7723e7ffc9b9876061933f0a944b136cd671e72dd215`.
  Sample 000 remains a separate incomplete incident and was not retried. The
  sample-001 plan SHA is `6d5d48bd9fa801dd89158d3115d16320c4e99c4e8f97171ec259e258c5dc9219`;
  the s2102 bundle manifest SHA is
  `d787fe33df04555846467a974d2db4560b44cde8147faa16cd393416c1c48ebf`.
  The two exact ELF hashes are the manifest's parent
  `17b0b79c…cec89f0f` and store-request0
  `0508575a…f45dfa9`. The manifest identifies stock Rocket as binary-identical
  to parent under matched provenance; no separate stock role was run.
- Both roles emitted every live UART phase for 25/50/100 sweeps, passed each
  full 256x256 matrix oracle with checksum `acd96c78c2c8fb25` and zero
  mismatches, and shut down cleanly. The independent adapter validation passed;
  FireSim returned success and fresh postflight found worker 1 idle. Accepted
  AGFI, driver, bootbinary, base rootfs, source pins, and protected components
  remained unchanged. The infrasetup copy wrote about 19.9 GB but available
  worker space fell by about 2.2 GB and stabilized above 46 GB.
- Raw target `rdcycle` counts and per-run counter ratios:

  | Role | 25 sweeps | 50 sweeps | 100 sweeps | 50/25 | 100/50 | 100/25 |
  | --- | ---: | ---: | ---: | ---: | ---: | ---: |
  | Parent | 49,542,939 | 98,596,173 | 196,981,005 | 1.9901 | 1.9979 | 3.9760 |
  | Store-request0 | 9,674,053 | 18,955,939 | 37,822,662 | 1.9595 | 1.9953 | 3.9097 |

  All scale ratios pass the fixed 1.6–2.4 doubling and 3.2–4.8 quadrupling
  gate. Parent/candidate ratios are 5.121x, 5.201x, and 5.208x at 25/50/100
  sweeps (80.47%, 80.77%, and 80.80% fewer reported cycles for candidate).
  This is a strong, scale-gated single-boot exploratory contrast. The adapter
  deliberately leaves `timing_valid=false` and `performance_claim_allowed=false`:
  the wider `rdcycle` semantics audit is still open. Do not present it as a
  confirmed performance claim or translate cycle ratios to GCC cost units.
- The two earlier parent-first/reverse-order s2102 pilots used different ELF
  hashes and compiler provenance; do not pool them as exact binary repeats.
  The next decisive repeat is a new reverse-order stage using these exact two
  ELF hashes, preferably on worker 2 after its own source-bound preflight. Keep
  stock represented by the verified parent alias. Preserve direct-strided
  loads and indexed memory as negative controls; do not generalize request=0
  globally from this one kernel.
- The sample-001 runner's stderr is inherited to UART. Unlike sample 000's
  older delayed `cat` relay, all application markers appeared live. This
  successful boot does not prove the earlier `cat`-process Oops was causal or
  explain platform reliability. The failed `scp`/SFTP attempt did not modify
  manager evidence; a verified 1.10 MB raw archive was transferred by the
  existing SSH-stream method to private scratch. Archive SHA-256 is
  `12adf673fac8ddfb3595e8e66a122850f9bfb507de0dad961753a0e2c8889a4b`; UART
  SHA-256 is `614ecf30…15230db8`; manager log SHA-256 is
  `2f78a238…fcdfadff`. Sanitized result:
  [`s2102-scale-sample001-20261205.json`](hardware_review/tsvc-rvv-pilot/s2102-scale-sample001-20261205.json).
- Two requested local review agents could not access the code host (`codex-code-mode-host`
  missing) and made no changes. Main-agent shell access and the reviewed
  manager path remain available. Retry delegation only after checking host
  availability; continue local CHIA proposal work meanwhile.

### Checkpoint: exact-ELF reverse-order repeat prepared (2026-12-05)

- Added fixed workload contract `tsvc-original-s2102-scale-reverse-v1` to run
  the same parent and store-request0 ELFs from scale sample001 in reverse
  order. Parent SHA-256 remains
  `17b0b79cceb75176dab0bc98d2e745a30237495fb7e0354b811227c0cec89f0f`; the
  store-request0 SHA-256 remains
  `0508575aabb436c36acc968b27fc1d97ed016d1d1651fdbfe2c7cb8f2f45dfa9`.
  Stock Rocket remains a binary-identical alias of parent; this does not add a
  separate stock execution.
- Reverse bundle manifest SHA-256 is
  `4bccd870ce27429594629a3f4043d93122f8aaf5659462a5749a0010ad32e87e`.
  Bundle intake verified the exact two ELF members and no extras. The bundle
  reuses already QEMU-validated ELF binaries; no compiler rebuild occurred.
- Added exact source-status retention for the earlier completed s2102
  worker2 sample003 descriptor `saturn-generic-c-cf3ebfc39727e1b7ccfa30a5`.
  This permits only its descriptor/README in pinned source checks and does not
  permit stage reuse or execution.
- Focused validation: all 102 generic-C adapter tests pass; `git diff --check`
  passes. No descriptor was installed and no hardware task/image operation
  occurred in this preparation step.
- Next: commit/push this contract, obtain new worker preflight receipts, then
  stage the reverse-order contract as a fresh unique sample. Prefer a worker
  with sufficient free space and exact source admission. Do not modify or
  reuse sample001. Preserve the fixed scale gate, full-array oracle, accepted
  platform pins and single-attempt execution guard. Compare sample001 and the
  reverse sample as independent exploratory boots; keep the existing
  `timing_valid=false` qualification until the broader cycle-semantics audit
  is closed.

### Checkpoint: reverse-order s2102 repeat rejected on correctness (2026-12-05)

- The exact reverse-order stage ran once on worker 2 with the same parent and
  store-request0 ELF hashes and accepted AGFI as scale sample001. The worker
  completed the FireSim task and powered down cleanly; fresh postflight passed
  idle with the accepted AGFI and 15.09 GB free. No compiler, base image,
  trigger, driver, or FPGA rebuild occurred.
- The store-request0 process exited 139. Its 25- and 50-sweep full-matrix
  oracles passed. At 100 sweeps the guest emitted `kernel-start`, then the
  malformed marker `scale--686093816-kernel-complete`; the expected oracle did
  not run. The guest reported SIGSEGV/SEGV_MAPERR, cause 13 (load page fault),
  EPC `0x10430`, bad address `0x202000`; the exact ELF decodes EPC as
  `lw t1,0(a0)` in the scalar full-array check. This is evidence of an invalid
  read after the candidate kernel call, not proof that the vector store itself
  caused the corruption.
- The parent role ran afterward and passed all three full-array oracles. Its
  cycles were 49,439,445 / 98,565,072 / 197,023,219 for 25 / 50 / 100 sweeps;
  the scale gate passed. These parent-only cycles are not a paired result.
  Candidate stdout was empty because it remained buffered when the process
  faulted; candidate cycle rows are unavailable and rejected. The top-level
  FireSim `*** PASSED ***` and return code 0 describe simulation completion,
  not workload correctness. The adapter correctly rejects both the missing
  progress sequence and nonzero guest status.
- The exact candidate ELF passed its 100-sweep oracle on the prior worker-1
  boot, while it failed here. This is inconsistent across observed runs; it
  does not establish whether worker, image, process layout, ordering, or a
  transient hardware condition explains the difference. Do not promote the
  store-request0 coefficient or claim a speedup. Preserve the earlier valid
  exploratory sample separately from this correctness failure.
- Raw UART, result files, run log, and stage receipts were copied to private
  scratch and verified. The evidence archive is
  `scratch:s2102-scale-reverse-sample001-20261205/evidence.tar.gz`, SHA-256
  `09f1ae703678d3675b7d6a848967c880eaf2a288f6e4fbb875da6e4c6f689ed1`; raw
  UART SHA-256 is
  `fc2cf7d3e01d68ef9b626efd135efe863ea67caa735e10515fd40ba3a4253e2f`.
  Sanitized record:
  [`s2102-scale-reverse-sample001-20261205.json`](hardware_review/characterization/s2102-reverse-chia-followup-20261205/s2102-scale-reverse-sample001-20261205.json).
- Next: preserve the failure as a correctness gate, independently review the
  main/checksum pointer state and exact candidate assembly, then continue CHIA
  with this failed outcome included. Keep the next hardware diagnostic narrow:
  distinguish a 100-sweep-only failure from state accumulated by the preceding
  25/50 cases before considering another performance comparison. Do not use
  the current parent-only cycle rows as candidate feedback.

### Checkpoint: CHIA follow-up and worker-1 admission diagnosis (2026-12-05)

- CHIA was rerun with a hash-bound packet containing the reverse-order
  correctness failure, the earlier exact-binary passing sample, the previous
  common-request proposal, and the local algebra audit. CHIA correctly
  rejected coefficient tuning from the invalid pair and proposed a bounded
  candidate-first **correctness** check on worker 1. Independent review accepts
  that diagnostic only; one added cell will not isolate order, worker, image,
  or intermittent effects. Proposal and review are preserved under
  [`s2102-reverse-chia-followup-20261205`](hardware_review/characterization/s2102-reverse-chia-followup-20261205/).
- The worker-1 formal preflight initially failed only because the exact
  descriptor/README for its already completed s2102 scale sample001 was
  missing from retention-only source checks. Pinned source revisions all
  matched. Its plan, image receipt, descriptor receipt, and successful
  full-array result bind that ID to the old consumed stage. Added only that
  exact ID to the retention set, with a negative neighbor test; all 103
  generic-C adapter tests pass. The old stage remains consumed and this change
  does not authorize reuse.
- A new strict worker-1 preflight using an isolated verifier package with that
  exact source-status update passed at 21:27 UTC; worker 1 was idle, accepted
  AGFI/driver matched, and free space was 46.36 GB. Worker 2's fresh
  postflight remains idle with 15.09 GB. Neither worker has a new reservation.
- Next: checkpoint the retention-only change, then prepare a fresh reverse
  contract stage on worker 1 (candidate first) for the bounded correctness
  discriminator CHIA proposed. Use only the same two manifest-bound ELFs and
  fresh preflight. Preserve all stdout/UART/oracle records, and do not claim
  timing or retry if candidate correctness fails. After this diagnostic,
  continue independent TSVC and cost-model work; the s2102 coefficient remains
  unpromoted pending repeatable correctness and held-out evidence.



### Checkpoint: s2102 candidate-first sample002 passes correctness (2026-12-05)

- The exact parent/store-request0 pair was run on worker 1 in candidate-first
  order on a fresh stage/image. No accepted FPGA, driver, bootbinary, base
  rootfs, compiler, or trigger artifact was rebuilt. Both roles completed the
  25/50/100-sweep full-array oracle with zero mismatches and identical
  FNV-1a `acd96c78c2c8fb25`; both passed the 1x/2x/4x cycle-scale gate and
  exited cleanly. Worker-1 postflight passed idle with the accepted AGFI.
- Reported target cycles were store-request0 `9,619,309 / 18,959,374 /
  38,056,130` and parent `49,432,737 / 98,615,645 / 196,965,002` for 25/50/100
  sweeps. Ratios are consistent within this boot (parent/store-request0
  `5.139x / 5.201x / 5.176x`), but the adapter still marks cycle semantics
  unverified, `timing_valid=false`, and performance claims disallowed. These are
  exploratory workload-counter observations only.
- This exact candidate previously failed its 100-sweep post-kernel scalar
  oracle on worker 2 (sample001), but now passed candidate-first on worker 1.
  Candidate-first ordering does not consistently reproduce the failure. Worker,
  rootfs/image, address layout, and intermittent effects remain confounded;
  no cause is established. The failure stays preserved and prevents promoting
  store-request0 as a general coefficient. The parent is the matched
  stock-binary alias; no separate stock execution is claimed.
- Sanitized record: [`s2102-scale-reverse-sample002-20261205.json`](hardware_review/characterization/s2102-reverse-chia-followup-20261205/s2102-scale-reverse-sample002-20261205.json). Private evidence archive SHA-256
  `169b7f54faf5802be127bcea531d2d4876d2545527609c370d35c29356673c8b`; raw
  UART SHA-256 `d35858b9323f8848ecdb52cde45a9418ddfa54e02fe4788a5b782734cca2937d`.
- Next: give this result and the prior failure to CHIA for a substantive,
  falsifiable next cost-model proposal; do not merely repeat the same two-role
  comparison. In parallel, continue local TSVC candidate screening and resolve
  worker 2's source-status admission mismatch read-only.

### Checkpoint: CHIA revises s2102 hypothesis; worker status refreshed by direct probe (2026-12-05)

- CHIA received a hash-bound packet with both worker1 successes, the worker2
  sample001 correctness failure, the shared-demand algebra, and its prior
  correctness-only recommendation. It shifted from an order-trigger hypothesis
  to a scoped exact-zero-savings tie proposal. Proposal
  [`saturn-proposal-20261205t215417z-a3477b92.json`](hardware_review/characterization/s2102-reverse-chia-followup-20261205/saturn-proposal-20261205t215417z-a3477b92.json)
  and review are preserved in the same directory. The source code confirms the
  zero-savings rejection at `tree-vect-loop.cc:5109-5124`; however, equality is
  not evidence that vectorization is faster, and the only striking cycle data
  remain uncertified. Defer implementation and target testing pending a
  multi-kernel exact-tie screen, precise loop classification, correctness, and
  counter-boundary validation.
- Worker1 and worker2 were both directly inspected at 21:57 UTC: no FireSim
  screen session, both disks available, worker1 idle with 44.17 GB free and
  worker2 idle with 15.09 GB free. The most recent formal worker2 preflight
  receipt is expired, so neither live SSH check is new dispatch admission.
  Worker2 still needs a fresh formal source-bound preflight before use.
- The completed sample002 install introduced exactly one descriptor/README
  pair in worker1's pinned FireSim source root, ID
  `saturn-generic-c-eab6dae9d944f343c6645690`. Added only that exact consumed
  ID to generic source-status retention and a nearby-ID rejection test; this
  authorizes source audit only, not stage reuse.
- A subagent read-only TSVC matrix review was attempted but its code-mode host
  is still unavailable; no worktree or hardware changes resulted. Continue
  local screening in the primary session and use only focused agents if the
  execution host returns.

### Checkpoint: direct-strided request-cost sensitivity reproduced across boots (2026-12-05)

- The fixed `direct-strided-generalization-v1` bundle completed once on worker 2
  (sample 002), using the exact same four ELF hashes, manifest, inputs, nine
  kernels, per-kernel five-trial protocol, and accepted Saturn platform as
  worker 1 sample 001. Strict local `validate_execution` passed: all four roles
  produced 45 ordered rows, all correctness prefixes and role/oracle checks
  passed, the target probe matched, UART showed clean shutdown, and the worker
  postflight was idle. No compiler, base, trigger, bootbinary, driver, or FPGA
  image was rebuilt. The new rootfs SHA-256 is
  `33d00384ddfaac7f90556fe109253b71f43abc08fe7eb2bc88c50852879b8a71`; image
  ID is `6bf9d97d673056d06b83cc77a50fbb685df73e1a0cd7199e58742c5778d2849f`;
  manager task ID is `66UFFZ5ZGJS6SW31`.
- This second independent boot reproduced all nine request2/parent median raw
  cycles-per-call ratios to within 0.1 percentage point of sample 001. Request2
  compiles all nine tested kernels to scalar code while stock and parent
  vectorize all nine. At N=8, request2/scalar code is about 0.33–0.41x the
  parent cycles; at N=16 it is about 0.35–0.41x. At N=32 it is 1.17–1.19x
  for the one-load kernels and 1.44x for the two-load kernel. Thus the
  coefficient change exposes a real, trip-count-dependent vectorization
  boundary: its short-trip scalar decisions win in these samples, while the
  longer-trip vector parent wins. This is more useful than a blanket
  “vectorization is better” conclusion, but it remains a hot-cache synthetic
  family and does not justify a global request coefficient.
- Timing remains exploratory: the protocol has no 1x/2x/4x scale gate and the
  project's cycle-counter ordering/semantics audit remains open. Raw cycles are
  primary; control subtraction is reported only diagnostically. Do not claim
  certified performance or application speedup. Preserve all 180 result rows
  and UART/manager receipts in private archive
  `/scratch/trazzaque/Corey/direct-strided-generalization-v1-worker2-sample002-20261205/evidence.checked.tar.gz`
  (SHA-256 `e76eac96ea8078c2637656ce8fca24faea050cf03c96740afd0fc7d3f45e767a`);
  UART SHA-256 is `e61c2646c69bf0317420846dbe83ba1e1e532eebaa93a9b71034ef8802d77329`.
  Sanitized per-trial rows and both-boot comparisons are in
  [`direct-strided-generalization-v1-worker2-sample002-20261205.json`](hardware_review/characterization/direct-strided-generalization-v1-worker2-sample002-20261205.json).
- A fresh manager preflight attempt using its older canonical verifier stopped
  at source-status validation: the shared FireSim checkout contains multiple
  exact generated descriptor/README pairs, including the newly completed
  sample, that are not all represented in that verifier snapshot. Passing only
  the current exact stage ID did not resolve the stale snapshot. No source,
  worker, image, or task state was changed by these attempts. Do not widen its
  allowlist or reuse the consumed stage. Any next dispatch must first use the
  reviewed isolated verifier built from the current canonical source and admit
  only individually identity-bound generated descriptor IDs; then obtain fresh
  per-worker preflights. The latest successful postflight for worker 2 was at
  22:32 UTC, idle with the accepted AGFI/driver and 12.90 GB free; worker 1 was
  not freshly admitted in this check.
- CHIA follow-up should receive this repeated boundary plus the exact GCC
  trace (`request cost 1 -> 2` adds 16 or 24 body units and changes all nine
  decisions from vector to scalar). Require a substantive proposal that
  explains the N=32 regression and preserves separate load/store request
  semantics and negative controls; reject global tuning from this one family.
  Next experiments should test held-out trip counts/strides and at least one
  distinct memory mechanism, with a counter-scale/completion gate before
  performance interpretation. Keep kernel-panic/TraceRV work parallel.


### Checkpoint: s2102 repeated pair and live preflight (2026-12-05)

- Reconciled the exact store-request0/parent pair across three executions:
  worker1 parent-first sample001 and candidate-first sample002 both passed
  full-array oracles at 25/50/100 sweeps and the 1x/2x/4x cycle-scale gate;
  worker2 sample001 failed the candidate's 100-sweep post-kernel scalar
  oracle. The two successful ratios are 5.12x/5.20x/5.21x and
  5.14x/5.20x/5.18x. All runs bind the same parent/candidate ELF hashes.
  Parent is the manifest-bound stock-Rocket alias, not a separately run stock
  role. Cycle semantics remain unverified, `timing_valid=false`, and the
  worker2 correctness failure remains unresolved. This is exploratory
  evidence, not a promoted cost or performance claim.
- Added the machine-readable rollup
  [`s2102-store-request0-two-boot-summary-20261205.json`](hardware_review/characterization/s2102-store-request0-two-boot-summary-20261205.json),
  corrected the candidate limitations, and appended the current status to the
  technical plan. Private archives and UART remain on scratch, bound by the
  per-sample hashes.
- Reviewed CHIA's latest exact-zero-savings proposal at
  [`proposal-review-sample002.md`](hardware_review/characterization/s2102-reverse-chia-followup-20261205/proposal-review-sample002.md).
  The equality test is reachable (`1*8-8=0`), but equal predicted body cost
  does not predict a runtime winner, and the proposed single-store scope still
  needs a compiler-reachable classifier and control screen. Defer code changes
  until direct-store ties/non-ties, strided-load, indexed, and ordinary
  controls establish narrow reach and correctness.
- The separate direct-strided request=2 screen reproduced its nine
  request2/parent boundaries across two boots/workers within 0.1 percentage
  point: scalar wins in the recorded samples at N8/N16, vector parent at N32.
  Keep this as mechanism-specific exploratory evidence; it does not justify a
  global request multiplier. CHIA's entry=16 suggestion is a follow-up to an
  already measured stride-176 N24/32/48 candidate, not a new discovery.
- Preserved CHIA's latest numeric entry=16 proposal and a source/evidence
  review at
  [`chia-direct-strided-entry-feedback-review-20261205.md`](hardware_review/characterization/chia-direct-strided-entry-feedback-review-20261205.md).
  The proposal reflects the new two-boot request evidence, but entry=16 was
  already evaluated on two workers in a fixed role order. Its useful next
  experiment is an exact-ELF reversed-order repeat only after the counter
  boundary audit; no GCC rebuild or coefficient change is justified yet.
- Fresh read-only preflights at 22:58 UTC passed both worker locks with no
  reservation held: worker1 idle with 44.17 GB free; worker2 idle with 12.90 GB
  free. Both reported the accepted AGFI, driver and SDK. Their 300-second
  receipts are for status only and expire; any later dispatch needs fresh
  admission. The sanitized receipt snapshot is
  [`worker-readonly-preflight-20261205t2258z.json`](hardware_review/characterization/worker-readonly-preflight-20261205t2258z.json).
- No hardware task was launched in this checkpoint. The old verifier CLI
  attempt failed before preflight due to an unrelated module import; direct
  invocation of the current isolated `platform.preflight()` then passed both
  workers. Keep that focused call for read-only status, but retain normal
  identity-bound stage and dispatch guards.
- Source inspection found a crucial local negative control for CHIA's tie
  rule: saved s114 request=3/issue=4 reaches the same exact `32/4 == VF8`
  threshold, but its noncontiguous operation is a direct-strided load and its
  stores are contiguous. A global equality-policy change would affect s114;
  a truly store-specific mechanism must not. The decision consumer only sees
  aggregate costs, so the implementation would need explicit cost-kind
  metadata/query to scope the exception. The review records the inspected
  source hashes and warns that this external source snapshot is not yet
  cryptographically tied to the reported `cc1`.
- Next: finish the local tie screen with exact store/non-store record counts,
  non-ties, indexed and ordinary controls; reject the proposal if a precise
  compiler-side predicate cannot be implemented without broad behavior
  changes. Independently choose a distinct bounded correctness-ready
  candidate whose code differs under a validated model. Keep the
  cycle-semantics review active and continue hardware-backed CHIA work without
  waiting for the panic/TraceRV track.

### Checkpoint: N=24 direct-strided request pilot exposed a scale-gate failure (2026-12-06)

- Built and staged the fixed N=24 parent/request2/scalar bundle using the
  existing locked-rootfs overlay path. The accepted bootbinary, base rootfs,
  driver, SDK, and AGFI identities were unchanged. Stage/image ID is
  `2894bff0fda822e803ffb330c9dd7433843eac12ea68d64ccbaf97dd7eca8db7`;
  plan hash is `e648574accb6638e0c84fd6c45e59d98d7ad4f6c6511520df7c332c5cb39bbbc`.
- The worker2 image verification and descriptor binding passed; fresh
  source-bound preflights passed immediately before infrasetup and runworkload.
  Infrasetup completed with the accepted AGFI. The guest reached S99run, ran
  all three roles, passed all full-array correctness checks, and shut down
  cleanly after 4,212,011,267 whole-boot cycles. Postflight reported worker2
  idle.
- **No parent-vs-request2 performance comparison is admitted.** The parent
  scale gate failed on `stride64-one-n24` (ratios 1.4614 and 2.9021 at 2x/4x),
  so the contract suppressed all parent timings. The other three parent
  scale checks passed but were not timed. Request2 and scalar passed all four
  gates and produced five trials per kernel; their medians are nearly
  identical, but one request2 `stride512-two` sample is a large retained
  outlier (1142.961 raw cycles/call versus a 737.680 median). Do not interpret
  that as a cost-model win or a reliable request2/scalar difference.
- The failure cause is unknown. A first-measurement fixed cost is a plausible
  hypothesis only. The next harness version should warm each kernel before
  scaling and apply scale admission independently per kernel, preserving
  valid rows for kernels that pass while suppressing only a failed kernel.
  Keep the failed sample and exact ratios as evidence; do not relax thresholds.
- Sanitized per-trial results and limitations are in
  [`direct-strided-request-n24-sample000-20261206.md`](hardware_review/characterization/direct-strided-request-n24-sample000-20261206.md)
  and its JSON companion. Raw UART, FireSim output, and manager receipts remain
  private under `/scratch/trazzaque/Corey/direct-strided-request-n24-worker2-sample000-20261206/`
  with verified archive SHA-256
  `1890f24ebc7a19e4b38b95e040540b5b160eb32eb5704422daddab0360573e24`.
- This is a measurement-method diagnostic, not completed cost-model
  validation. Next continue with a corrected per-kernel gate and an independent
  role-order sample, while separately progressing the shared scalar/vector
  memory-demand proposal and TSVC candidate coverage. Refresh worker admission
  before any new task; the run has already passed idle postflight.

### Checkpoint: N=12 DIV/REM pilot blocked by identical early-boot panic (2026-12-06)

- Completed the pre-authorized, order-balanced N=12 DIV/REM element-cost pilot:
  worker 1 ran parent-first (sample 001), worker 2 candidate-first (sample
  002). Both images used the accepted AGFI, driver, and bootbinary; the two
  frozen ELF hashes and workload manifest are recorded in
  [`divrem-element3-n12-boot-outcome-20261206.json`](hardware_review/characterization/divrem-element3-n12-boot-outcome-20261206.json).
- **Neither guest reached the benchmark.** Both panicked in Linux `S10mdev`
  at 1.033294 s with the same EPC, trap word, saved `a4`, and byte-identical
  UART after normalizing the outer FireSim start banner. The S99run dispatch
  marker is absent, so there is no correctness result or DIV/REM target-cycle
  data. The manager's FireSim completion return code 0 is not a guest pass.
- Read-only extraction showed identical `/etc/inittab`, `rcS`, `S10mdev`,
  `S99run`, BusyBox, and `/firemarshal.sh` in the distinct rootfs images. Only
  expected run-role order and stage identity files differed, and execution
  failed before either could run. This weakens worker-specific and workload
  payload explanations for these attempts; it does not identify an RTL cause
  or explain earlier successful boots.
- Both workers passed fresh postflight after the exact fatal-driver cleanup:
  worker 1 idle with 39.81 GB free; worker 2 idle with 6.35 GB free. Accepted
  hardware artifacts remain unchanged. Raw UART and manager receipts remain
  private and hash-bound; no new task is active.
- The element-cost coefficient remains unvalidated on target. Do not update
  it or infer a performance effect from this failed pilot. Continue local
  TSVC/GCC screening and CHIA analysis using prior valid measurements, while
  keeping boot reliability as a parallel investigation. Any next hardware
  attempt needs a concrete discriminator or a known-good guest path, not a
  duplicate N=12 run.

### Recovery checkpoint: scalar-IV boundary evidence and exact worker admission (2026-12-06)

- Recovered the uncommitted loop-control ablation after commit `30384388b`.
  The default-off scalar-IV / scalar-backedge / vector-backedge parameters are
  confined to the scratch experimental GCC build; the accepted compiler and
  hardware artifacts were not changed. GCC source identity is now bound to
  archive `1b306039ac49f8ad91ca71d3de3150a3c9fa792a` (SHA-256
  `b45e06e7…eda96ad`) and the exact 13-file source-tree delta in
  `hardware_review/characterization/chia-loop-control-balanced-20261206/gcc-source-provenance-round19.json`.
  A previous `base_source_revision=5b023ff…` label in the local report refers
  to the enclosing CHIA checkout, not GCC; the new provenance record corrects
  that without rewriting the historical reports.
- The N=8–256 screen places the extracted s2102 codegen transition between
  N=16 and N=17. At N=17–256, scalar-IV-only emits `vsse32.v`; N=8 and 16
  remain scalar. The separate synthetic padded-array grid shows the same
  trip-count decision across its finite pitch set. Full-array QEMU checks pass
  for 45 baseline/IV/balanced trip-count executions and 17 scalar-IV pitch
  executions; QEMU cycles are discarded. These are local correctness and
  codegen findings, not Saturn measurements.
- A direct cost-consumer audit for N=23 finds the relevant source IV update
  has `relevant-use=1`, `scalar-record=0`; scalar iteration cost is 1 without
  the adjustment and 2 with it, while vector-body cost remains 9. The
  scalar-only assembly has a store, a 92-byte address increment, and a
  backedge. This supports a narrowly scoped omitted-scalar-control accounting
  hypothesis, but does not equate GCC cost units with target cycles or show
  the vector code is faster. See
  `hardware_review/characterization/chia-loop-control-balanced-20261206/loop-control-cost-audit-round19.json`.
- CHIA round 19 proposed the scalar-IV-only correction. Review corrected its
  mechanism label (it is loop control, not integer arithmetic). Round 20
  incorporated the exact source provenance, trip/pitch boundary, QEMU
  correctness, and the `scalar-record=0` audit; it conditionally supports a
  default-off target pilot and requires falsification if the scalar update is
  already represented. The two proposals and reviews remain distinct records
  under the same characterization directory. Round 20 is a proposal
  refinement, not a target-performance iteration.
- The stale worker-1 source-status failure was one exact unrecognized generic
  descriptor: `saturn-generic-c-e9e912623834046ec4f0f6d2`, bound to consumed
  DIV/REM element3 N=12 worker1 sample001, which panicked before benchmark
  entry. Added only that ID to the exact retention list, with a unit check
  that accepts its descriptor/README and rejects a neighboring ID. A private
  current verifier copy passed fresh, read-only formal preflight on both
  workers at 11:28 UTC. Worker 1 had 39.81 GB free; worker 2 had 6.34 GB free.
  Receipt hashes and sanitized status are in
  `hardware_review/characterization/worker-readonly-preflight-20261206.json`;
  full receipts remain under private scratch. Both workers were idle. No stage,
  image, reservation, or task was created.
- Independent reviewers could not start their execution host because
  `codex-code-mode-host` is absent; they made no file or worker changes. One
  reasoning review confirmed the scalar-IV term must not be promoted until
  the ordinary scalar record and emitted loop are reconciled. Continue direct
  local analysis while this delegation path is unavailable.
- A matched N=23 tune-only control was compiled from the existing GCC build
  with candidate parameters disabled. `-mtune=rocket` and
  `-mtune=saturn-refv256d128` produced byte-identical kernel objects and
  complete ELF files (`fd8fe175…315b` and `8820536d…f85b`). This establishes
  that the reported N=23 baseline code is a tune/codegen alias under this
  patched compiler build; it is not an unmodified stock-GCC source build and
  provides no hardware timing. See
  `hardware_review/characterization/chia-loop-control-balanced-20261206/rocket-tune-control-n23.json`.
- Next: commit/push this local checkpoint, preserve the tune-alias control
  without relabeling it as an unmodified stock build, then prepare one
  **fresh** fixed generic-C contract for the N=23/24 scalar-IV comparison.
  Use the worker-1 lock after new preflight and the exact current verifier;
  do not reuse the consumed DIV/REM stage or change accepted hardware files.
  Require full-array oracle, scale/completion gate, valid target counter rows,
  clean shutdown, and idle postflight. In parallel, screen a distinct
  arithmetic or reduction TSVC boundary; do not make loop control the only
  active model direction.

### Follow-up checkpoint: valid fresh admission and tune-alias control (2026-12-06 11:42 UTC)

- The CHIA round20 evidence manifest was checked against all eight referenced
  file hashes. Its proposal SHA binds to the round20 coordinator review; the
  exact N=23 tune-control object and ELF hashes were independently confirmed.
  The source-status unit change was directly exercised: the exact consumed
  DIV/REM descriptor is retained and the adjacent fabricated ID is rejected.
  The full generic-C adapter suite passes **114 tests**.
- Worker1 and worker2 both passed fresh formal read-only preflight against the
  exact current isolated verifier after checkpoint `10376ab04`. Both were idle
  with the accepted AGFI/driver/shell/SDK. Worker1 had 39.81 GB free; worker2
  had 6.34 GB free. The valid receipt hashes and source/lock hashes are in
  [`11:41 worker preflight`](hardware_review/characterization/worker-readonly-preflight-20261206t1141z.json);
  private raw JSON is under scratch. Receipts expire after 300 seconds. No
  stage, image, reservation or workload was created.
- The exact tune-only N=23 control found Rocket and Saturn tune settings
  byte-identical for both kernel object and complete ELF in this already
  patched compiler build with candidate parameters disabled. It is an alias
  check, not a stock-source GCC comparison or performance result. Therefore
  avoid redundant target runs of the tune-only baseline; retain the scalar-IV
  candidate as the meaningful codegen treatment.
- The shared manager emits `Agent pid ...` before noninteractive SSH output,
  which breaks `scp`/`sftp` subsystem transfers. Raw receipts were recovered
  through a narrowly filtered base64-over-SSH read, parsed as JSON, and
  SHA-256 checked. A first separate receipt serialization had a literal
  backslash-n; it is superseded and not used. There were no changes to manager
  source, platform locks, worker state, images or tasks.
- Independent agent reviews could not run because the configured
  `codex-code-mode-host` executable is unavailable. Their failed shell attempts
  made no changes. Continue local research without repeatedly retrying that
  host.
- Next: prepare a new exact fixed generic-C contract for matched N=23/24
  parent/scalar-IV/scalar correctness and target-cycle checks; do not reuse a
  consumed stage. Use worker1 first because worker2 has only 6.34 GB free.
  Stage-local setup must reuse the reviewed accepted-base overlay path and
  demonstrate a no-op trigger/base action before construction. A run still
  needs full-array correctness, 1x/2x/4x scaling, completed-work readback,
  fresh preflight, valid rows, clean shutdown and idle postflight. Continue
  independent arithmetic/reduction/TSVC local screening and CHIA proposal
  refinement while this contract is prepared.

### Checkpoint: s2102 scalar-IV boundary build and stock-control correction (2026-12-06)

- Built a fresh fixed s2102 experiment at N=23 and N=24 with three distinct
  roles per length: the separately installed GCC reference, Saturn parent, and
  scalar-IV candidate. The scalar-only profile is exactly ELF-identical to the
  parent at each length and is retained as an alias rather than a duplicate
  run. The candidate-only source switch remains default-off.
- A build audit found the first scratch attempt passed the experimental GCC
  `-B` prefix to the separate stock driver. GCC consequently selected the
  patched build's `cc1`; those first stock ELF outputs are superseded and are
  excluded. The corrected build omits that prefix for stock and its
  `-###` invocation resolves the separately installed stock `cc1`. The exact
  corrected driver and compiler hashes are recorded in the fixed manifest.
- Under the corrected build, stock and parent select scalar code at both
  trip counts; scalar-IV emits direct-strided `vsse32.v` at both. The
  vector-store configuration is VTYPE e8,mf4, EEW32/EMUL m1, stride 92 bytes
  at N=23 and 96 at N=24, AVL at most 8. This is a meaningful profitability
  decision difference, not just a numerical parameter sweep.
- All six distinct role ELFs passed QEMU user-mode full-array identity checks
  at the three runtime scales. QEMU cycles were ignored. The exact bundle
  passes local manifest, source, and static ELF intake validation. The
  candidate is still not target-validated: no manager intake, fresh preflight,
  stage, image, or hardware task has been run for it.
- The prior worker preflight receipts expired and are not reused. Worker 1 was
  previously idle with adequate free space; worker 2 was idle but had only
  6.34 GB free. Refresh worker admission after the candidate checkpoint is
  pushed, use worker 1 first, and stop if the protected-base/no-op build gates
  or fresh source-bound preflight fail.
- Source provenance and hashes are in
  [`s2102 scalar-IV boundary checkpoint`](hardware_review/characterization/s2102-scalar-iv-boundary-20261206.json);
  the fixed bundle contract and locally verified ELF hashes are in
  [`s2102 scalar-IV boundary manifest`](microbench/generic_c_lane_v1/tsvc-original-s2102-scalar-iv-boundary-v1.json).
  Private outputs remain under scratch. Do not reuse the superseded first
  scratch stock outputs or any consumed s2102 stage.
- Independent subagent shells remain unavailable because
  `codex-code-mode-host` is missing. Existing completed reviews remain
  recorded; no new agent work was performed this checkpoint.

### Follow-up checkpoint: s2102 scalar-IV boundary pilot completed (2026-12-06)

- The fresh worker1 sample `s2102-scalar-iv-boundary-worker1-sample001-20261206T1208Z`
  passed guarded infrasetup and runworkload on the accepted AGFI/driver. The
  guest entered Linux, ran all six independent N=23/N=24 stock, Saturn-parent,
  and scalar-IV executables, emitted explicit init/kernel/oracle progress
  markers at 100/200/400 sweeps, passed every full-array FNV/identity check,
  and shut down with `*** PASSED ***` plus power-down. Adapter validation passed;
  worker1 postflight reported idle. This is one boot, not a performance claim.
- All six target `rdcycle` scale gates passed. Workload cycles by sweep are
  recorded in [`s2102 scalar-IV worker1 pilot`](hardware_review/characterization/s2102-scalar-iv-boundary-worker1-sample001-20261206.json).
  The VLA change emits `vsse32.v` at both trip counts while stock and parent
  scalarize, but the candidate was slower than both controls in each N/scale
  row of this boot: candidate/parent ranged 1.113–1.367x at N=23 and
  1.206–1.478x at N=24. Candidate/stock ranged 1.216–1.367x at N=23 and
  1.276–1.473x at N=24. N=23/N=24 were run in fixed order and the run was not
  repeated; keep this as exploratory evidence and do not retain the candidate
  globally on this result.
- During offline validation, the existing aggregator incorrectly demanded
  equal full-array hashes across all six roles. This contract intentionally
  has separate expected outputs for N=23 and N=24. Validation now compares
  the three roles within each N and preserves separate `s2102-N23` and
  `s2102-N24` groups. The focused case and all **116 generic-C lane tests**
  pass. The fixed per-role oracle checks remain unchanged.
- The infrasetup copied the manager's existing FireSim staging directory; worker1
  free space remained about 37.62 GB before/after, so this was not a storage
  failure. One initial shell wrapper failed before adapter invocation because
  FireSim's environment script requires its root as cwd; no task marker or
  worker change resulted. The corrected invocation set cwd to the pinned root.
- Raw UART, manager receipts/logs, and guest outputs are private under the
  scratch evidence bundle `s2102-scalar-iv-boundary-manager-artifacts/sample001-20261206`;
  archive SHA-256 is `9aa657595c84a1d4c5587abbc225006140d85e3e17da7481420899f58a33bd87`.
  The pushed JSON contains sanitized results and hashes only.
- Next: prepare an independent boot with reversed order inside N (or a fresh
  worker) before deciding whether the scalar-IV boundary treatment is
  consistently unprofitable. Then return to CHIA's other mechanisms and the
  portable-TSVC matrix; worker2 remains subject to its own fresh admission and
  storage check before use. Do not treat counter scaling alone as cycle
  semantics validation.

### CHIA round13 cross-mechanism proposal review (2026-12-06)

- Bound eight current evidence artifacts in
  `hardware_review/characterization/chia-cross-mechanism-feedback-round13-20261206.json`
  (manifest SHA-256 `b3aada6f392f783de39fa2e57421bd11a7fca2d10a32cbac46ddeb2b006232ba`).
  The packet includes the portable-TSVC stock/Saturn compiler screen, DIV/REM
  and reduction target records, the s2102 GCC algebra audit, s31111 reach
  results, and prior duplicate/codegen-negative proposal reviews.
- CHIA (`gpt-6-sol`, high reasoning) proposed a Saturn-only known-trip
  reduction guard that rejects reduction loops with trip count at most 8 when
  the modeled threshold equals 8. The exact request and validated proposal are
  retained at
  `hardware_review/characterization/chia-cross-mechanism-feedback-round13-20261206/`.
- Review rejected this as a cost-model change. The inspected local GCC 15
  `tree-vect-loop.cc` path uses strict `<` rejection against its threshold, so
  equality admission is generic tie policy. The proposed guard would bypass
  that cost model for a benchmark-selected reduction/trip-count condition.
  Its two successful N=8 target boots remain exploratory and do not establish
  that all Saturn reductions through N=8 should be scalar.
- The earlier +4 extraction sensitivity already moved the loop trace's
  threshold from 6 to 8 while normal-flags N=8/N=16/N=256 ELFs remained
  identical; the separate BB-SLP surcharge was not the controlling normal
  path. No source patch, compiler build, correctness run, manager change or
  hardware task was performed for round13.
- Current next step: feed CHIA this rejection and its exact source-path reason;
  pursue a different reached cost consumer only if the evidence identifies a
  model deficiency and a local decision boundary. Keep worker dispatch gated
  on new candidate correctness and fresh formal admission.

### CHIA round14 and portable-TSVC full-function assembly review (2026-12-06)

- CHIA round14 (`gpt-6-sol`, high reasoning) returned a measurement-only
  request for the N=8 reduction's `<unknown>` scalar statement records. The
  request, proposal and review are retained in
  `hardware_review/characterization/chia-cross-mechanism-feedback-round14-20261206/`;
  its evidence manifest is
  `hardware_review/characterization/chia-cross-mechanism-feedback-round14-20261206.json`
  (SHA-256 `c05132ddc1b5174e040cd1d850c0d0a04df4c29d0faa6e3abf3b17e4a6e98352`).
  Review answered it from existing dumps/source: the charges are GCC's
  fully-with-length setup and length-update accounting, while the N=8 final
  function is statically unrolled and has no matching dynamic update. No new
  compiler build or hardware task was warranted. This is now a known
  measurement answer, not an open action.
- A complete function-body instruction comparison of the private stock/Saturn
  portable-TSVC assembly was added at
  `hardware_review/characterization/portable-tsvc-full-function-asm-diff-screen-20261206.json`
  (SHA-256 `8e2e57dcd5620bc16a35616e9f8d41c36ed51824f78be682f742cbc6e6e343e6`).
  Across 158 definitions, six function bodies differ: s1112, s112, s114, s122,
  s332 and s482. Only s1112/s112/s122 change RVV instruction sequence/count;
  s332/s482 retain opcode sequence and differ in operands/register assignment.
  s114 has three fewer total instructions but the same five RVV instructions
  and same `e32,m1` configuration; its scalar/control reordering is not yet
  attributed to a changed vector cost consumer.
- The s112 trace audit is now bound in
  `hardware_review/characterization/portable-tsvc-s112-cost-trace-audit-20261206.json`.
- The full assembly screen is still compile-time-only. s112's actual tail is
  live, unlike s1112's divisible-by-8 extent; s122 remains excluded from timing
  because its Saturn standalone full-array oracle failed. The exact raw dumps
  and assembly remain private in scratch; only sanitized counts, hashes and
  bounded interpretations are tracked here.
- The s112 detail is additionally captured in
  `hardware_review/characterization/portable-tsvc-s112-cost-trace-audit-20261206.json`
  (SHA-256 `2a93bf2a9cea451ea842a2798df93bd7b011c635f3bafb69aecb2bce6665dfd8`).
  For the live 7-element VLEN256 tail, the stock-tune trace estimates 3 scalar epilogue iterations
  (epilogue cost 12; vector body 7; scalar iteration 4; threshold 4), while
  Saturn-tune estimates 7 (cost 28; same body/scalar costs; threshold 8).
  The target hook is now identified in the source audit: under the exact
  Saturn tune, scalable RVV and `TARGET_MIN_VLEN=128`,
  `riscv_vectorize_estimated_poly_value_for_cost` changes the likely width
  estimate from the generic polynomial's minimum coefficient to the sum of
  both coefficients. For the `[4,4]` e32,m1 VF, that is 4 versus 8 lanes and
  explains the estimated 3 versus 7 scalar tail. This is intentional
  fixed-target profitability accounting, not a per-operation cost change.
  Both emitted functions still use runtime `vlenb`-based logic; the modelled
  tail is not a fixed runtime instruction count, and the prior task panicked
  before workload entry, so there is no target correctness or timing result.
- An assembly audit of s114 found unchanged RVV mnemonic count/config and
  equal vectorizer cost trace across tunes (main mode threshold 3). Its total
  function-body delta is in scalar/control instruction placement and
  allocation; no vector-cost attribution has been established. It is not a
  cost-model candidate without a more specific source-to-codegen explanation.
- No compiler source, workload, accepted image or worker state changed in this
  checkpoint. Next, use the s112 trace as a VLEN/vector-tail accounting
  observation, inspect s114's scalar reorder only if the optimized-tree or RTL
  mapping yields a concrete hypothesis, and prioritize distinct, correctness-
  ready TSVC decisions across mechanisms. Hardware work still requires fresh
  formal admission; do not restart the failed s112/s122 attempts.

## Checkpoint: Integrated V1 direct stock DIV/REM comparison prepared (2026-12-07)

- Built a matched N=12 ordinary-C DIV/REM comparison for external Rocket-tuned
  stock GCC, Saturn parent, and frozen Integrated CHIA V1. The fixed contract is
  `microbench/generic_c_lane_v1/integer-divrem-stock-integrated-n12-v1.json`
  (SHA-256 `3a7be4565d0704396d1b76e7d3350512dcb72f191489ed48387ca7e1ea0fae2f`).
  Its three ELF hashes are stock `6f623583…d77581`, parent
  `0c25d0ad…6e331f`, and Integrated V1 `80495366…29aa3c`. The verified private
  bundle is `/scratch/trazzaque/Corey/integer-divrem-stock-integrated-n12-bundle-20261207`.
- The stock compiler is the immutable external toolchain binary (driver
  `e46d7107…00b0c`, cc1 `76be8d48…976ce`); source cleanliness is unknown and
  explicitly disclosed. Compiler flags and input/harness are bound in the
  manifest. All three variants pass the full QEMU pre/post correctness oracle.
  QEMU counter-scaling fails for all roles, so QEMU timing is discarded and the
  target run must independently pass its counter gate before yielding rows.
- Stock and Saturn parent have identical instruction bytes/mnemonics within all
  eight timed DIV/REM kernel bodies, although their complete ELF hashes differ.
  Both emit vector DIV/REM; Integrated V1 emits scalar DIV/REM and is byte-
  identical to the existing element-cost=4 ELF. Existing two-boot parent vs
  element-cost=4 target data is therefore useful Integrated-vs-parent evidence,
  but is not a direct stock measurement. The external stock role remains in the
  target contract to satisfy the primary baseline comparison.
- The generic-C adapter now admits this exact manifest and leaf-only overlay
  workload. Its N12 validator was generalized from a hardcoded two-role summary
  to matched role-count validation and now reports three-role complete/partial
  results correctly. `python3 -m unittest
  examples.rocket_cost_model.microbench.generic_c_lane_v1.tests.test_adapter`
  passes 122 tests; manifest validation and private bundle intake pass.
  Sanitized local evidence is in
  `hardware_review/characterization/integrated-v1-n12-stock-local-crosscheck-20261207.json`.
- Hardware status: the earlier read-only worker preflights passed both workers,
  but their 300-second receipts have expired. No descriptor, image, reservation,
  or worker task was created for this comparison. Obtain fresh per-worker
  preflight before staging. Worker2 has less storage headroom; check its free
  space against the exact image operation. Preserve the accepted AGFI, driver,
  base rootfs and bootbinary; stop if a protected/base/trigger rebuild is
  requested. This is a targeted mechanism comparison, not the full integrated
  suite result.
- Next: checkpoint this local contract/parser change; then run a fresh
  stage-bound preflight and, if the leaf-overlay action graph and capacity gates
  pass, execute this three-role comparison with balanced order and clean
  postflight. Use valid direct stock target data to inform the next CHIA
  whole-model iteration. Keep Integrated V1 frozen; do not promote it from this
  N12 result alone. Continue expanding the fixed stock-vs-integrated suite and
  report per-category coverage and regressions.
## Checkpoint: stock versus Integrated V1 DIV/REM target pilot (2026-12-07)

- A fresh three-role N=12 DIV/REM pilot completed on worker2 using one frozen
  guest image and the exact stock Rocket, Saturn parent, and Integrated CHIA V1
  ELFs. All roles passed the full-array pre/post oracle and target known-work
  scale gate; each produced 80 timing rows. The guest exited cleanly, FireSim
  reported `*** PASSED ***`, and worker2 postflight confirmed idle. The accepted
  AGFI, driver, bootbinary and base rootfs remained unchanged. No compiler,
  driver, trigger, FPGA or base-image build was performed.
- Sanitized per-kernel medians/ranges, ELF/compiler hashes, correctness and
  scale status are recorded in
  [`integrated V1 N12 target sample`](hardware_review/characterization/integrated-v1-n12-stock-target-sample001-20261207.json).
  Raw UART, CSV and manager receipts remain in the verified private scratch
  archive at `/scratch/trazzaque/Corey/integrated-v1-n12-stock-firedata-20261207`.
- The same-boot raw-cycle geometric mean for Integrated V1 over external stock
  was 2.639x (small operands) and 7.916x (full-width operands), with all eight
  kernel forms faster in each class; minimum/maximum case speedups were
  1.863x/3.792x and 2.929x/9.796x. Stock and Saturn parent were effectively
  tied in both classes. This comparison shows DIV/REM mechanism behavior, not
  an overall integrated-suite gain: V1 scalarizes these loops while stock and
  parent vectorize them. It is one boot, and the operands vary quotient class
  as well as width. Keep the result exploratory; do not promote the DIV
  element coefficient or generalize to other workloads from this run alone.
- The global known-work scale gate passed for every role, but this does not
  validate scaling of each timed kernel, independently certify `rdcycle`, or
  prove vector completion for every benchmark. Preserve outliers in the raw
  records; medians are primary and control-subtracted values are diagnostic.
- Worker2 postflight had 6.21 GB free. Refresh exact admission and storage
  checks before another task; keep worker1 untouched until separately admitted.
- New user direction: freeze Integrated V1 and develop a comprehensive,
  executable, modular experimental V2. Inventory every existing mechanism;
  expose independently switchable components; integrate compatible,
  source-grounded mechanisms even if they remain experimental; retain parent
  defaults for unsupported hypotheses. Priority additions are operation-class
  FP costing and explicit physical-width/execution-group costing, alongside
  the existing memory and DIV/REM interfaces. Keep speculative, uncalibrated
  units clearly marked. Then compile and run correctness/codegen validation
  before proposing V2 to CHIA as a whole-model optimization baseline.


## Checkpoint: Comprehensive experimental cost model V2 local build (2026-12-07)

- Integrated CHIA V1 remains frozen. The new `saturn-comprehensive-v2` profile
  is one executable, modular experimental compiler profile with 27 explicit
  controls and independent ablations. It carries the inherited indexed and
  direct-strided memory controls plus DIV/REM, exposes configurable VLEN/DLEN,
  FP operation classes, and integer ALU/multiply issue/group replacements.
  Unsupported mechanisms remain parent behavior with explicit blockers in
  `model.json`; V2 is not promoted and makes no performance claim.
- The exact source patch is bound to GCC revision
  `1b306039ac49f8ad91ca71d3de3150a3c9fa792a` and per-file before/after hashes
  in `candidates/saturn-comprehensive-v2/source-manifest.json`. The reused
  scratch GCC 15.1 `all-gcc` build passed. The patch dry-run succeeded against
  the preserved pre-V2 source tree. Profile validation and all seven unit tests
  pass; GCC exposes all 27 controls via `--help=params`.
- The arithmetic-boundary full-array QEMU oracle passed for parent and V2 at
  N=8, 16, and 64. A diagnostic-only nonzero integer ALU/multiply group profile
  reached the intended vector cost records. QEMU timing was discarded. Full
  portable-C TSVC compiler screen covered 158 functions: V2 and parent assembly
  are byte-identical, with zero changed instruction sequences; cost dumps
  differ, but vector loop counts are unchanged. The tested FMA-specific
  parameter was not shown to reach profitability because the probe charged
  separate multiply/add records before final contraction.
- Evidence is recorded in `hardware_review/characterization/` and bound into
  research-registry v25 and inventory v5. Raw build/QEMU/TSVC outputs remain
  under `/scratch/trazzaque/Corey/comprehensive-v2-final-validation-20261207`;
  no private licensed TSVC source or binaries were added to Git.
- No hardware task was dispatched. The last worker receipts expired; both
  worker states are currently unknown until a fresh formal read-only preflight.
  Delegation attempts remain unavailable because the local session metadata
  error prevents agent startup. No credentials or active session files were
  changed.
- Next: use an immutable V2 evidence snapshot and registry v25 in the existing
  CHIA proposer workflow; require a whole-model structural/numerical proposal
  with explicit predictions and falsification criteria. Then identify a
  fixed-suite candidate where V2 changes final code, bind exact roles and
  correctness oracles, and request fresh admission before hardware evaluation.
  Do not run the entire V2 TSVC image for byte-identical outputs, and do not
  promote V2 without target correctness, valid measurements, and held-out
  comparison against stock GCC and frozen Saturn parent.

## Checkpoint: V2 loop-control integration and CHIA feedback (2026-12-07)

- Extended the executable V2 compiler with three independently configurable,
  default-off direct-strided loop-control terms: omitted relevant source-IV
  updates in the scalar iteration estimate, a scalar loop backedge, and a VLA
  vector-loop backedge. The hook is scoped to fully-with-length loops where a
  native direct-strided store was costed. It avoids double-counting source IVs
  already in scalar records, artificial IVs, and updates without relevant loop
  uses. The extension is separately hash-bound in
  `candidates/saturn-comprehensive-v2/loop-control.patch`; the conservative V2
  profile keeps all three controls at zero. A named balanced ablation profile
  enables all three.
- Reused the existing configured GCC build; incremental `make -j8 all-gcc`
  completed successfully. New `xgcc` SHA-256 is
  `6f842cd06cc8aea2e31080201aa81b06f1bd975ce98dfe226ceac72b63b23af6`; `cc1`
  SHA-256 is `4ed45b8e7687525b0f7b0bff3a244bbdfced491d8a3c688a9590a01fbb7b7fe3`.
  GCC exposes the three new controls. V2 profile unit tests pass (8 tests),
  registry v28 validates (36 entries), and the focused integrated-model CHIA
  proposer test passes.
- CHIA round3 (`saturn-proposal-20261207t102514z-647ff883`, SHA-256
  `5eb21b569f76b1ca00b99682d09633a8b65f77c85d46178ce4944b715242497e`)
  proposed balanced control accounting after round1/round2 FP group ablations
  changed body estimates but not code generation. A first screen was invalid
  because `common.h` redefined the trip count unconditionally; it is preserved
  only as a disclosed invalid screen. The corrected screen made the header
  overrideable in an isolated copy and tested N=8,16,17,23,24,32,48 against
  V2 parent, V2 integrated defaults, and isolated/balanced controls.
- Corrected compiler-local result: parent and integrated defaults are scalar
  at all seven counts; scalar-IV-only, scalar-backedge-only, and the balanced
  profile all change to `vsse32.v` at N=17,23,24,32,48, with identical final
  assembly among those three treatments. N=8 and N=16 remain scalar. Vector-
  backedge-only changes no decision or assembly. Thus the N17 part of CHIA's
  prediction was observed, but the balanced proposal does not avoid the known
  N23/N24 vectorization regression. Do not enable it as a promoted model
  setting. Evidence JSON is
  `hardware_review/characterization/comprehensive-v2-balanced-loop-control-local-screen-20261207.json`;
  raw compiler dumps and assembly are under
  `/scratch/trazzaque/Corey/comprehensive-v2-loop-control-screen-r2-20261207/`.
- This is compiler-local code-generation evidence only. The exact new outputs
  were not run under QEMU or on target; no correctness or performance claim is
  made. The earlier scalar-IV target regression remains relevant but is not an
  exact validation of this newly rebuilt compiler.
- CHIA context is versioned separately to preserve the round1-round3 snapshot:
  V2 context snapshot id `saturn-comprehensive-v2-context-loop-control-20261207`,
  registry v28, inventory v8, and round4 evidence manifest. CHIA round4 is
  running with this complete context and the corrected result. The proposer
  continues to use its reviewed V3 seed contract; prior V2 proposals and
  outcomes are supplied as hash-bound evidence. This is a limitation of the
  current proposer seed interface, not an experimental result.
- No hardware task was dispatched and no worker state was checked in this
  checkpoint. Obtain fresh formal preflight before any hardware operation.
  Home had 19 GiB available; scratch had 70 GiB available (98% used) at the
  start of this work. Current artifacts add only small JSON, patch and assembly
  outputs; monitor scratch before large builds or image staging.
- Next: receive and validate CHIA round4 structured output against registry
  v28 and evidence bindings; record whether it learns from the failed N23/N24
  prediction. Then use the same V2 build for a corrected local s2102 compile
  trace and independently selected codegen-sensitive workload. Do not target
  the balanced control profile without an executable correctness oracle and a
  clear rationale for revisiting the known regression. Refresh both workers
  read-only before scheduling the already prepared stock/V1 experiment or a
  V2 workload.

### Integrated V2 and CHIA indexed-setup feedback checkpoint (2026-12-07)

- CHIA round4 proposed increasing the existing indexed setup cost from 1 to 2.
  Proposal: `hardware_review/characterization/chia-comprehensive-v2-round4-indexed-setup-proposal-20261207.json`.
- The matched local screen uses the existing V2-capable compiler/build
  (`xgcc` SHA-256 `6f842cd06cc8aea2e31080201aa81b06f1bd975ce98dfe226ceac72b63b23af6`,
  `cc1` SHA-256 `4ed45b8e7687525b0f7b0bff3a244bbdfced491d8a3c688a9590a01fbb7b7fe3`).
  A two-indexed-gather-plus-add C kernel remains scalar at N=8/16 for both
  settings. At N=32/64, setup=1 generates VLA `vluxei64.v` gathers and
  `vfadd.vv`; setup=2 emits scalar loads and `fadd.s`. All eight ELF variants
  pass the QEMU full-array oracle. The indexed-only coefficient change leaves
  s2102 N17/N23/N24 assembly byte-identical. This proves a compiler decision
  boundary, not a performance benefit.
- Reproduction source and runner are under
  `microbench/compiler_kernels_c/indexed_setup_sensitivity_v1/`. Raw dumps,
  ELFs, and disassembly remain in private scratch under
  `/scratch/trazzaque/Corey/chia-round4-indexed-screen-20261207/`.
- Registry v29 and inventory v9 bind round4 and the local result. CHIA round5
  consumed the exact indexed result, registry v29, and V2 context snapshot;
  it generated a measurement-only request to time the matched N32 outputs.
  This request is not yet a hardware result and does not change the model.
  The output is preserved as
  `hardware_review/characterization/chia-comprehensive-v2-round5-indexed-setup-measurement-proposal-20261207.json`.
  Registry v30 and inventory v10 record this proposal and its provenance.
- Validation: V2 model/profile validator passes; V2 proposer and registry tests
  pass (53 tests); all local indexed QEMU oracles pass. No FireSim worker state
  was inspected and no hardware task was dispatched in this checkpoint. Before
  hardware work, obtain fresh formal worker admission and use the existing
  reviewed generic-C lane. Do not infer a worker is idle from old receipts.
- Next research step: complete the N32 target discriminator only if fresh
  admission permits, while building out the integrated model beyond its current
  memory/DIV/REM/FP/width and scoped loop-control terms. The current profile
  remains experimental and unpromoted; setup=2 remains an ablation until target
  and broad-suite evidence support it.

# Execution checkpoint: comprehensive V2 feedback and FP DIV correctness (2026-12-07)

- Resumed the uncommitted V2 work on canonical branch `codex/saturn-cost-model-implementation` at `687e42c5c`; no reset or cleanup was performed. The comprehensive compiler source has 34 independently rendered profile controls, retains frozen Integrated CHIA V1 and Saturn parent references, and remains explicitly experimental/unpromoted.
- CHIA round12's structural proposal for `memory.segmented.load_cost_consumer_reachability` was implemented in the existing GCC cost consumer. The earlier gate incorrectly depended on later access-type/SLP labels; revised code carries pre-lowering DR group size 2. The aligned AoS probe now reaches the hook and changes vector body estimate 4→8 for residual-service=1 (scalar estimate 4), while residual+contiguous-beat=4 remains 8. Final assembly remains identical with `vlseg2e32.v`. This is cost-hook reachability, not evidence for the coefficient or target benefit. Patch SHA-256 is `27e0c67d99701b93b29bc62a1f16a79296dd9cd6abaf0127cecd6d5f255a1ea9`; GCC incremental `make -j8 all-gcc` passed. Current xgcc/cc1 hashes are `c2dbafb98defa206b34a1d6dff9745f4f230bb47e8acdb338e716dd83dc3caa4` / `db59dbb6b8d984e0c6d23db43fc99a0468ddb9e7ea1cbd4a0f34566a2c09e0b6`.
- The existing ordinary-C FP32 divide screen proved the `fp_div_element` consumer can alter code generation: parent 0 and coefficient 1 use `vfdiv.vv`; 8 and 64 scalarize to `fdiv.s`. A fresh N=257 full-array QEMU oracle passed for the exact parent and `fp_div_element=8` outputs. ELF hashes are `063c3e920aec92cb58c4604c2985eec3f28adbc72cdcd32bd7d22affb872dc32` and `a4c274a93aabd9b6efab97fe722673db8ec760db4f557419e6182da98fd2f940`. This is correctness evidence only; no Saturn timing has been obtained and no value was promoted.
- CHIA round13 consumed immutable V2 context round13 and registry v42, then produced a structured measurement-only revisit of FP divide. It asks for one balanced V2-parent vs `fp_div_element=8` timing, after verifying the instruction contrast and correctness. It makes no performance prediction and changes no model setting. Proposal hash: `f52be67c969af545c64941b393c6f175493a83dd4792c26c9a8ad6584bdf105d`. The new round14 context and evidence manifest bind the QEMU result, round13 proposal, registry v43, inventory v23, source manifest, profiles, and compiler patch.
- Validation in this checkpoint: proposer tests 44/44 pass; V2 model/profile validation passes; both exact FP DIV variants pass QEMU. No hardware preflight, image construction, or task dispatch occurred. The most recent worker receipts found are from Dec 6 and are stale; hardware remains gated on fresh formal admission. Home has 18 GiB available; scratch has 69 GiB available at this checkpoint.
- Next: (1) run the V2 profile unit tests and source-manifest/registry/round14 bindings end-to-end; (2) check fresh worker admission and, if admitted, run the CHIA-proposed paired FP DIV discriminator only after ensuring measurement correctness/scale protocol; (3) independently screen FP64 and iterative/division dependency patterns locally; (4) run QEMU on the revised segmented-cost compiler probe; (5) continue broader operation-class and width evaluation without promoting unsupported coefficients. Preserve target measurement uncertainty and keep the model profile fixed across the benchmark suite.

## Execution checkpoint: poster comparison status and N12 collection failure (2026-12-08)

- The latest fully collected stock/V2 mixed batch remains the six-kernel,
  two-worker experiment recorded in
  `hardware_review/characterization/poster-stock-integrated-v2-exploratory-summary-20261208.json`
  (sanitized summary, hash-bound to the private raw results).
  Its primary V2 profile and external stock GCC produce identical normalized
  instruction streams in every tested kernel. The role medians differ slightly
  across samples, but the target cycle counter is not independently certified;
  these values do not support a V2 performance claim. Per-worker descriptive
  stock/V2 geometric means are 1.0082 (worker1) and 0.9995 (worker2); their
  disagreement and identical codegen make a pooled poster claim inappropriate.
  See `hardware_review/POSTER_EVALUATION_STATUS.md` for the per-kernel table,
  role caveats, and coverage.
- A separate fixed N=12 DIV/REM four-way comparison was prepared with exact
  stock, historical numerical-only 28-parameter, Saturn-parent, and Integrated
  V2 ELFs. The local full-array QEMU oracles passed, but QEMU scale checks
  suppressed all timing rows. Worker1's guest reached and completed all four
  role runners with status 0; the subsequent Linux guest hit an ext4 writeback
  Oops during shutdown. FireMarshal's run returned 0 but result transfer
  returned rsync code 23, so no CSV/timing rows were collected. UART SHA-256
  is `38b177b4a5194e2e04d18893050631a248584b17581985579cf9bebbe27bfa60`;
  it is preserved in the private N12 archive's manager-evidence records and
  the manager's exact stage receipt. Treat the role completion markers as correctness-run
  evidence only, not timing evidence.
- Worker2's fresh preflight had only 4.02 GB free. Its infrasetup copied the
  shared 78-GB FireSim rsync tree and crossed the reviewed 2-GiB free-space
  floor before the guest task began. The exact infrasetup was stopped; no
  `runworkload` receipt exists and no guest ran. Four hash-verified copies
  created by that failed transfer were removed and recorded in the private
  cleanup manifest in the private N12 archive.
  Worker2 idle postflight then passed with free space restored to about 4.02
  GB. Worker1's idle postflight passed with about 24.38 GB free. These postflight
  receipts are not current admission for a new task.
- Do not reuse either consumed stage. Do not dispatch a duplicate N12 task
  until a concrete collection-path change is reviewed; the runner's output
  file was not returned, so no performance comparison can be recovered from
  this attempt. Before another worker2 image transfer, require enough headroom
  to remain above the safety floor while replacing the existing rsync cache.
- Copied the worker1 UART, failure/completion receipts and manager log, plus
  the worker2 cleanup manifest and both postflight receipts, to
  the private N12 archive's manager-evidence directory. Their byte hashes
  match the manager sources; the transfer manifest records each path and
  hash. A read-only inspection of the exact worker1 result
  directory found no recoverable guest result files.
- Fresh formal read-only preflight at 01:55 UTC on Dec 8 passed both workers
  idle: worker1 free space 24,383,664,128 bytes (receipt SHA-256
  `428611ec41089a622b8fa097a108e1326ec6df9b255e80d66098268253f677f9`),
  worker2 4,022,444,032 bytes (receipt SHA-256
  `13c891da9abe6bf4bc9cb665b590422aa7027ea72bb6b7f0311703d5ad8ebd09`).
  Both retain the accepted AGFI/driver/shell/SDK. These are read-only status
  receipts, not permission to exceed worker2's storage floor; no new stage,
  image operation, reservation, or task dispatch occurred.
- Two resumed subagents reported completion but could not access the command
  host because the installed Codex code-mode host executable is missing.
  The measurement reviewer found existing source notes consistent with
  Rocket's fence interlock waiting for vector-backend busy signals, but could
  not inspect files in this run; the accepted FPGA source-to-netlist identity
  remains unproved. The s122 reviewer likewise obtained no new artifacts or
  conclusions. Do not count either as new experimental validation.
- Immediate poster deliverable: maintain the stock-versus-integrated table
  with explicit invalid/missing rows; report no certified aggregate yet.
  Numerical-only GCC and historical Saturn parent are not in the completed
  mixed batch; V1/parent roles there are settings replays on the V2 compiler.
  Next hardware comparison should use a result path captured independently of
  FireMarshal's final rsync, exact fresh admission, and a short, correctness-
  checked workload set. Do not change V2 based on the uncollected N12 run.

## Execution checkpoint: V2 segmented QEMU and CHIA round14 review (2026-12-07)

- The revised comprehensive V2 NF2 segmented-load compiler passes the N=64 full-array QEMU oracle. Residual=0 and residual=1 builds are byte-identical (`eebe1d0277bd5e8f5bb9bdbd130bdb0df0cd6ee152e4445768b392c33798ae92`), so one unique ELF was executed. The cost trace still changes 4→8 for residual=1 while selected instructions remain unchanged. Registry v44 records correctness only; the coefficient stays zero in the primary profile.
- CHIA round14 generated a measurement-only repeat of its round13 FP32 divide request: compare the exact vector parent (`vfdiv.vv`) with the scalar `fp_div_element=8` candidate (`fdiv.s`) at N=257. Round13's newly passed QEMU correctness oracle makes that exact comparison actionable. No hardware timing or coefficient change has occurred.
- The round14 proposal was reviewed and preserved with its provenance. Its snapshot summary incorrectly labels the registry v43 and its analysis omits the newly provided segmented-QEMU result; the exact round15 snapshot/source binding was registry v44. The stale summary is recorded as a generation-quality issue; the proposal bytes remain immutable. CHIA round14 is counted only as a correctness-gated measurement revisit, not as a new structural optimization.
- Registry v45 and inventory v25 record the review. Round16 binds the full model, round14 proposal/review, QEMU outcomes, current profile, compiler-source manifest, and proposal engine. The V2 profile remains 34 controls and experimental/unpromoted. Integrated V1 and historical Saturn parent are unchanged.
- Validation: comprehensive V2 model validator passes, profile tests 14/14, structural proposer tests 44/44, registry/inventory plus all evidence hashes pass, and non-patch `git diff --check` passes. Exact compiler build remains xgcc `c2dbafb9…3dc3caa4`, cc1 `db59dbb6…2c09e0b6`; no rebuild was needed for the QEMU checks.
- No worker task, image operation, or preflight was started in this local checkpoint. The latest known read-only worker receipts are from Dec 6 and expired; the subsequent manager SSH check only verified the manager host/time and manager-root free space. It did not establish worker availability. Next hardware action: use the existing isolated, source-bound verifier path for a fresh formal preflight of both workers; if admitted, prioritize a batched stock/V2/diagnostic comparison with exact unique ELFs, per-kernel correctness/scale gates, balanced order, and clear boot identity. Do not stage from the old receipts.

### N12 capture sample003: partial target data recovered (2026-12-08)

- A fresh, distinct worker1 capture stage ran the fixed N=12 bundle with
  Integrated V2, Saturn parent, numerical-only, and stock ELFs. The run order
  was Integrated V2 → Saturn parent → numerical-only → stock. The stage/image
  identities, manifest, ELF hashes, and target configuration are recorded in
  `hardware_review/characterization/integrated-v2-n12-four-way-capture-sample003-partial-20261208.json`.
- Integrated V2 and Saturn parent each emitted 80 raw rows (five samples for
  each of 16 mode/kernel groups), passed the target counter-scale gate and
  both full-array oracles, and emitted role-end status 0. A descriptive
  same-boot raw-cycle comparison gives parent/V2 GM 4.57x over the 16 groups
  (range 1.86x–9.79x). This is exploratory only: it is one boot, the later
  guest panic prevents clean batch shutdown, and target `rdcycle` completion
  semantics remain uncertified. It is excluded from poster aggregates.
- The numerical-only role emitted 79 complete rows; its counter-scale gate
  and both post-oracles passed, but an interleaved Linux illegal-instruction
  panic tore one row and prevented role-end status. The stock role never
  started. Therefore the sample does not establish stock-versus-integrated or
  numerical-only performance. Preserve its incomplete rows only as diagnostic
  evidence; do not infer numerical-role timings from the torn row.
- The UART panic occurred at guest uptime 2.189967 s in PID 100 (`sh`),
  `scause=2`, `sepc=ffffffff807b7ba6` (`__schedule+0x6cc/0x77c`),
  `stval=0x02060c27`, `sstatus=0x0000000200000120`. This resembles the
  recurring kernel illegal-instruction failure, but does not identify an
  initiating fetch, instruction replay, or compiler cause. The exact
  hash-bound `stop_failed_guest` helper archived UART before revalidating and
  terminating only the stage driver. Fresh postflight passed worker1 idle
  with 22,193,983,488 bytes free; worker2 was not touched.
- Private manager evidence (UART SHA-256
  `742484d68957c48e6cc9917bd1099db6166f2b97be49009a9d8ce42bfe6c031b`,
  completion SHA-256
  `6e95c4eb30f6a02d8b790e4f34e26bce1a971559d7ec959f23a9106ccfa57f98`,
  idle postflight SHA-256
  `6e3331f5a0d205157bb4080d3c5a1683b239225c0da660474e665aee2e03abc5`)
  and parsed raw rows are preserved under
  `/scratch/trazzaque/Corey/n12-fourway-capture-sample003-failure-20261208/`.
- Next: retain this stage as consumed. If another N12 run is admitted, use a
  new fixed contract and order stock and Integrated V2 first; do not reuse
  this stage or bundle descriptor. Worker2 needs storage recovery before any
  large image transfer. Continue poster evaluation with other admitted
  correctness-ready batches while the panic investigation remains separate.

### Poster comparison: N12 stock/numerical/integrated V2 sample001 (2026-12-08)

- A fresh worker1 stage completed the fixed three-role N=12 DIV/REM comparison:
  external stock GCC, numerical-only 28-parameter GCC, and Integrated V2.
  All three roles emitted 80 rows, passed per-role counter-scaling and full-array
  post-oracles, and completed with a clean guest shutdown. The worker1 idle
  postflight passed. Worker2 remains unsuitable for a large stage transfer at
  its latest known low free-space level, so no concurrent dispatch was made.
- Exploratory raw-target-cycle GM across 16 mode/kernel group medians is 4.571x
  for Integrated V2 versus stock, with all 16 groups faster (range 1.863x to
  9.796x). Numerical-only versus stock is 1.000007x GM, effectively unchanged
  across all 16 groups. Raw cycles are primary; control-subtracted values are
  diagnostic only. This is a single boot, counter semantics remain uncertified,
  and it is one targeted workload family, so these values are not the final
  poster aggregate and do not establish generalization.
- Compiler-decision interpretation: Integrated V2 selects scalar DIV/REM for
  this N=12 workload; stock and numerical-only retain vector DIV/REM. The
  independent model/cost-code change is attributable to the integrated DIV/REM
  element-cost path, but the measured result remains exploratory pending an
  independent boot/order repeat and broader held-out workloads.
- The sanitized per-group report is
  `hardware_review/characterization/integer-divrem-n12-poster-stock-numerical-integrated-sample001-20261208.json`
  (SHA-256 `d65d54e73d22ca1b31cefd412e303b4bc71e6e0c1322d47fe59c75ead4fcf2de`).
  Full raw UART, role stdout, manager logs and hash-bound receipts remain in the
  private scratch archive; its digest and locators are in that report. The
  report retains `performance_claim_allowed=false` pending cycle-semantics
  validation and independent repeat.
- Fresh source-status retention for consumed sample003 was narrowly added at
  commit `8893672bd`; it admits only that exact descriptor/README for source
  checks and does not authorize stage reuse. The new unique sample001 stage
  image and accepted bootbinary were independently verified. No accepted FPGA,
  driver, compiler, bootbinary, or base-rootfs artifact was rebuilt or changed.
- Next: preserve this run as the first complete stock/numerical/integrated
  comparison. If capacity permits, repeat in a new image/stage with reversed
  role order and a separate boot; meanwhile prepare the remaining fixed mixed
  suite comparisons and keep all single-boot results exploratory. Do not reuse
  this consumed stage.

### N12 poster repeat preparation (2026-12-08)

- Added a separate fixed poster-v2 contract for an independent N=12 boot using
  the same three exact ELFs and timing harness, with outer role order reversed
  to numerical-only → Integrated V2 → stock. This does not alter or reuse the
  consumed poster-v1/sample001 stage. Its runner order, source binding, and
  locked-rootfs allowlist passed the focused adapter test.
- The exact worker1 sample001 descriptor is now retained source-audit-only at
  the pushed checkpoint above. Next: package the v2 contract with the same
  ELF hashes, verify its bundle, refresh worker1 preflight, and create a fresh
  sample002 stage. Worker2 remains excluded until its storage admission is
  restored. No hardware task is active at this checkpoint.

### CHIA round20: load-specific strided request boundary and admission blocker (2026-12-08)

- CHIA round20 used the prior round19 falsification plus the V2 parent, N12,
  s2102, and direct-strided evidence. The exact proposal is
  `hardware_review/characterization/chia-comprehensive-v2-round20-whole-model-proposal-20261208.json`.
  CHIA changed only `direct_strided_load_request` from 1 to 2, predicting that
  the N48 stride-176 read/write loop would become scalar while N24 remained
  scalar. This is a load-specific numeric refinement, not a new formula.
- With the exact target-associated GCC binaries and all other V2 controls
  fixed, the candidate changes N48 from vector e32/m1 (`vlse32.v`, `vadd.vv`,
  `vsse32.v`) to scalar; the other three cases remain scalar. The V2 and
  candidate ELFs differ (`0b4d25a4…b4ce556` vs
  `5f3da1d9…b888b1680`). Both pass the four-case full-array QEMU oracle at
  VLEN=128 and VLEN=256 (16 role/config/case checks total). This supports the
  proposal's compiler-decision prediction, but provides no target timing or
  evidence that request=2 improves performance. Keep the coefficient
  experimental and do not promote it.
- Exact local evidence and hashes are in
  `hardware_review/characterization/comprehensive-v2-round20-direct-strided-load-request-compiler-screen-20261208.json`,
  `...-local-evaluation-20261208.json`,
  `chia-comprehensive-v2-round20-proposal-review-20261208.json`, and registry
  v49. Round19's issue=1 candidate remains a distinct, locally falsified
  decision prediction with byte-identical ELF; do not conflate the outcomes.
- Fresh read-only preflight was attempted on the manager using the existing
  verifier for both worker locks. Both stopped before worker status inspection
  because the locked `base_bootbinary` path
  `/home/ubuntu/cs262_compiler/chipyard-saturn-19a07f6/software/firemarshal/images/firechip/br-base/br-base-bin`
  hashes to `83f55a08…0f4e66`, while the accepted platform lock requires
  `dbdf30ca…673eb8`. This is a real artifact-integrity mismatch, not a stale
  receipt that can be refreshed by changing the expected hash. No stage,
  image build, reservation, or dispatch occurred; current worker idle state
  is therefore unverified. Preserve both the accepted gate and the bytes on
  manager; do not overwrite or rebind either.
- Next: establish the provenance/location of the exact accepted bootbinary
  from existing immutable receipts or a verified backup, and restore it only
  through the previously reviewed exact-artifact recovery path. Then obtain
  fresh formal worker preflights and run a bounded parent/candidate comparison
  only if the existing generic-C adapter can admit the exact two ELF hashes
  without protected rebuilds. Otherwise keep advancing local whole-suite
  compiler screening and CHIA feedback; do not stage around the mismatch.

### Round20 fixed target contract prepared (2026-12-08)

- The initial preflight failure was resolved through the existing reviewed
  exact-artifact path: manager already retained
  `/tmp/saturn-accepted-bootbinary-recovered-20261207/br-base-bin`, SHA-256
  `dbdf30ca…673eb8`. Fresh platform locks changed only the
  `base_bootbinary.path` to this byte-identical copy. Both live read-only
  preflights then passed at 2026-12-08 06:53:46Z (worker1) and 06:53:49Z
  (worker2). Free space was 15,638,196,224 and 4,020,191,232 bytes,
  respectively. Receipt hashes and the temporary lock hashes are recorded in
  `hardware_review/characterization/comprehensive-v2-round20-hardware-preflight-recovery-20261208.json`.
  The regular FireMarshal base path still has the mismatching hash; no
  protected file was overwritten or rebound in place.
- Added fixed contract
  `microbench/generic_c_lane_v1/comprehensive-v2-direct-strided-load-request-v1.json`
  (SHA-256 `9114b87c…a2a6c7b4`) for exactly two distinct ELFs: Integrated V2
  (`0b4d25a4…b4ce556`) and CHIA round20 load-request=2
  (`5f3da1d9…b888b1680`). It binds source, model, profile, compiler, and
  runtime identities; uses the existing four-case/five-trial full-array
  harness; and permits only the accepted-base locked-rootfs overlay mode.
- The generic-C adapter admits this exact contract only and validates its
  pinned original C sources and V2 compiler patch. Full-array QEMU passed for
  both roles at VLEN 128 and 256; the 127-test generic-C adapter suite passes.
  The private exact bundle is under
  `/scratch/trazzaque/Corey/comprehensive-v2-direct-strided-load-request-v1-bundle-r2-20261208`.
  No workload stage was created or installed yet, and no image build or
  dispatch has occurred. This remains a correctness/codegen candidate with no
  target performance result.
- Next: use worker1 first because it has substantially more free space. Create
  a fresh stage-only plan and verify it; refresh formal preflight immediately
  before any install or image task. Construct only the named workload overlay
  over the accepted rootfs/bootbinary, through the exact guarded lane. Stop on
  any base/trigger/compiler/driver/FPGA build request. Only after worker1
  completes cleanly should worker2 be reconsidered for an independent order-
  balanced boot, with a fresh space and admission check.

### Round20 worker1 hardware sample001 completed (2026-12-08)

- The fresh worker1 stage passed the fixed generic-C intake and current formal
  preflights. FireMarshal installed only the exact generated descriptor and
  README for workload `saturn-generic-c-37b60f3d12524ce60419432a` in the pinned
  FireSim root. The installed descriptor was bound to the verified overlay and
  accepted bootbinary by the existing two-field artifact-path binder. The
  locked-rootfs plan-only graph selected exactly one workload `makeImage`
  target, with no task dependencies and the accepted rootfs input-only. Image
  verification passed with rootfs SHA-256
  `8fa95829ea8ae649e52b54afb50ee23ece1035272939bc50bb4544f2a5777009` and
  accepted bootbinary SHA-256 `dbdf30ca…673eb8`; the protected base rootfs
  remained `593aacae…c4ee5c`. No compiler, trigger, base, driver, or FPGA
  artifact was rebuilt.
- Guarded infrasetup and runworkload both returned 0. The guest completed Linux
  boot, ran both roles with status 0, printed collection status 0, and shut
  down cleanly. All four kernels passed the fixed touched/untouched full-array
  oracle in both roles; each role produced 20 timing rows. Worker1 passed idle
  postflight with 13,443,112,960 bytes free. A fresh worker2 read-only
  preflight also passed idle, but it had only 4,020,142,080 bytes free; do not
  start another broad infrasetup copy there without first restoring a safe
  storage margin.
- The predicted changed-code case, `rw176_n48`, measured a raw median of
  309.132812 cycles/call for CHIA load-request=2 versus 395.65625 for
  Integrated V2 (1.2799x in this sample). The other three raw medians were
  effectively unchanged: `direct_store_n24` 95.164062 vs 95.140625,
  `direct_store_n48` 861.578125 vs 864.007812, and `rw176_n24` 164.15625 vs
  164.132812 cycles/call. These are single-boot exploratory medians, not a
  final performance claim. The fixed role order was candidate then V2, the
  contract has no per-kernel counter-scale gate, and target `rdcycle`
  completion semantics remain uncertified. Preserve the large
  `chia_load_request_2/rw176_n24` trial-1 outlier (554.015625 raw cycles/call)
  in the reported range; it was not silently removed. Control-subtracted
  cycles are diagnostic only.
- Machine-readable results, including all 40 raw rows, ranges, codegen
  decisions, correctness and receipt hashes, are in
  `hardware_review/characterization/comprehensive-v2-round20-direct-strided-load-request-hardware-worker1-sample001-20261208.json`
  (SHA-256 `e789ebd385386a163dc4ae7fbf66f72689654fa636fff2a3f12bf1968905f221`).
  Raw UART, result tree, manager log, stage plan and receipts are preserved
  outside Git at
  `/scratch/trazzaque/Corey/round20-direct-strided-load-request-worker1-sample001/round20-private-raw-verified.tgz`
  (SHA-256 `e41ceb5d8fed10213b964f33b4c8322fdc2a19fec05a61a2eec606d1ec25d6ad`).
- CHIA round20's scalarization prediction is supported by this one target
  sample, but the load-request=2 coefficient remains experimental. The result
  is only a two-ELF V2 ablation, not stock/numerical-only/final-model
  evaluation. Use it as hash-bound evidence for CHIA's next whole-model
  revision; keep the N12 stock/numerical/integrated two-boot result as a
  separate completed experiment and continue broad mixed-suite evaluation.

### CHIA round21: hardware-informed revisit and frozen load-request candidate (2026-12-08)

- CHIA round21 ran through the recovered CodexLLM runtime with the exact
  comprehensive V2 integrated context, registry v50, and immutable supplemental
  evidence manifest. Structured output passed proposal schema validation and
  registry novelty validation. The proposal is a numeric `revisit` of
  `direct_strided_load_request=1 -> 2`, justified by the round20 target result;
  it is not a new mechanism or a structural proposal. Proposal SHA-256
  `6dd36543753c22135a7b9de9ac0857b311b7f76f657130ffa14098437472cfd2`.
- The proposal predicts that the existing N48 codegen boundary persists and
  requests matched fixed-suite evaluation while retaining all other V2 values.
  Its predicted performance direction is explicitly `unknown`. Independent
  review accepts it for evaluation only. The exact profile is
  `candidates/saturn-comprehensive-v2/profiles/chia-round21-direct-strided-load-request-2.json`;
  only that coefficient differs from V2 (profile SHA-256
  `81403547314f151242ef66c9b7c45742454107f8062f4353bfb98bae15d5939a`).
- The immutable evidence packet included the single-boot round20 report, the
  completed N12 stock/numerical/V2 two-boot comparison, earlier store-request
  evidence, round20 local compiler/QEMU results, and frozen V2 context. The
  prior local-evaluation wrapper normalizes only the label
  `not-measured-platform-integrity-blocked` to the proposer schema's
  `not-measured`; the source evaluation remains separately hash-bound and the
  round20 target data is supplied independently as supplemental evidence.
  Evidence-manifest SHA-256
  `aefb9700c5b32c78a6a5562bd68e174700795c29ce211b6bfd844f600540c55c`.
- The profile remains experimental. Next, use existing compiler binaries to
  screen it across compiler-sensitive fixed-suite workloads, verify correctness
  and assembly differences, then batch target roles only for distinct ELFs.
  Do not promote request=2 based on one kernel or one boot. Keep stock GCC and
  numerical-only as primary final references; round20 compared only candidate
  versus V2.

### Round21 interaction screen and CHIA round22 (2026-12-08)

- A matched local screen evaluated four profiles on standalone s2102 and
  direct-strided N24/N48 kernels: Integrated V2, load-request=2, store-request=0,
  and the combined load=2/store=0 profile. Each distinct ELF passed its full
  array oracle under QEMU VLEN=128 and 256. This is compiler/correctness evidence
  only; QEMU cycle output is not timing. The exact profile and ELF identities,
  compiler build, effective supported controls, and decisions are in
  [`round21 local interaction screen`](hardware_review/characterization/comprehensive-v2-round21-strided-memory-interaction-local-screen-20261208.json).
- The interaction is material: V2 and load=2 keep s2102 scalar; store=0 and the
  combined profile select VLA strided stores and are byte-identical on s2102.
  On the separate N24/N48 read-write family, load=2 alone makes both sizes
  scalar, store=0 alone makes both vector, and the combined profile keeps N24
  scalar while restoring N48 vectorization. This explains that the memory
  controls interact in GCC profitability; it does not show the combined profile
  is faster. Store=0 remains blocked from promotion by its historical worker2
  target correctness failure. Preserve that failure and use the full-array
  oracle in any fresh target comparison.
- CHIA round22 completed using the authenticated CodexLLM proposer with the
  round21 outcome, immutable supplemental evidence, integrated V2 context, and
  registry v52. The schema-valid proposal is a `refinement`/measurement-only
  revisit of load-request=2, not a new formula. It explicitly requests balanced
  fixed-suite target evidence with per-kernel scaling and keeps store request
  at the V2 value. Proposal SHA-256
  `11542982c58a28436b924f24ed75c9614c2ec8e17d8e4109387104829cdeb663`; the
  exact proposal and independent review are recorded in the characterization
  directory. Registry v53 validates all evidence paths and hashes and includes
  the round22 proposal. This is a CHIA proposal round, not an optimization
  iteration or a model promotion.
- Next hardware discriminator: after a fresh formal worker preflight and
  storage check, run one bounded batch containing V2, store=0, and load=2/store=0
  on s2102 plus the N24/N48 read-write and direct-store controls, retaining
  complete correctness oracles and per-kernel counter gates. Use a new exact
  contract/stage; do not reuse the consumed round20 stage. Include the load-only
  role only if the bundle fits the worker's safe storage margin. The batch can
  determine whether store=0's prior target failure reproduces and provide an
  interaction result; it cannot alone certify rdcycle semantics or establish
  stock/numerical/final-model aggregate performance. Keep round20 load=2 results
  separate. If target admission is blocked, continue the fixed-suite compiler
  screen and prepare the final stock/numerical/integrated matched batch.

### Round21 direct-strided interaction batch contract (2026-12-08)

- Added the fixed generic-C contract
  `microbench/generic_c_lane_v1/comprehensive-v2-strided-memory-interaction-v1.json`
  for a balanced four-role comparison: Integrated V2, CHIA load-request=2,
  store-request=0, and the combined load=2/store=0 profile. The fixed source
  kernels are direct stores and stride-176 read/write at held-out N=24/48.
- The exact ELF SHA-256 values are V2
  `a8fc40423b7580ef5c19f3826c1e5537249df136ab9ab8725a4a451578a73946`, load=2
  `e1cb3cdcf228347e9516a88ac5ab48da251d5a5c27c26fb8a4550ba8eb6d588b`, store=0
  `c64d295a6037ea4fc78a50954732f679833d400e0839673c8b3d8e97c14b21f3`, and
  combined `9869cf5fbca70562023928d6e46402e27f2b10fab1d49689af28e12f5e6c910a`.
  The bundle contains only those four ELFs and the fixed manifest; bundle
  SHA-256 is `7d02ff8e42ba5809fbb24c72f6c1d15396ef99358dfba67cb7f6092ff5697dff`.
- The manifest SHA-256 is
  `840d318aa9835d7d3f6ef9dd2df4205f9fbaa3e40d73f89aea292b27946b22a8`.
  It binds the original harness/kernel source, local round21 compiler-screen
  record, V2/load/store/combined profiles, fixed case output, trial row order,
  and opposite role orders for samples 0 and 1. The compiled ELFs match the
  prior local compiler screen and each had full-array QEMU passes at VLEN=128
  and 256. QEMU is correctness evidence only.
- Adapter tests validate the exact four-role manifest, complete row arithmetic,
  balanced sample order, and reject missing/extra rows. The complete generic-C
  lane test module passed (130 tests); Python bytecode compilation and
  `git diff --check` passed. This contract has no per-kernel target scaling
  gate: any hardware cycles are exploratory, with no certified cycle claim.
- Source-status admission for completed round20 load-request sample001 was
  fixed narrowly in commit `2905be0ae`; its exact descriptor/README ID is
  retained only for completed-stage provenance. Worker1 and worker2 each
  passed a fresh read-only preflight earlier in this session using temporary
  locks pointed at the already-verified recovered bootbinary copy. Those
  receipts are now stale. Worker1 last reported idle with about 11.2 GB free;
  worker2 was idle with about 4.0 GB free and is not suitable for the broad
  FireSim sync. No stage, image, reservation, or task was created for this
  interaction batch. Refresh worker1 preflight and redo the safe-capacity and
  image-action checks before any stage or dispatch. Keep store=0 explicitly
  exploratory because of its prior worker2 correctness failure.
- The first fresh worker1 preflight stopped at source status, before worker
  contact. Read-only provenance showed the only unretained descriptor was the
  completed, balanced three-way V2 sample001 (`saturn-generic-c-6d573b0e1fae3a3e3bb0ec4f`).
  The descriptor SHA-256 is `e4b854465d32b7a4f2ffcf9218c0b5f03da6972c8666ef16edbd5697cd4c8d51`;
  its plan SHA is recorded in the two-boot report. The private manager record
  has a completed workload receipt, correct/clean-shutdown validation, and
  idle postflight. Public two-boot report binds sample001 cycle summary SHA
  `ecf2d187084693c86b756b5166fa83e0dad702ae55ca2fe8240cd98ae373fb0e` and
  image ID `6d573b0e1fae3a3e3bb0ec4f528fa05a663f020c87e520cadeabe8d4e6a0dcb2`.
  Added only this exact descriptor/README pair as source-status retention, with
  a neighboring-ID rejection check; it remains consumed and cannot be restaged.
  The preflight must now be rerun using the updated exact source-status module.

### Round21 target sample000 result (2026-12-08)

- Worker1 stage `saturn-generic-c-229568f6622a4b02b1c59071` completed one
  locked-rootfs-overlay guest run on the accepted AGFI/driver. The guest passed
  the progress probe, all four roles (`v2`, `load2`, `store0`, and
  `load2_store0`) returned status 0, the full-array oracle passed for each,
  and FireSim exited successfully. The fresh read-only postflight passed with
  worker1 idle and 9,055,211,520 bytes free. Worker2 was not used because its
  earlier free-space reading was only about 4 GB and this batch requires the
  large FireSim sync.
- The private archive contains the complete FireSim result directory/UART and
  run log (SHA-256 `e3d6a0a541b2eef4265ea7c616537efaed7ab13cba0b3ae10906616153cfb72e`)
  and stage receipts (SHA-256
  `19994beff5628efb80f32c887c4f3be66ad975c49bf5d1d0d502c434863fcc12`). The
  sanitized per-sample JSON report is
  `hardware_review/results/strided-memory-interaction-sample000.json` (SHA-256
  `cb7366bd7fa9e756ae25e58dcc8ad9a3d1f6ddaffd75b4eeb03d3837be9b0f02`); it
  preserves all 80 raw role/kernel/trial rows, ELF identities, and receipt
  hashes without private manager paths.
- This is exploratory only: five within-boot trials per kernel/role, but no
  per-kernel scale gate, independent boot repeat, or certified rdcycle
  semantics. The fixed role order is V2, load2, store0, then combined, so
  treatment order may confound the observed differences. Raw-cycle medians
  show request=0 at direct-store N48 around 3.29x faster than V2, while at
  direct-store N24 its speedup ratio is about 0.60 (a regression); the
  combined profile has the same split. Load-request=2 gives about 1.28x at
  `rw176_n48`, with near-neutral results on the other cases. This supports a
  trip/access-pattern interaction, not a global store coefficient. No setting
  is promoted. The fixed sample001 with reversed role order is complete below.
- Added the exact consumed sample000 descriptor/README to source-status
  retention only; it cannot be reused or dispatched again.

### Round21 balanced independent-boot repeat (2026-12-08)

- Sample001 used the same manifest, source, four exact ELFs, and worker1
  platform, but a distinct descriptor/image and reverse profile order
  (`load2_store0`, `store0`, `load2`, `v2`). It completed all four roles with
  status 0 and full-array correctness, then FireSim exited successfully. A
  fresh postflight passed idle at 6,857,101,312 bytes free. The run completion
  receipt has SHA-256
  `1e8ff8d7ec04835ca7008a4b36a8bc8e42b8dcee35d4d1c9414a395e71ecfe32`; the
  postflight is `166d7350760279bba51c6ec840c2469b5e1a2dbf075bbba02ef466811e8edb41`.
- The sample001 sanitized report is
  `hardware_review/results/strided-memory-interaction-sample001.json` (SHA-256
  `e5f9e07e7f8336527ef7a9248093c1f3b7c2131ac70bbc108534e71a3a4f7920`). The
  combined report is
  `hardware_review/results/strided-memory-interaction-two-boot-summary.json`
  (SHA-256 `b2923085b97db1c4b5b3b673a43efe7455cd2ffeb301e978148311c1c24207cc`).
  It binds both sample reports and summarizes all four kernels across both
  independent boots. Private result/UART and stage-receipt archives remain in
  scratch; their hashes are recorded per sample in the JSON reports.
- Reversed profile order reproduces the signal closely: request=0 gives about
  3.29x at direct-store N48, but only about 0.60x at direct-store N24 and
  0.76x at `rw176_n24`; load-request=2 gives about 1.28x at `rw176_n48`.
  Combined request changes retain this trip-count split. This is evidence for
  conditional interaction in the request/entry formulation and against a
  global zero store-request coefficient. The N24 regression must be considered
  with the earlier scalar-IV N23/N24 regression; no profile is promoted yet.
- Both samples remain exploratory timing: the harness validates per-sample
  arrays and uses ordered `fence iorw,iorw`, but it has no per-kernel 1x/2x/4x
  gate, and rdcycle completion semantics remain uncertified. Their within-boot
  ranges and raw rows are retained; do not claim final poster speedups from
  this diagnostic batch.
- Added exact consumed sample001 descriptor
  `saturn-generic-c-5aabf46554292954ab51f82c` to source-status retention only.
  It is not reusable or retryable. Both hardware workers are idle; worker1 has
  about 6.86 GB free after its sync and should be preflighted before another
  stage. Worker2 remains excluded while its lower free-space condition persists.

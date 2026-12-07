# Execution update: round9 whole-model feedback and V2 validation (2026-12-07)

Comprehensive V2 remains the active experimental integrated model; Integrated
CHIA V1 is frozen. The latest matched local interaction check compared the
selected V2 profile and the all-implemented diagnostic profile on one mixed
strided-load plus integer-DIV kernel. The vectorizer estimated 7 vector versus
2 scalar, rejected vectorization in both profiles, and emitted byte-identical
assembly. This is a negative result for this kernel and a reminder that active
formulas do not necessarily produce independent gains when combined.

Round9 CHIA feedback requests a target comparison of the already-built N32
V2 baseline (`e5bb1a6f…98a9b`) and the store-only extra-beat=4 candidate
(`7fb3fd82…2ca8ee`), both QEMU full-array correct. This is a candidate-versus-V2
discriminator; it is not stock GCC and has no target measurement. Store-only
extra-beat changes 13/158 normalized TSVC function streams, but only four
opcode sequences, and `s2102` is unchanged. Do not infer dynamic importance or
performance from this compile-time screen.

Current local validation passes: comprehensive V2 profile tests 12/12,
structural proposer tests 44/44, model/profile/registry validation, and
`git diff --check`. No compiler rebuild, worker preflight, image build, or
hardware dispatch occurred in this checkpoint. All previous worker receipts
are stale. Next: preserve the coherent V2/registry/evidence commit, obtain a
fresh read-only admission before preparing the round9 N32 pair, then feed its
outcome into the next immutable CHIA context. Continue compiler-local and QEMU
work across mechanisms while workers are unavailable. Keep V2 experimental and
preserve stock GCC as the primary final baseline.

# Hardware-aware GCC cost-model plan for the fixed Saturn target

## Execution update: integrated V2 and segmented-load reachability (2026-12-07)

Comprehensive V2 now has a successful local GCC rebuild with 34 configurable cost controls, operation-specific FP and integer formulas, VLEN/DLEN-aware service terms, and separate contiguous/indexed/direct-strided components. This is an executable experimental model, not a validated or promoted model. Preserve V1 and parent profiles for exact replay and ablation.

A segmented NF2 residual-service prototype was integrated as an independently configurable, default-neutral component. A source-exact AoS kernel emits `vlseg2e32.v`, but the profitability consumer currently sees its input fields as ordinary contiguous load records with `group_size=0`; the new grouped lane-load hook is not reached. Values 0, 1, 2, and 64 produced identical normalized cost diagnostics, assembly, and linked ELF, and QEMU correctness passed. This result narrows the blocker: the next implementation must connect the grouped access representation to the profitability cost records before lowering, and define replacement of per-field base costs separately from beat and segment-input work. Keep the current component experimental; do not infer target cycles or validate its coefficient.


## Execution update: integrated V2 calibration after CHIA round8 (2026-12-07)

The executable comprehensive V2 from commit `687e42c5c` is the active
experimental model for whole-model CHIA proposals; Integrated CHIA V1 remains
frozen. V2 keeps independent controls for indexed/direct-strided and DIV/REM
mechanisms, expected VLEN and physical DLEN inputs, integer ALU/multiply group
replacements, per-operation FP replacements, direct-strided control terms, and
an optional contiguous extra-physical-beat term. Its primary profile stays
conservative; the separate all-implemented diagnostic profile is for interaction
and ablation experiments. Segmented operations, register-pressure spill cost,
reduction recurrence/extraction, permutation/transfer synchronization, and
resource overlap remain parent behavior because a reachable, source-grounded
formula has not yet been integrated for those consumers.

CHIA round7's store-only contiguous candidate changed 13/158 normalized
function instruction streams in the matched full-TU TSVC screen, with four
opcode-sequence differences and no `s2102` change. Prior probe QEMU results are
16/16; there is no full-suite correctness or target timing. CHIA round8 therefore
recommended measuring the existing candidate rather than proposing another
coefficient. Its proposal is classified as a revisit and is not a completed
optimization iteration. Keep the store coefficient experimental and do not
promote it from static codegen.

Next V2 work uses matched whole-model controls: same source, flags, and compiler
binary for stock, parent, V1, V2, plus one ablation or candidate at a time. Fresh
worker admission and disk availability are required before staging. Feedback
must report correctness and measurement validity separately from codegen counts
and performance; invalid samples stay visible and are excluded from aggregates.

Status: active research roadmap. Historical procedures and experiment records
remain evidence, not instructions to restart old campaigns. The current
hash-bound research registry is version 22; prior snapshots remain immutable
because historical CHIA proposals cite their digests.

### Final evaluation direction: one integrated model against stock GCC

- The primary result is stock GCC with Rocket tuning versus one frozen,
  integrated CHIA model with Saturn tuning across a fixed mixed benchmark
  suite. Scalar controls explain vectorization profitability; scalar speedup is
  not the headline result. Keep Saturn parent, conventional numerical-only-28,
  Integrated CHIA V1, candidates, and ablations as distinct attribution roles.
- Use three complementary levels: architectural characterization, ordinary-C
  compiler-decision kernels (including DIV/REM and memory mechanisms), and
  original portable-C TSVC. Add realistic SPEC validation only when a model
  yields meaningful, correct codegen differences and platform resources allow.
  Do not compare byte-identical executables or imply performance from assembly
  counts.
- Integrated CHIA V1 is the initial frozen experimental configuration
  (direct-strided entry=8, DIV/REM element=4; all other cost components retain
  Saturn-parent behavior). It is coordinator-composed from prior CHIA proposals,
  not hardware-validated as a complete model and not promoted. Its ablations
  remain available. Do not enable unsupported FP, reduction, width, segmented,
  loop-control, or spill hypotheses just for model completeness.
- Suite v2 fixes comparison roles, calibration/validation/reserved-generalization
  groups, correctness and timing gates, and aggregate reporting. It records
  screened rather than blindly held-out TSVC kernels because the full TU has
  prior compile exposure. Per-category and combined geometric means must use
  only matched, correctness-passing, measurement-valid workloads, with coverage,
  failures, regressions and exclusions reported alongside them.
- A new static full-TU object audit finds six changed function bodies between
  stock Rocket GCC and Integrated V1 (which is instruction-byte-identical to
  the Saturn parent on this TU); the numerical-only profile differs from stock
  in three. This is compiler-local evidence, not correctness or timing. See
  `hardware_review/characterization/integrated-v1-stock-vs-codegen-comparison-20261207.json`.
- CHIA round4's proposed DIV element 4→0 / entry=8 setting exactly matches the
  already evaluated `entry8_ablation` and its mixed-kernel ELF. It is recorded
  as a duplicate candidate, not a new optimization iteration. Registry v22
  adds the missed reverse-parameter alias so subsequent proposals can reason
  from this rejection and avoid repeating the same local codegen result.
- CHIA round5 then proposed the distinct DIV element 4→2 boundary at entry=8.
  The existing GCC build produced the predicted vector body cost 59 (from 91),
  retained prologue cost 17 and scalar iteration cost 9, selected the N=64
  vector loop at a reported threshold of 16, and passed the independent full-
  array QEMU oracle. The resulting kernel instruction stream is identical to
  stock GCC and the existing parent/entry8 vector ELF; Integrated V1 cost=4 is
  scalar. Thus this is a successful local proposal-to-codegen/correctness
  feedback step, but it adds no unique target executable and establishes no
  performance result. Keep cost=2 experimental. Registry-v23 and inventory-v3
  record the evidence and alias.
- Fresh formal preflight now stops before either worker probe because the
  current platform descriptor resolves the base bootbinary to SHA
  `83f55a08…0f4e66` rather than accepted `dbdf30ca…9673eb8`. No worker state
  was queried or changed. Do not build or dispatch until the exact accepted
  copy is restored through the reviewed path and a fresh preflight passes.
- Promotion remains conservative: build and independent correctness, valid and
  repeated target measurements, improvement over stock on relevant workloads,
  acceptable behavior across the frozen suite, held-out generalization, clear
  attribution and no unexplained major regressions. Keep the prior integrated
  version available for rollback. Existing target cycles remain exploratory
  until their per-kernel scaling and completion checks pass.

### Integrated model stage: frozen Integrated CHIA V1 (2026-12-07)

- The project now evaluates whole profiles as well as isolated mechanisms.
  `candidates/saturn-integrated-chia-v1/` freezes a modular first profile,
  the model inventory, parent/stock reference hierarchy, factorial ablations,
  benchmark split, and validation tool. The legacy `saturn-integrated-profile-v2`
  name is preserved; it supplies direct-strided entry=8 plus integer DIV/REM
  element cost=4, with its separate entry-only and DIV-only ablations.
- This is a coordinator-composed experimental model built from earlier
  independent CHIA proposals, not a CHIA-authored integrated proposal. The
  original Saturn parent remains the rolling baseline. Neither the composite
  nor its coefficients are promoted.
- Existing factorial evidence passes local QEMU correctness and attributes
  entry and DIV/REM main effects on separate kernels. The reduction sentinel
  stays byte-identical. A new N64 mixed strided-load plus DIV/REM kernel passes
  an independent full-array scalar oracle in parent, entry8, DIV4, and
  integrated roles. The oracle is a separate RV64GC object compiled with
  external stock GCC and loop/SLP vectorization disabled.
  Parent/entry8 generate the same vector ELF; DIV4/integrated generate the
  same scalar ELF. The traces show a separate 1→17 vector-prologue increase
  from entry8 and a 27→91 vector-body increase from DIV4 against scalar cost
  9, with DIV4 alone crossing the profitability decision. This tests one
  interaction and shows no additive codegen benefit; target performance is
  unmeasured. The recent
  N64 tasks failed in Linux before benchmark entry and add no performance
  result. The exact results and hashes are in
  `hardware_review/characterization/integrated-chia-v1-initial-evaluation-20261207.json`.
- External stock GCC has now been compiled against the direct-strided and
  DIV/REM probes with Rocket tuning; exact driver/cc1 identities and local
  correctness/codegen outcomes are recorded in the V1 evaluation JSON. Its
  source-tree cleanliness is still unverified, and the prior full-TSVC
  Rocket-tune screen used the custom Saturn xgcc. Keep those as distinct
  provenance classes; there is no stock target timing.
- The historical 28-parameter numerical-only compiler profile is now
  recovered and hash-bound. A same-source, same-flags full-TU compile-only
  comparison against external stock GCC records three changed function bodies
  among 158: `s1112`, `s114`, and `s122`; `s122` increases from 8 to 21 RVV
  mnemonics. This establishes a real compiler decision/codegen contrast for
  the numerical-only reference, but not correctness or performance. The
  recovered candidate changes VLS/VLA scalar-to-vector cost 1→4 and generic
  scalar-store cost 1→4. Its explicit Rocket `generic_vector_cost` pointer is
  equivalent to the `NULL` fallback in `get_vector_costs()`, not an additional
  effective change under `-mtune=rocket`. See the new immutable comparison
  suite v2 and
  `hardware_review/characterization/portable-tsvc-numerical-only-codegen-comparison-20261207.json`.
  A separate scaled s122 run preserves runtime n1/n3 and passes its independent
  full-array QEMU oracle for both stock and numerical-only roles. It reproduces
  the 172/8 versus 221/21 static-instruction/RVV-mnemonic contrast; the earlier
  constant-specialized extraction emitted identical kernel text. This is
  harness-modified correctness evidence only and does not resolve the Saturn
  target mismatch. See
  `hardware_review/characterization/portable-tsvc-s122-numerical-only-qemu-correctness-20261207.json`.
  Suite v1 and the frozen V1 CHIA snapshot are not rewritten.
- Calibration kernels have already influenced coefficient choices. The
  reserved generalization set is therefore marked "screened, not unseen" and
  must be frozen before integrated-profile compilation/selection. Keep all
  results visible, aggregate only correctness-passing and measurement-valid
  matched rows, and report parent-relative and stock-relative results
  separately.
- Next: use this profile as a frozen end-to-end compiler configuration; resolve
  the pre-workload Linux mid-instruction-PC fault independently; do not dispatch
  until fresh admission and a justified guest path exist. Add correctness
  validation for the newly codegen-distinct numerical-only TSVC functions and
  prepare matched executable comparisons against stock, Saturn parent, and
  Integrated V1. Extend CHIA's evidence context to consume the
  current integrated configuration, broad results and prior accepted/rejected
  mechanisms rather than only a single mechanism seed. Add subsequent
  candidates as new model versions and preserve ablations/rollback. Do not
  change model defaults until preregistered correctness, target validity,
  repeatability, and held-out criteria pass.

- Integrated-model CHIA follow-up: the proposer now accepts the frozen V1 model
  as an explicit parent and requires a hash-bound snapshot of its configuration,
  full mechanism inventory, evaluation suite, and local results. CHIA proposed
  DIV/REM element cost 4→3 against V1, with the N64 u32-vector/u64-scalar codegen
  prediction. The local candidate exactly reproduces existing N64 element3 and
  element4 binaries and passes QEMU correctness, but the QEMU scale gate fails
  and there is no hardware timing. Registry v18 records the candidate as
  proposed. This is not an accepted integrated baseline update. See the latest
  checkpoint in `SATURN_COORDINATION.md` and the proposal/local-validation
  record under `hardware_review/characterization/chia-integrated-v1-round1/`.
- Follow-up interaction screen: a six-profile factorial (parent, entry8,
  DIV3-only, DIV4-only, integrated V1, integrated V1-div3) ran locally on an
  N64 loop combining two 176-byte-strided loads with unsigned DIV/REM. All six
  pass the independent full-array QEMU oracle. Only two distinct ELFs result:
  parent/entry8 retain vector code; all four DIV profiles emit the same scalar
  code. Thus entry8 changes the recorded vector prologue estimate but not this
  decision, while DIV3 and DIV4 both cross the boundary; lowering DIV cost from
  4 to 3 has no incremental effect in this mixed loop. This is a compiler and
  correctness interaction result, not timing or evidence of additive gains.
  The machine-readable record is
  `hardware_review/characterization/chia-integrated-v1-round1/mixed-kernel-validation.json`.
- The latest source-bound read-only manager preflight is blocked before worker
  checks: the platform lock's `base_bootbinary` resolves to SHA-256
  `83f55a08…0f4e66`, while the accepted artifact digest is
  `dbdf30ca…9673eb8`. No worker task or image operation was started. Do not
  rebind to the mismatched file or dispatch until the exact accepted binary is
  restored through the reviewed path and fresh admission passes. Continue
  local model, TSVC, and architectural work meanwhile.
- A full portable-TSVC translation-unit compile under the same exact custom
  compiler compared parent, entry8, DIV4, integrated V1, and V1-div3. All five
  emitted the same 531,440-byte assembly (SHA-256
  `5bc3abe9…ee895af3`). Entry8 changed 44/717 GCC cost analyses across 10
  kernels but no output code; DIV element costs changed none of the 717
  records. This is reach/no-codegen evidence, not a speed measurement. Raw
  large dumps remain on scratch; the sanitized record is
  `hardware_review/characterization/integrated-v1-portable-tsvc-fulltu-screen-20261207.json`.
  Registry v19 attaches the finding to the relevant mechanism histories while
  frozen Integrated V1 and its historical context snapshot remain unchanged.
- A fresh structured CHIA request bound V1, the new full-TU screen, and registry
  v19, but generated the same DIV element-cost 4→3 proposal as round1. The
  draft passed schema/registry/hash validation, then was rejected in manual
  review because the no-reach TSVC screen does not provide new candidate-
  specific evidence. Registry v20 records this exact repeat and review. Do not
  count it as an optimization iteration; the round1 proposal remains the one
  pending N64 candidate, and CHIA should select a materially different issue
  or wait for relevant target/generalization feedback.
- CHIA's next request incorporated that review and the open-candidate guard.
  It proposed a bounded measurement of the existing mixed N64 vector versus
  scalar codegen profiles (entry8 ablation versus Integrated V1), without
  changing coefficients. Retain this as a target-evaluation proposal, not an
  optimization or promotion. The full-array QEMU oracle already passed both
  roles in the six-profile factorial. Registry v21 records the proposal and
  review; execution still requires restoring the exact accepted bootbinary
  and passing a fresh formal worker preflight.

### Current resume checkpoint: round35 proposal and multi-track continuation (2026-12-07)

- CHIA round35 completed after supported Codex device reauthentication. The
  generated coefficient-boundary proposal (element DIV cost 0→3) passed the
  structural schema, research-registry novelty/relationship check, and exact
  hash binding for its seed and all supplemental evidence. It is a
  proposal-only refinement with target performance direction unknown; do not
  treat it as an implemented optimization. Its immutable registry input was
  v10; current registry v17 records the new proposal without rewriting v10 or
  earlier snapshots.
- Resume DIV/REM with the already compiled N64 mode-crosswalk profiles and
  quotient-class matrix. The separate N64 fixed contract and bundle have now
  passed local intake; all five unique ELFs pass QEMU correctness, while all
  QEMU scale gates fail and emit no rows. Target measurement remains pending.
  The contract's current wrapper has a global counter-work scale gate plus
  per-kernel fences/readbacks and post-oracles, not a per-kernel scale gate;
  any passing target rows therefore remain exploratory. Obtain a fresh formal
  preflight before staging and preserve all failed gates. Improve the timed
  harness to add per-kernel 1x/2x validity before certifying performance, then
  extend the same controlled comparison to held-out longer trips and quotient
  classes without reusing N8/N256 stage IDs.
- Continue other streams in parallel: the counter/fence audit; FP pipelined
  arithmetic versus iterative FP divide; reduction recurrence/finalization;
  scalable-width/LMUL/tail profitability; scalar/vector loop-control and
  s2102 N23/N24 regressions; contiguous, indexed, strided and segmented memory;
  portable TSVC screening and the outstanding s122 diagnostic; registry
  persistence and eventual integrated-model ablations. Consult the detailed
  prior checkpoints below before preparing experiments, and do not repeat
  completed measurements without a falsifiable reproducibility question.
- Both workers also passed fresh read-only preflight at 04:06:43–04:06:45 UTC
  after the exact accepted bootbinary copy was rebound by path in temporary
  manager-only lock copies (all artifact hashes unchanged). They were idle
  with 31,044,210,688 and 10,592,296,960 bytes free. See
  `hardware_review/characterization/worker-readonly-preflight-round35-refresh-20261207.json`.
  These 300-second receipts authorize no stage or task and are now stale;
  refresh immediately before future worker use.
- Subagent execution remains blocked by a malformed historical session
  metadata record. Avoid repeated spawn attempts; interleave local analysis
  until the host is safely restored. Keep storage on scratch and preserve
  accepted platform artifacts.

### Current resume checkpoint: longer-trip DIV/REM local sensitivity (2026-12-07)

- Reused the exact recorded `g1b306039a-saturn-divrem-clean` xgcc/cc1 and
  ordinary-C quotient-class kernels to screen N=64, 128, 256, 512, 1024 and
  4096 with `int_div_element_cost` 0–4. Cost 0/1/2 retained all four u32/u64
  DIV/REM loops as RVV; cost 3 retained u32 but scalarized u64; cost 4
  scalarized all four through N=4096. The c=3 cases at N=64/256/4096 and c=4
  at all N are local code-generation evidence, not timing.
- N=64 and N=4096 correctness subsets for costs 0/3/4 passed the probe's
  full-array scalar oracle under QEMU. No target cycles were collected. This
  does not establish that scalar division wins at long trips; it shows that
  the current per-vector-operation surcharge does not recover vectorization
  as N grows in this kernel. Keep coefficients exploratory.
- Machine-readable record:
  [`DIV/REM trip-count sensitivity`](hardware_review/characterization/divrem-tripcount-cost-sensitivity-local-20261207.json)
  and raw compiler artifacts remain privately archived. Registry v10 adds this
  evidence without promoting a coefficient.
- The s122 failure reporter now emits first mismatch indices and FP32 bit
  patterns to inherited stderr after the timed region. Role kernel objects
  match the prior target artifacts byte-for-byte; scalar, stock and Saturn
  roles all pass locally under QEMU. This does not explain the prior eight
  Saturn target mismatches and no target task has been started.
- Next: obtain approval for removal of the separate 40-session completed-agent
  archive originals, then recover home space. Keep worker2 idle until storage
  is adequate. After fresh worker1 preflight, collect the new s122 failure
  detail in a distinct stage and prepare long-trip DIV/REM hardware evaluation
  with per-kernel scaling and independent-boot controls. Continue width/LMUL,
  FP/reduction and CHIA work in parallel.

### Current resume checkpoint: quotient-class codegen and CHIA rejection capture (2026-12-06)

- The ordinary-C quotient-class probe is QEMU-correct at N=12 and N=128.
  Parent GCC vectorizes all four u32/u64 DIV/REM loops; element-cost=4
  scalarizes them at both trip counts. Each function receives runtime pointers,
  so all five quotient classes share the same compiler decision. This reveals
  a real codegen sensitivity, not target performance or a data-aware model.
- The probe was linked without the unavailable static C runtime using a tiny
  Linux syscall entry shim. The accepted target worker has not run it. A later
  hardware contract needs per-kernel scaling and balanced execution order.
- CHIA round34 failed registry validation and its draft was dropped by the old
  proposer. The failure is recorded; the proposer now preserves rejected drafts
  privately with hash and evidence bindings. No invalid proposal is treated as
  accepted. Registry v9 records the local codegen screen.
- See
  [`quotient-class screen`](hardware_review/characterization/divrem-quotient-class-local-screen-20261206.json)
  and the round34 attempt record for exact limitations.

### Current resume checkpoint: DIV/REM consumer and CHIA feedback (2026-12-06)

- The new GCC audit confirms the vector-only DIV/REM hook and likely lane
  capacity calculation; scalar operations remain on generic cost. It does not
  support translating measured cycles to GCC cost units or using runtime
  quotient distributions that GCC cannot know. See
  [`DIV/REM GCC cost consumer`](hardware_review/characterization/divrem-gcc-cost-consumer-audit-20261207.md).
- CHIA round33 used this evidence but repeated the prior element-cost 0→4 as a
  measurement retest. Review records no new structural/numeric change. Registry
  v8 adds that outcome and the audit; v7 is the exact registry snapshot cited
  by round33.
- Measurement review supports vector drain at `fence` for the recorded RTL
  pins because the Rocket fence interlock waits for Saturn vector backend busy.
  Netlist-to-source binding and per-kernel scaling remain uncertified.
- Current worker receipts are expired. Do not dispatch until fresh admission,
  storage, and a correctness-ready fixed-width quotient-class batch pass.

### Current resume checkpoint: divider architecture, target admission, and model scope

- The accepted pinned source configures scalar Rocket division with
  `divEarlyOut=true`; Saturn's vector iterative divider uses one 64-bit
  `MulDiv` with `divUnroll=1`, `divEarlyOut=false`, and per-element issue/write
  backpressure. This is a plausible hardware basis for the N12 scalar/vector
  difference, but generated-netlist correspondence to the accepted AGFI is
  not established. See
  [`divider source audit`](hardware_review/characterization/divrem-scalar-earlyout-source-audit-20261207.json).
- The N12 “full-width” single-divide operands produce quotient 0 for every
  element, while the small-divisor case has a substantially wider quotient
  class. Thus width and quotient-work were confounded. The two-boot result is
  exploratory and the old counter gate was a separate scalar loop; it does not
  certify per-kernel vector completion or scaling.
- CHIA round32 proposed a bounded retest of the existing element-cost 0→4
  coefficient with per-kernel scaling and balanced order. Review retains it as
  a measurement retest only; the proposal's `performance_direction=improve`
  is unsupported as a new prediction. Do not repeat the N12 pair until a
  validated result boundary is established. Registry v6 records the proposal,
  its review, and the quotient-class limitation.
- Round31's dynamic-LMUL spill proposal is outside the standard evaluation
  flags: `-mrvv-max-lmul` is m1, and GCC only calls the unexpected-spill
  heuristic for dynamic max LMUL. A synthetic dynamic-LMUL high-live case
  spills, but it does not show that the likely-width hook caused the spills.
  Keep the width hook unchanged until a one-variable counterfactual reaches
  the standard decision path.
- Fresh read-only manager preflights passed for both workers at 2026-12-06
  20:18 UTC. Both were idle with the accepted AGFI and driver. Worker1 had
  33.24 GB free; worker2 had 4.15 GB free and is below the lane's usual image
  staging margin. These receipts expire after 300 seconds and do not authorize
  any dispatch. Raw receipts are archived privately under
  `/scratch/trazzaque/Corey/worker-preflight-resume-20261206/`; the sanitized
  record is
  [`worker preflight`](hardware_review/characterization/worker-readonly-preflight-20261206t2018z.json).
- Home remains critically full (114 MiB free); the targeted `.cache` and
  `.local/share` directories together contain only about 36 KiB. No session,
  research, or compiler artifact was deleted. Scratch has about 13 GiB
  available. The previous completed-subagent archive and pending archive are
  separate; do not remove additional originals without the specific approval
  already recorded for the exact 210-file list.
- The old code-mode host process is still alive but its `/proc/<pid>/exe`
  points at an NFS `.nfs*` path from the older VS Code extension. A
  `codex-code-mode-host` executable exists in the newer extension directory.
  No active agent state was modified and the host was not restarted. Use one
  bounded fresh delegation attempt only after checking the active session
  owner; do not kill or replace the running host during this research session.
- Next compiler/hardware question: construct a quotient-controlled DIV/REM
  matrix at fixed width (q=0, q=1, and several quotient bit-length classes),
  with DIV and REM, signedness and dependency controlled; include longer held
  out trip counts. Before dispatch, establish per-kernel 1×/2×/4× scaling and
  an observable completion dependency, then refresh worker admission and use
  worker1 only unless worker2 storage is recovered safely.

### CHIA persistent research-state gate (Dec 6, 2026)

CHIA structural proposals now have an optional, hash-bound mechanism registry:
`hardware_review/characterization/saturn-research-registry-v2.json`. Registry
snapshots are immutable once referenced by a proposal; v1 remains preserved
because the round26 proposal binds its digest. The registry records canonical
mechanism keys, exact numeric settings, implementation/evaluation status,
negative results, known aliases, and hashes for evidence. Registry-backed
proposals must classify novelty (new mechanism, refinement, generalization,
replication, or revisit) and cite related IDs where appropriate. The validator
rejects known keys, curated aliases, and exact parameter updates labeled new,
while permitting evidence-grounded revisits. Alias matching is deliberately
curated and conservative, not a general semantic solver; human review remains
required. Future work should evaluate whether this persistent state reduces
duplicate CHIA proposals without suppressing useful generalization.

Round26 is the first proposal generated through that gate. CHIA proposed an
entry-cost-16 rule conditional on compile-time `N<=16`; the review retained it
as a refinement hypothesis but blocked implementation because the step rule
has no architectural justification for dropping a fixed setup charge at
`N>16`, has no target timing, and has not tested adjacent counts. It remains a
proposal, not an optimization result. See
[`round26 proposal and review`](hardware_review/characterization/chia-registry-followup-round26/).

### s127 NF2 segment-cost sensitivity result and CHIA follow-up (Dec 6, 2026)

The round10 proposal was tested in an isolated scratch GCC clone. Its aggregate NF2 rule preserves the ordinary memory base charge for each field and applies the `segment_permute_2` surcharge once to a complete group. The full original portable TSVC dump has 568 vector-store records; exactly the two records at source line 540 change from cost 2 each to cost 1 each. The SLP path is reachable (`count=2`, `group_size=2`); an initial non-SLP-only guard missed it and was removed from the final isolated candidate. The final gate also requires GCC’s aligned-access predicate; it includes the reached s127 SLP records. The full-TU assembly remains byte-identical. Standalone s127 forms at N=1,2,3,4,8,12,16,24,32,48,64 likewise have byte-identical parent/candidate assembly. This is a negative profitability/codegen result: do not use hardware time for identical executables and do not promote the group coefficient from this evidence. The source-trace arithmetic is correct, but the predicted s127 boundary did not occur.

The next two CHIA calls repeated existing candidates: round11 re-proposed direct-strided request=2 for known trip<=16; round12 re-proposed DIV/REM element cost 0→4 at N=12 (and returned a schema-invalid parameter map). Both drafts and rejection reviews are retained. Improve proposal context before another call: provide the exact previous proposal and outcome and require a different mechanism with an exact reached GCC cost record and a predicted codegen boundary. The immediate candidate should come from an untested width/LMUL/DLEN or reduction mechanism, not another request coefficient or the completed N12 element=4 test. Machine-readable screen and review are in `hardware_review/characterization/indexed-lowering-scope-20261206/`.

### Full portable-TSVC indexed/strided lowering reach screen (Dec 6, 2026)

The existing original portable TSVC full-TU compiler dump and assembly were
reused to check CHIA round9's claim that the broad generic gather/scatter cost
category may be charging non-indexed lowerings. In this exact compile, the dump
contains no `vector_gather_load` or `vector_scatter_store` cost records. It does
contain explicit indexed setup/request records in native gather/scatter kernels
and explicit entry/request/issue records in direct-strided kernels; assembly
shows `vluxei64.v`/`vsuxei64.v` and `vlse32.v`/`vsse32.v`, respectively. Thus
round9's proposed misclassification is not demonstrated for this TSVC build,
and no classifier patch is justified from current evidence. Other GCC callers
remain unexamined. The source/compiler/output identities and bounded counts are
in the [`full-TU reach screen`](hardware_review/characterization/indexed-lowering-scope-20261206/portable-tsvc-full-tu-reach-screen.json).
Counts in an optimization dump are not dynamic execution frequencies.

Recent CHIA feedback also exposed proposal-context failures: round7 repeated a
prior loop-control proposal omitted from its context, and round8 proposed a
reduction transfer cost already represented by `vec_to_scalar` despite a
previous sensitivity test with no codegen change. Preserve both proposals and
reviews as evidence; the next proposal packet must include proposal history and
explicitly reject already-tested non-sensitive knobs. Neither finding warrants
a hardware run. Local reviews are in the indexed-lowering characterization
directory; no current worker preflight is valid for dispatch.

### CHIA round10 segmented-store group-cost hypothesis (Dec 6, 2026)

The full TSVC `s127` dump/assembly supplies a concrete reached NF2 segmented
store. CHIA proposed preserving the ordinary vector-store base cost for both
fields while accounting for the `segment_permute_2` surcharge once per complete
aligned, non-SLP group. At `add_stmt_cost`, test the exact transformation
`count * (base + p2)` to `count * base + (count/group_size) * p2` only when group
metadata is valid and count divides exactly; all other paths keep parent
behavior. The s127 trace has count=2 and group_size=2, predicting 3 instead of
4 cost units. This is a candidate representation, not a hardware-to-GCC-unit
conversion. It is approved only for an isolated source experiment. First
establish the adjusted trace, codegen/profitability boundary, and correctness;
only changed, correct code merits target time. The exact proposal/review and
trace are in the indexed-lowering characterization directory.

### CHIA round5 direct-strided entry=12 local screen (Dec 6, 2026)

CHIA proposed entry-cost=12 as a numeric sensitivity point between the
previously screened 8 and 16 settings. The existing GCC build recorded one
12-unit prologue entry per direct-strided load/store stream; a read-modify-write
loop retained separate load and store entries. At stride 176, N=24 and N=32
RMW loops compiled scalar, while N=48 remained VLA vector code. Direct-store
controls were scalar. A freestanding full-array correctness harness passed
under QEMU at VLEN256 for entry costs 0, 8, 12 and 16. The exact compiler,
assembly, vectorizer-dump, and ELF hashes are in the
[`entry=12 local record`](hardware_review/characterization/direct-strided-entry12-local-correctness-20261206.json).
This is compiler-decision and functional evidence only: no FireSim timing was
collected, and no performance conclusion follows. Keep entry=12 unpromoted and
avoid further same-family hardware runs. The next CHIA iteration should use
this boundary evidence while selecting a distinct arithmetic, reduction,
width, or loop-control question with held-out TSVC coverage.

The corresponding CHIA proposal and review are
[`round5 proposal`](hardware_review/characterization/saturn-proposal-20261206t153208z-d35441da.json)
and [`round5 review`](hardware_review/characterization/proposal-review-20261206t153208z-d35441da.json).

### s2102 repeat and shared-request-cost evidence update (Dec 5, 2026)

The store-request0 s2102 target result remains exploratory: one parent-first
boot measured 197,276,028 versus 38,018,730 target `rdcycle` counts, with both
full-array oracles passing. Stock Rocket and Saturn-parent use the exact same
parent ELF for this source/flag set. A new fixed reverse-order contract repeats
the exact parent (`3133b17c…c32e83`) and store-request0
(`f762919c…df91d`) ELFs with store-request0 first; local QEMU and the full
oracle pass. This controls order in a new boot but does not add a counter-scale
gate, so cycles remain exploratory pending the separate scaling/completion
validation. Do not broaden store-request0 globally based on this one kernel.

CHIA's follow-up proposed charging common scalar/vector store demand in both
profitability alternatives. The actual GCC rule is
`saving_per_viter = scalar_single_iter_cost * assumed_vf - vec_inside_cost`;
for this s2102 dump, `1*8 - 8 = 0`. Canceling an equal demand term from both
sides leaves equality and cannot make the loop profitable. A viable revision
must instead explain a non-common residual (for example vector request
grouping/service versus scalar request service) from source-grounded hardware
behavior, retain genuine entry/issue costs, and keep loads/indexed memory as
negative controls. Matching access counts alone does not establish equal
latency or throughput. See the source-linked
[`shared-demand algebra audit`](hardware_review/characterization/s2102-store-request-pilot-20261205/shared-demand-algebra-audit.json).

The reverse-order fixed contract and exact staged-only descriptor retention
are prepared but have not yet been staged or run. Worker 1's last formal
preflight expired; worker 2 has one exact untracked s000 descriptor whose
bound stage plan says staged-only and unconstructed. See the live
[`coordination checkpoint`](SATURN_COORDINATION.md) for the current gate.

### CHIA-derived direct-strided store-request split (Dec 5, 2026)

CHIA follow-up proposal `saturn-proposal-20261205t152447z-208fcce2` identified
that GCC has separate direct-strided load/store request records, while the
Saturn hook applies one shared request multiplier to both. The bounded
structural candidate introduces a store-only multiplier defaulting to 1,
preserving parent behavior, and routes only the store request record through
it. First screen the default-parity profile against the parent, then vary only
the new coefficient on s2102 and direct-strided store controls; use strided
loads and indexed accesses as negative controls. The motivating s2102 sample
is exploratory and is not evidence for a global store-cost reduction. Build,
cost-trace, codegen, QEMU and hardware gates remain pending; no model value is
selected yet.

### Evidence update: original portable-C s31111 target pilot (Dec 5, 2026)

The standalone original-C s31111 diagnostic now completed one paired scalar /
stock-autovectorized FireSim pilot. Both roles passed the full-array oracle and
cleanly shut down. Target cycles were 2,977,835 scalar and 1,898,527 stock in
fixed scalar-then-stock order, or 36.24% fewer cycles for stock in this single
sample. This is a useful execution and measurement-path datapoint, not a model
improvement or confirmed performance result: Saturn-tuned and stock ELFs are
identical, there were no repeats/order balance/scale gate, and the wrapper's
cycle boundary remains uncertified. QEMU cycles are not used. Full identity,
assembly summary, raw-receipt hashes and limitations are recorded in the
sanitized [`s31111 target-pilot record`](hardware_review/tsvc-rvv-pilot/original-portable-s31111-target-pilot-20261205.json)
and live [`coordination state`](SATURN_COORDINATION.md).

The exact s2102 worker-2 descriptor source-status issue has been resolved
through the narrow exact-path retention mechanism. Fresh read-only preflight
passes on both workers; do not reuse the consumed s2102 stage. The former
archive transfer is no longer active. Continue broad original-C TSVC coverage
and CHIA-driven model iteration rather than treating this single result as a
milestone that completes the campaign.

### Standalone original-C s2102/s31111 extension (Dec 5, 2026)

The original portable seven-ELF s000/s111/s112 diagnostic completed on worker
2 with all seven main-entry, kernel, full-array-oracle and clean-shutdown gates
passing. Its single cycle sample per role is not a valid performance estimate.
The preceding worker-1 status-126 attempt remains unresolved: its
`progress_init()` could return 126 on a failed `open()`, but the failed run did
not record the configured-path open return/errno and did not independently
rule out an `exec` failure. The successful worker-2 batch configured
`/proc/self/fd/2` and opened it as fd 9; its separate `/dev/console` check found
a writable character device (0660 root:root) with a successful append-open.
Those later observations do not determine the old failure's cause.

Two further standalone extractions now contain only original portable C kernel
bodies and required support, with no suite selector or explicit RVV reference
intrinsics. Their progress writers use inherited stderr directly, so a missing
progress device cannot prevent benchmark entry. A host-only correctness
execution without `SATURN_PROGRESS_DEVICE` passed for both; this is harness
validation, not RISC-V correctness or performance evidence.

For s2102, a locally fixed contract and bundle bind the scalar/parent alias
and the Saturn request-cost-zero candidate. The former ELF is
`3ad88799…d87a741`; the candidate is `dff1c8e5…b50fd5b1` and emits a
strided `vsse32.v` (VTYPE e8,mf4, AVL 256). The full oracle checks 65,536
matrix entries against identity. The diagnostic sets ntimes=256 so the
original `100*(ntimes/LEN2)` formula executes 100 sweeps rather than the
upstream 78,100; report this bounded input/harness change explicitly. The
fixed manifest SHA is `658b0d03…a18902` and local intake verification passes.

**Evidence update, Dec 5, 2026:** Both s2102 ELFs passed QEMU and one guarded
worker-2 target pilot. On that single ordered run, scalar completed the 100
sweeps in 197,275,789 target cycles and the Saturn direct-strided
request-cost-zero ELF completed them in 37,961,194 cycles; both passed the
65,536-element identity oracle. This is an exploratory result only: no repeat,
order balance, or counter-scale gate has yet validated the timing protocol.
See the machine-readable
[`s2102 target pilot`](hardware_review/tsvc-rvv-pilot/original-portable-s2102-target-pilot-20261205.json)
and current state in [`SATURN_COORDINATION.md`](SATURN_COORDINATION.md).
The s31111 standalone scalar and stock ELFs both exited 1 under QEMU before
their progress or result records; no target stage was attempted for s31111.

For s31111, local screen confirms stock and Saturn aliases while scalar-only
is distinct; the vector body uses eight loads, seven vector adds, one
unordered reduction and scalar extraction. Its full source/result oracle is
host-validated, but this diagnostic still needs a strict fixed-contract parser
for its scalar result before packaging.

See [live execution state](SATURN_COORDINATION.md) and the sanitized
[`s2102/s31111 local screen`](hardware_review/tsvc-rvv-pilot/original-portable-s2102-s31111-local-screen-20261205.json).
Fresh manager/worker admission is pending: at 04:58 UTC no FireSim task was
visible, but an SSH archive transfer from a remote worker was still in flight,
and worker 1's source-status mismatch is unresolved. Do not create a stage
until the transfer completes and a fresh formal preflight passes. Home has no
free space; a subagent spawn attempt could not persist, so continue locally
without deleting session, research, or build data.

### Original portable-C TSVC multi-kernel diagnostic (Dec 5, 2026)

The new fixed `tsvc-original-portable-batch-v1` contract packages separate
standalone original-C executables for s000 scalar/stock, s111 scalar/stock,
and s112 scalar/stock/Saturn. No TSVC-RVV selector or explicit RVV reference
code is linked; each role has ordered guest progress markers and a full-array
post-timing oracle. The exact seven-ELF private bundle passes local manifest
verification and all 79 generic-C lane tests. Manifest SHA-256:
`6b2fac635bdc77ce034185466fadd328b7beafdb54ba2054b48234711e427f67`.

This batch replaces the pending single-kernel s000 sample009 image-only stage;
that stage remains preserved but is not authorized for dispatch. Prior target
evidence includes one successful original s000 image and several pre-workload
Linux panics, but every cross-worker case used a different rootfs hash. The
failure is therefore not yet classified as image-specific, worker-specific,
or environmental. The next diagnostic should run one fresh multi-kernel
image on both workers under fresh independent admission, ideally with an
identical rootfs hash. See
[`original-portable-tsvc-batch-local-20261205.md`](hardware_review/tsvc-rvv-pilot/original-portable-tsvc-batch-local-20261205.md)
for identities, limitations, and the staged gates. No hardware task has been
dispatched for this batch as of this checkpoint.

### Original portable TSVC s000 diagnostic (Dec 4, 2026)

To separate the TSVC-RVV harness from the underlying benchmark code, the
original portable-C TSVC archive was retrieved from its Internet Archive
capture (archive SHA-256
`16eab09e049c397c8f8f8ec1ac00df0e620c185b82c7549ea8e59de71506d785`). The
archive's original s000 is the simple, no-dependence loop `X[i] = Y[i] + 1`
over 32,000 floats, repeated `2 * ntimes`. A standalone extraction now contains
only that loop, its original initialization values and no-op `dummy` call; it
has no suite selector, unrelated kernels, or explicit vector reference code.
The original license and archive/source hashes are retained in the fixed
contract `microbench/generic_c_lane_v1/tsvc-original-s000-v1.json`.

Two distinct ELFs were built from matched kernel/support sources: scalar GCC
with loop and SLP vectorization disabled, and stock Rocket-tuned GCC
autovectorization. Full-array QEMU correctness passes with hash
`72cd2ffe2c0e38af`; QEMU cycles are discarded. Disassembly shows no RVV
instructions in scalar and `vle32.v`/`vfadd.vv`/`vse32.v` in stock. The Saturn-
tuned ELF is byte-identical to stock, so its target duplicate is omitted.
This identifies s000 as a clean diagnostic kernel but is not a Saturn hardware
result and does not yet explain prior TSVC-RVV selector mismatches or timeouts.
The standalone build/role outputs and QEMU transcripts are retained privately
under `/scratch/trazzaque/Corey/tsvc-original-s000-build-20261204/`.

The fixed original-s000 contract is staged and worker 1 passed fresh
read-only preflight, but image construction is currently blocked. FireMarshal's
normal build graph marks the accepted `br-base.img` for rebuild because seven
previously recorded base-workload dependencies were removed. The trigger
`make -q` check is a no-op, but that does not make rewriting the base rootfs
safe. Do not invoke the normal `marshal build -I` action graph for this stage.
Instead, add and test a narrow image-only builder that copies the exact locked
`br-base.img` into a new workload-specific image, applies only the staged
overlay, and has no base/trigger/compiler/kernel/driver/SDK/FPGA targets. Bind
the builder identity and accepted base-rootfs hash into a fresh unique stage;
then verify the output image, obtain a fresh preflight and run one paired
scalar/stock pilot. Do not modify or reuse the already-installed stage.

Require guest progress through oracle-pass and clean shutdown; do not infer
workload completion from simulator heartbeat. If the original kernel succeeds
while TSVC-RVV's harness fails, expand a few original portable kernels using
the isolated harness. Keep TSVC-RVV as the standardized evaluation suite until
target execution and broader comparable kernel coverage justify a switch.

### Original portable TSVC standalone kernels (Dec 5, 2026)

The standalone original-source path now includes s000, s111, and s112. Each
executable contains one original C kernel, its initializer and no-op dummy,
and an independent post-timing oracle; no suite selector or explicit RVV
reference is linked. The scalar role disables GCC loop/SLP vectorization;
stock and Saturn roles compile the same ordinary C body with autovectorization.
Original s000 completed an exploratory hardware sample on worker 2; s111
failed before user workload entry during Linux startup; s112 currently has
QEMU correctness and codegen evidence only. Do not treat QEMU cycles as
performance and do not use these results alone to replace TSVC-RVV as the
standardized suite.

The TSVC-RVV selector discrepancy is not explained by missing or wrong generic
runner argv: the UART shows the exact manifest command, source selection uses
exact name matching, and QEMU selects only the requested pair. Saturn reports
extra kernels after the requested primary/reference pair; the mechanism
remains unresolved. Its prior "scalar" role also contains explicit RVV
`_ref` functions, so it is not a true scalar-only baseline. Use standalone
original C for isolated decision experiments while keeping TSVC-RVV's selector
and runtime issue as a separate investigation. See
`hardware_review/tsvc-rvv-pilot/original-portable-tsvc-s112-local-20261205.md`.

### Bounded TSVC validation batch checkpoint (Dec 4, 2026)

A fixed batch now covers original `s000`, `s112`, and `s122` plus each explicit
`_ref` selector under scalar, stock-tuned, Saturn-tuned, and profitability-
bypass roles. The guest harness adds only `/dev/console` progress markers at
main entry, after initialization, around the selected kernel/reference, and at
main completion. Original kernel bodies, compiler vectorization decisions,
input seed, ISA/ABI, compiler flags, array extent, and iteration count remain
fixed. The patch, admitted ELFs, and correctness rules are hash-bound in the
generic-C manifest.

All 12 exact marker-enabled executables passed QEMU functional screening and
the ordered kernel/reference marker check. This is not target performance
evidence. QEMU showed role-dependent checksum accumulation because the TSVC
`sum1d` helper is scalar in the scalar role and vectorized in the auto-vector
roles; the observed max cross-role drift is 6.63 ppm. The batch freezes a
checksum oracle for each role, requires exact primary/reference agreement
within each role, and bounds cross-role variation at 10 ppm. This screening
rule is explicitly weaker than full-array equivalence; report the limitation
and preserve all per-role outputs.

No target stage was installed or dispatched at this checkpoint. Manager
process inspection showed no active FireSim task, but the last worker idle
receipts are stale; formal fresh preflight and exact source-status admission
remain mandatory before any worker mutation. Use the short generic-C path and
progress markers; do not retry the old multi-hour TSVC stages unchanged.

The selected kernels were chosen after the existing full static screen, so
they are validation cases, not held out. The split remains frozen in
`TSVC_EVALUATION_SPLIT_20261204.json`. A numerical-only 28-parameter control is
not included in this four-role batch because no exact matched candidate/build
was admitted; do not infer comparison with numerical-only tuning from these
roles. Add that role only as a separately hashed, correctness-screened bundle.

### TSVC-RVV primary evaluation and entry-cost result (Dec 4, 2026)

TSVC-RVV at pinned commit `70718d5eaf03e8112be95d1f7439f81278f13881` is now
the primary calibration/validation benchmark. Use the existing source checkout,
full-suite compiler screen, role binaries and QEMU checks. The initial
additional-kernel screen ran original `s000`, `s1111`, `s112`, `s122`, and
`s31111` plus their `_ref` selectors under QEMU for scalar, stock, Saturn and
bypass roles; all primary/reference pairs and cross-role checksums matched.
QEMU counters are not timing data. The sanitized result is
[`first-kernel-qemu-screen-20261204.md`](hardware_review/tsvc-rvv-pilot/first-kernel-qemu-screen-20261204.md).
The split is recorded in [`TSVC_EVALUATION_SPLIT_20261204.json`](TSVC_EVALUATION_SPLIT_20261204.json):
s114/s2102/s31111/s116 are previously exposed calibration kernels; s000/s1111/s112/s122
form the first validation set; s242/s4115/s323/s313 are held out from target
calibration. Because the full static screen already exposed the suite, held-out
means no target timing/coefficient use after the split, not unseen source or
compiler diagnostics. Do not manually vectorize evaluation kernels.

The matched `direct-strided-entry16-eval-v1` pilot has now completed on two
independent FireSim boots. It passed correctness, clean shutdown, idle postflight
and the target 1x/2x/4x scaling gate on both. For stride-176 read-modify-write,
entry=16 reduced raw target-counter medians by 20.7% at N=32 and 19.6% at N=48
versus entry=0; entry=8 was respectively 4.0% and 2.8% slower. Direct-store
controls stayed near parity. This is a reproducible exploratory target-cycle
signal, not a final performance claim: the role order was fixed, the kernels
are small/hot-cache, and runtime counter inhibit plus all completion semantics
are not fully certified. Entry=16 remains a candidate, not an integrated
coefficient. CHIA's evidence-bound follow-up proposes N=40 and reversed-order
falsifiers; coordinator review adds a different stride/access pattern and
requires it to be evaluated against TSVC before promotion. See the two-worker
result JSON/Markdown and CHIA proposal review in characterization records.

Next target batches should sample the frozen TSVC validation set in short,
correctness-gated runs, beginning with kernels whose existing codegen and
reference checks pass. Add guest-side kernel start/completion markers where
needed and CPU-tick progress for bounded diagnostics. Do not treat FireSim
heartbeat as workload execution. Retain raw cycles and explicit completion
oracles, report all kernel failures/exclusions, and postpone suite-level speedup
claims until the cycle boundary is validated and coverage is adequate. Compare
original stock, Saturn parent, the exact 28-parameter numerical-only control,
and the structural/numerical CHIA candidate under matched ISA/ABI/flags/input/
iteration conditions; omit byte-identical aliases rather than rerunning them.

### Application feedback and entry-cost follow-up (Dec 4, 2026)

Corrected-tune NAB and MCF parent/integrated-V2 builds are now locally
correctness checked. For each application, the parent and integrated
executable are byte-identical. NAB's entry coefficient changes 23 vectorizer
cost records but crosses no profitability decision; DIV element costing has
no observed effect on the test input. MCF's large pbeampp arc scan is
profile-hot in an existing diagnostic, but GCC cannot derive its trip count,
so these coefficients do not reach the decision. The MCF profile is not
fully input-bound and is directional only. Do not spend application target
cycles on byte-identical roles. Return to these applications after a distinct
compiler decision is demonstrated, with exact candidate provenance admitted.

CHIA's first Dec 4 follow-up repeated entry 0-to-8 and overstated the trip
counts supported by its cited target artifact. That citation and novelty
failure were fed back as evidence. Its second response revised to entry 8-to-16
for the local N32/N48 boundary, while explicitly acknowledging the N32 risk
and lack of entry16 target data. Keep entry16 exploratory and test it only in
a fresh matched N32/N48 comparison, retaining N24/direct-store controls and
counter-scale/completion gates. This remains numerical calibration of an
existing structural cost category; it is not a new structural contribution.
The proposal and both reviews are in the Dec 4 characterization records.

The fixed `direct-strided-entry16-eval-v1` candidate now includes N24/N32/N48,
entry=0/8/16 roles, direct-store controls, full output oracles, and an explicit
target-only 1x/2x/4x counter-scale gate. Local QEMU correctness passes for all
roles at VLEN=128/256, but QEMU fails the timing gate and emits no rows. The
candidate is ready only for a fresh reviewed stage/preflight; no target data
exist yet. Treat a target gate failure as correctness-only evidence and keep
the coefficient exploratory until repeated/held-out target measurements.

### Near-term experimental priorities (Dec 4, 2026)

#### Application role tune/provenance gate

The MCF application audit found that prior bundles labeled Saturn parent and
integrated V2 were built with `-mtune=rocket`. In GCC 15.1, the memory and
other Saturn-only cost hooks are selected only when `riscv_saturn_tune` is
true, which requires `-mtune=saturn-refv256d128`. Those old bundles therefore
do not test the Saturn cost model and must not be compared as such. Preserve
their failed stage records and artifacts, but classify them as invalid for
Saturn application evaluation.

A new MCF test executable built with the explicit Saturn tune is QEMU-correct
on the exact official input and references. Its integrated-V2 ELF aliases the
corrected parent byte-for-byte. Before hardware use, produce and admit a new
strict schema-2 bundle that binds the exact tune, compiler snapshot, model
patch set/profile and validation records. Do not weaken the bundle verifier or
manufacture a review status. The static instruction/vector-dump counts are not
a substitute for dynamic hotness or measured performance.

Strict local intake currently accepts the stock and numerical-only MCF control
bundles, but not the corrected Saturn candidate: the retained model review
status is `independent-source-review-passed`, whereas schema-2 admission
requires `approved` bound to the exact composite model patch. Until that review
and package exist, do not stage the corrected candidate. The two hardware
workers passed a fresh read-only preflight at 16:08 UTC and remain unused by
this application checkpoint; their 300-second receipts are not standing
authorization for later stage or dispatch operations.

Begin application validation as soon as a correctly bound candidate is
admissible, in parallel with target-cycle scaling controls. Keep cycle results
exploratory until `rdcycle` 1x/2x/4x scaling, result dependencies and completion
boundaries are validated. The application comparison should include stock,
the correctly Saturn-tuned parent/integrated candidate, and the numerical-only
control; omit byte-identical executable aliases. Match official input, flags,
ISA/ABI and worker conditions. Prior sample-004 MCF failures remain excluded.

Corrected-tune local screening shows the integrated coefficients alter 23
direct-strided cost records in NAB test but cross no code-generation decision
boundary: parent and integrated ELFs are identical, and the DIV element term
has no observed NAB cost record. Do not spend a target slot on this alias.
Feed this result to CHIA and direct the next test toward a reachable
application decision or held-out kernel boundary. Keep the corrected
candidate out of staging until its exact composite model identity receives
the review required by strict schema-2 intake.

CHIA's current proposal selects the existing direct-strided entry coefficient
at 8. The held-out N=24/48 contract is already built, hash-verified and QEMU
correct; it is the next bounded target comparison after the exact source-status
retention repair passes a fresh manager preflight. This candidate is numeric
calibration, not a new structural model. Keep the DIV element coefficient
frozen in both roles, omit byte-identical aliases, and report the N=24 scalar
transition separately from the N=48 vector control. The prior request-cost
measurements are supporting motivation only, not a measurement of entry=8.

In parallel, application evaluation must use a new process-cycle wrapper
version with compiler ordering and explicit `fence iorw,iorw` boundaries. The
existing v1 application wrapper remains unqualified. Before using its output
for performance claims, pass target-side 1x/2x/4x scaling, result completion,
and repeated-boot controls; keep the process-launch/wait interval and guest
elapsed time clearly labeled. The corrected MCF r8 attempts panicked before
validated workload execution, so they contribute no application sample. Do
not repeatedly retry the same guest configuration in the absence of a new
falsifiable platform/workload hypothesis.

### Application evaluation and admission gate (Dec 4, 2026)

The next evaluation should use the already correctness-validated MCF and NAB
SPEC test bundles. Compare stock GCC, Saturn parent, and the historical
numerical-only candidate with identical official inputs, ISA/ABI, flags, image,
and process-cycle wrapper. The integrated V2 candidate is byte-identical to
the Saturn parent on both test ELFs; record this alias and skip a duplicate
hardware run. Keep scalar correctness as an oracle, not a substitute for the
stock vector baseline.

No valid target application-cycle data are available yet. Two fresh r8 MCF
sample-004 guests were constructed from locally correct, hash-verified
bundles, but both panicked in Linux before a benchmark result: the worker-2
numeric-only guest failed in `rcS`; the worker-1 stock guest reached the
FireMarshal launch marker and then faulted in `__schedule`. The launch marker
does not establish that MCF executed. Preserve both as boot failures, not
application timing or correctness results; details and raw-evidence hashes
are in [`SATURN_COORDINATION.md`](SATURN_COORDINATION.md) and
[`hardware_review/application-evaluation-20261204.json`](hardware_review/application-evaluation-20261204.json).

The `riscv-rdcycle-process-v1` helper reads `rdcycle` in a forked child before
`execvp`, then in the parent after `waitpid`; it has no explicit CSR ordering
fence or compiler memory clobber. The SPEC lane now also has a v2 helper,
[`cycle_exec_v2.c`](saturn_spec/cycle_exec_v2.c), which brackets both reads
with `fence iorw,iorw` and a compiler memory clobber. Its interval still
includes process launch, the unchanged benchmark invocation, OS scheduling,
and exit/wait handling. V2 has passed local/QEMU functional checks, but no
target timing validation yet. The generic-C kernel contracts use separate
in-kernel boundaries; do not treat them as proof that either process wrapper
is valid or that protocols are interchangeable. Before claiming application
cycle improvements, validate v2 on target with completion controls and 1x,
2x, and 4x work scaling, then repeat across independent boots. Report raw
samples, correctness, excluded attempts, and whole-boot/simulation counters
separately.
The pinned Rocket source confirms `cycle` maps to its active core-cycle
counter (the accepted `enableCommitLog` setting is false), so ordinary
pipeline/vector wait cycles count. Firmware's runtime counter-inhibit state
and the v1 application's memory-completion boundary remain unverified. See
the exact source/ELF audit in
[`rdcycle-rocket-semantics-20261204.md`](hardware_review/characterization/rdcycle-rocket-semantics-20261204.md).

The manager source trees contain exact retained generic-C descriptor/README
pairs. Share their existing bounded exact-ID source-status list with the SPEC
preflight and stage verifier; do not relax path patterns or accept arbitrary
untracked files. Use each worker's existing isolated pinned FireSim root and
fresh source-bound preflight. Never stage or dispatch through the shared tree
while its untracked source status is unresolved.

Standing research and engineering guidance: [`SATURN_RESEARCH_CHARTER.md`](SATURN_RESEARCH_CHARTER.md).
Read it when resuming this roadmap, including after context compaction. This
file remains the technical roadmap; live ownership, worker state and immediate
actions belong in [`SATURN_COORDINATION.md`](SATURN_COORDINATION.md).

### Current execution state (Dec 4, 2026; latest checkpoint in coordination)

MCF and NAB test-sized scalar, stock RVV, Saturn-parent, and numerical-only
variants passed SPEC CPU2017 `runcpu` v6612 correctness validation with the
local QEMU backend. The eight exact bundle manifests passed the repository
verifier. This closes the *local workload correctness/package gate* only; it is
not target performance. All licensed artifacts remain in private scratch.

The structural/numerical integrated V2 binaries alias Saturn parent for both
workloads, so the app campaign must not schedule them as separate roles.
The historical numerical-only candidate is codegen-distinct and reaches
changed MCF regions; NAB test exercises `mme34`/`md` but not `rot4p`. The
separate gcov data establish reach, not cycle share.

No F2 application-cycle result exists yet. The exact r8 bundles passed local
QEMU and strict intake, but sample-004 guest panics prevented benchmark output.
Both failed worker image copies were removed through the reviewed
hash-bound cleanup path after archiving evidence; post-cleanup reports showed
both workers idle with adequate free space. Obtain fresh strict manager
preflights before any new stage, and do not reuse sample-004. Do not interpret
local QEMU times or whole-boot cycles as application performance. The latest
worker and TraceRV state, exact manifest digests, uncommitted changes, and
immediate gates are maintained in [`SATURN_COORDINATION.md`](SATURN_COORDINATION.md).

The initial six test-sized application stage plans and fresh MCF sample-004
plans exist privately on the manager. MCF and NAB each have locally
correctness-validated stock, Saturn-parent, and numerical-only roles; their
workload IDs and hashes are pinned in
`saturn_spec/application_stage_allowlist_20261204.json`. The allowlist grants
source-status recognition only, while each plan/image/preflight/task remains
independently verified. Sample-004 MCF workload images were constructed on
the accepted base/bootbinary and both hardware attempts ended in guest
panics. The two failed worker copies were removed through reviewed cleanup;
the receipt-bound manager images and evidence remain. Neither attempt
produced valid application cycles. Before any new stage, run fresh worker
preflights and use new unique workload IDs. Keep correctness-only and failed
boots separate from target timing.

The previous TraceRV pilot is correctness-passing but trace-validation-failing;
its private capture contained a coherent kernel-PC window rather than the fixed
probe sequence. Keep that failure preserved and the parser fail-closed. The
TraceRV transport question does not block app evaluation or other cost-model
experiments.

The integrated v2 profile (direct-strided entry=8 plus DIV/REM element=4) is
locally correct and remains experimental, not default. Its local four-cell
factorial shows the two terms affect separate benchmark ELFs: the combined
ELF equals entry-only for the memory kernel and DIV-only for the arithmetic
kernel; the reduction sentinel is unchanged. That is evidence of composition,
not a cross-mechanism interaction. Existing target records already cover
these exact component ELFs, so a four-arm repeated hardware factorial would
duplicate measurements without testing interaction. The useful next step is
a distinct held-out source/trip boundary, locally screened with cost traces,
codegen and QEMU before deciding which unique ELF merits target time.

CHIA's new per-kernel feedback loader now accepts hash-bound generic-C samples
only when the target timing gate, post-timing oracle, checksum, role ELF and
repeated rows agree. Its element=4 evaluation remains exploratory: two boots
reproduce selected N=8 rankings, but counter semantics are uncertified and
N=256 is incomplete. CHIA's next integrated proposal recommends a repeated
four-profile comparison; review found that comparison redundant given the
ELF identities above. Feed this failed experiment-design assumption back to
CHIA, then use a new held-out memory boundary (N=24/48 at distinct access
distances) with DIV/REM frozen. Keep raw cycles primary and do not convert
them to GCC units.

The bounded GCC s114 vector role still fails its oracle at N=64; scalarized
issue4 passes. Explicit target controls for the tested strided/contiguous
loads, FP add, and store sequence pass, including an outer-count sweep over
40–47 at 1024-byte stride. This does not reproduce the exact GCC loop's
address scheduling, alias context, register lifetimes, or repeated outer-loop
state. No failing instruction is isolated, and these findings do not explain
the prior TSVC timeouts. Keep the next analysis local: verify address-set
disjointness under the exact `j < i` bounds and compare instruction dataflow
around the N=64 vector loop. Do not schedule another target debug without a
new, falsifiable distinction.

The 07:45 UTC manager scan found no active FireSim process. The latest worker
postflights report both workers idle, but the formal preflights are expired;
obtain fresh source-bound receipts before any task. Worker1 had 8.36 GB and
worker2 12.28 GB free at their last postflights. Preserve the accepted
AGFI/driver/compiler/base and stop on any protected-build request.

The N=24/N=48 direct-strided entry-cost holdout now has a local fixed contract,
three distinct static ELFs, and a sanitized compiler/QEMU screen. Parent and
stock emit the same ELF; entry costs 2 and 4 also emit that ELF. Entry=8
scalarizes only the N=24 stride-176 loop while N=48 remains vectorized. All
four kernels pass QEMU at VLEN128 and VLEN256. This is a real held-out compiler
decision, but not a performance result. Dispatch only after the contract and
bundle pass fresh source-bound admission and image guards; the target counter
semantics remain uncertified.

The table below preserves per-work-package snapshots from earlier stages; the
newest live state and next-action ownership are in
[`SATURN_COORDINATION.md`](SATURN_COORDINATION.md).

| Work package | State now | Next gate |
|---|---|---|
| Direct-strided entry-cost holdout | A fresh worker2 run completed three roles, four kernels, 20 rows per role, all correctness oracles, clean shutdown and idle postflight. At stride-176 N=24, entry=8 selected scalar code and measured 164.141 raw cycles/call vs parent 215.727; at N=48 entry=8 remained vector and measured 395.578 vs parent 384.883, while scalar was 309.133. Direct-store controls were within 1%. This one-boot result has `hardware_cycle_semantics_verified=false` and `performance_claim_allowed=false`; the separate worker1 sample panicked during guest shutdown and is excluded. Full values and hashes are in [`direct-strided-entry-holdout-v1-hardware-20261204.md`](hardware_review/characterization/direct-strided-entry-holdout-v1-hardware-20261204.md). | First validate target cycle scaling 1x/2x/4x and completion boundaries; then run a fresh matched entry=16 N=24/N=48 test, since local GCC sensitivity predicts the N=48 scalar boundary at 16. Repeat a promising result across an independent boot/worker before selecting coefficients. |
| Cross-mechanism composition | New source/evidence synthesis in [`composition-and-open-hypotheses-20261202.md`](hardware_review/composition-and-open-hypotheses-20261202.md). No calibrated resource-envelope model is implemented. | Review agent findings; prototype only after identifying a reachable compiler cost record and a mixed-resource test that distinguishes sum from overlap. Do not add full mechanism costs on top of existing records. |
| DIV/REM structure | The issue + estimated-element vector-side parameter remains experimental. The earlier v2 N=8 target comparisons and partial N=256 records remain as documented above. A subsequent CHIA proposal selected the existing element-cost=4 value for a bounded N=12 parent-vs-element4 comparison. Two independent boots (worker1 parent-first, worker2 element4-first) used the same manifest, bundle, and exact ELFs; both passed full-array correctness, 1x/2x counter scaling, all 80 rows/role, clean shutdown, and idle postflight. All 16 mode/kernel groups favored element4 in raw medians on both boots; each boot's group ratio range was 0.102–0.537. This is repeatability evidence for these custom N=12 kernels only. The worker and role order are confounded, `rdcycle` completion semantics remain uncertified, and the pair has no separate stock-GCC ELF. Full raw trial records and exact hashes are in [`DIV/REM element4 N=12 two-boot result`](hardware_review/characterization/divrem-element4-n12-two-boot-20261206.json). | Feed the per-kernel two-boot outcome back to CHIA alongside memory, reduction, FP, vector-width, and loop-control evidence. Do not promote element=4 globally or rerun N=12. Propose a distinct held-out decision (trip count, operation/dependency shape, or signedness) only after GCC reachability and exact compiler behavior are identified. Preserve N=256 counter-gate failures; do not relax the gate. |
| Reduction structure | The historical s31111 trace still has no reproduced fold-left body record, and independent source analysis advises against changing global `vec_to_scalar`. The fixed-N=8 reduction-cycle-v2 diagnostic now has two successful boots (worker2 sample001 and worker1 sample002), plus a separate earlier worker1 ext4-writeback panic. Both valid boots passed correctness and clean shutdown. Raw Saturn/scalar medians reproduced at 2.36x for `reduce_sum` and 1.78x for `scalar_transfer_sum`; one scalar-transfer raw trial was a large outlier and remains included. `rdcycle` semantics remain uncertified, so this is repeatability evidence, not a performance claim. Cost trace is VF2 / threshold8 (body3, prologue4, epilogue4, scalar iteration2), and code emits VL2 loads/adds plus `vredsum.vs`/`vmv.x.s`. The probe combines memory, arithmetic, reduction, extraction, and wrapper work. See [`reduction-cycle-v2-hardware-results-20261203.json`](hardware_review/characterization/reduction-cycle-v2-hardware-results-20261203.json) and [`reduction-cycle-v2-worker1-sample002-20261203.json`](hardware_review/characterization/reduction-cycle-v2-worker1-sample002-20261203.json). | Have CHIA assess the reproducible N=8 evidence together with the outlier and compiler cost trace. Then test a same-operation trip-count boundary with scalar, stock, and Saturn-generated code; require correctness, assembly attribution and order-balanced measurements before changing reduction/transfer costs. Do not map ratios directly into GCC units. |
| Segmented memory | Independent review confirms current native indexed/strided coefficients do not reach `VMAT_LOAD_STORE_LANES`. For the first aligned conventional non-SLP NF2 load, current cost is `c*2*(L+p2)`; any aggregate rule must replace only the two `p2` additions and retain ordinary load costs. | Trace count/copies/alignment/tuple mode and `vlseg2e*` lowering, then require a neutral aggregate to reproduce the parent total. Derive no GCC coefficient directly from handshake counts. |
| Compiler screening and timeout diagnosis | Old s114/s2102 sample-002 tasks ran 6.64 h/5.50 h and had no per-role results or clean shutdown. s114 sample003 stopped at 911 host seconds with only runner entry, RVV probe, and a pre-exec scalar role marker; its 60-guest-second monitor emitted no `/proc` tick before the 900-host-second watchdog. The staged ELF contracts compile with `TSVC_ITERATIONS=10`: s114 does one 32,640-update triangular sweep; s2102 does 100 sweeps of 65,536 cells (6.55M stores). Thus an accidental default 100,000 repeat count is not the explanation, and the source trip counts alone do not explain multi-hour duration. No evidence says whether ELF launch, guest CPU execution, or a kernel was stuck. See [`tsvc-timeout-bounded-progress-analysis-20261203.md`](hardware_review/characterization/tsvc-timeout-bounded-progress-analysis-20261203.md). The distinct bounded C probe reached main, completed all role/case markers, and shut down in ~177 host seconds, but vector outputs were incorrect; it shows the generic-C path works for that small probe and does not resolve old TSVC timeouts. | Keep old stages closed. The prior ~170:1 timing estimate was coarse and is contradicted by the bounded probe's one-run time ratio; neither ratio is general. A future exact-TSVC diagnosis, if justified, must have a new ID, scalar-only exact ELF, 1-simulated-second PID-bound CPU tick markers on live UART, host-bounded correctness-only execution and fresh formal admission. Do not use simulator heartbeat as workload progress or as performance evidence. |
| Short direct-strided C batch | `direct-strided-boundary-v1` now completed on two boots (worker1 sample001 and worker2 sample002); both passed all five unique ELF roles, correctness, 30 rows per role and clean shutdown. The second-boot per-kernel medians were within 1.23% of the first. In the hot-cache test, request=2 scalar medians for stride-176 N=8/16/32 were 36.10/74.10/216.11 cycles/call versus Saturn-parent vector medians 104.16/165.12/282.28; request=0 vector direct stores were slower at N=16/32. A separate worker2 sample001 boot panic remains preserved. These remain small hot-cache kernels with uncertified `rdcycle` semantics, not a global coefficient or application result. See [`direct-strided-boundary-v1-hardware-repeat-20261203.json`](hardware_review/characterization/direct-strided-boundary-v1-hardware-repeat-20261203.json). | Use the repeated evidence and exact CHIA request=1→2 proposal to identify the next distinct compiler decision; also include a held-out trip/stride case before generalizing. Retain raw cycles as primary and control subtraction as diagnostic. Do not map target cycles directly to GCC units. |
| TSVC `s116` | Historical sample-3 job remains stopped and preserved (UART SHA `7cd073ca…c9e6`; failure record `b6fd0432…a946`). Its exception is the `kernfs_get_inode+0xa8` / `find` signature during S10mdev, distinct from the reduction-v2 worker1 ext4-writeback panic. No workload rows exist for s116. See [`SATURN_GUEST_PANIC_INVESTIGATION.md`](SATURN_GUEST_PANIC_INVESTIGATION.md). | Preserve existing evidence; do not replay the consumed s116 stage or spend more time on its RTL failure. Keep the recurring guest panic workstream bounded and parallel with compiler measurements. |
| Guest construction / pre-workload panic comparison | The sample-002 worker2 run reproduced the `kernfs_get_inode+0xa8` trap signature after prior worker1 evidence; the later VLS sample-1 guest exposed a second, bound site at `vfs_statx+0x4e`, also at a branch's second halfword with VS Off. The VLS saved a4 makes the normal branch paths inconsistent with the EPC only if that BGE was the dynamic predecessor. The DIV/REM rootfs comparison found identical 2,141-entry logical startup/payload trees except generated run/stage identity files, but ext4 layout and runtime state remain uncontrolled. The different VLS trap site does not prove a shared initiating cause. See [`SATURN_GUEST_PANIC_INVESTIGATION.md`](SATURN_GUEST_PANIC_INVESTIGATION.md) and [`vls-v2-boot-panic-20261202.json`](hardware_review/characterization/vls-v2-boot-panic-20261202.json). | Keep panic analysis parallel with compiler work. Treat branch-interior/RVC-next-PC state as a falsifiable hypothesis, not a root cause. TraceRV did not capture the expected dynamic PCs. Do not retry consumed guest stages. |
| TraceRV retired-PC transport diagnostic | One worker-2 run used the accepted platform and guarded guest; it completed cleanly, but strict validation failed with only 1/13 expected PCs. A focused review confirms the fixed ELF-derived path and selector-2 trigger bounds are coherent; no parser relaxation or repeat is justified. Bridge/hart provenance and end-to-end capture behavior remain unverified. See [`tracerv-transport-smoke-20261203.json`](hardware_review/characterization/tracerv-transport-smoke-20261203.json). | Preserve this as a failed transport validation. Do not repeat until a source-grounded and falsifiable collection-path discriminator is available. It does not diagnose the Linux panic or establish cycle semantics. |
| Stride-176 repeat | Fresh worker-2 sample 7 completed with a partial failed aggregate. The accepted image and bootbinary passed verification, guarded infrasetup/runworkload returned 0, the VLEN-256 RVV probe passed, UART recorded one PASS and clean shutdown, and postflight found worker 2 idle. Scalar passed all 35/35 rows; its N=8/N=16 medians match the earlier scalar control to three decimals (39.006/73.006 cycles per call). Rocket exited 132 with no rows; x1 exited 2 after 27/35 rows at N=8 trial 6. The runner uses one error for either failed output checks or a zero cycle delta, so the precise x1 failure is unknown. All Rocket/x1 partial cycles are excluded. The sanitized record is [`worker2-sample-7-partial-result.json`](hardware_review/characterization/stride176-compiler-v1/worker2-sample-7-partial-result.json). | Treat the scalar match as limited control repeatability only, not counter-semantic validation or a candidate comparison. Do not retry through the fixed three-role adapter without a new, reviewed admitted manifest. Worker 1 remains untouched. |
| Stride-176 coefficient sensitivity | A fresh same-source/same-GCC 3x3 grid independently varied direct-strided issue (0–2) and request (1–3). Each request step adds 16 GCC body-cost units for the two memory ops at estimated `cnunits=8`; each issue step adds 2. At request=1, issue 0/1/2 yields N=8/16 vector decisions of both/boundary-at-16/neither; request=2 scalarizes N=8/16. Nine profiles produced three assembly fingerprints and three object hashes. Every object is byte-identical to a prior scalar/x2, Rocket/issue-only, or x1 object that passed the 35-row QEMU protocol. Hash-bound cost/decision data are in [`coefficient-grid-20261202.json`](hardware_review/characterization/stride176-compiler-v1/coefficient-grid-20261202.json). | The object identity carries prior kernel correctness evidence, but no new ELF/QEMU run or target timing was done. Use the prior valid scalar/x1 hardware result only as exploratory evidence; do not claim the coefficient grid itself improves performance. |
| TSVC `s2102` | Request=1 parent and request=0 candidate are same-compiler/profile builds; the nonzero full-matrix QEMU oracle passes. Request=0 emits vsse32.v in the 1024-byte-stride loop; request=1 remains scalar. The older sample-3 timeout and sample-4 protected-base build failure remain separately preserved. Sample-002 ran about 5.5 hours and ended at the S99run launcher without guest-entry/role markers or target rows. Its outcome is unknown; preserve its exact receipt and do not infer the loop started. | Do not rerun the full contract unchanged. Use a short fixed C benchmark around the request-cost codegen boundary, with guest entry/role progress markers, local correctness and explicit runtime bounds before hardware admission. |
| Direct-strided coefficient screen | A matched compile-only sweep varied issue-only, request-only and both controls over a 1024-byte-stride FP32 store, the two-op stride-176 load/add/store, and a contiguous negative control at trip counts 8/32/256. Issue +1 adds one body-cost unit per operation; request +1 adds eight estimated-lane units. Stride-176 request=0 changes the direct-store analogue to vector stores; request=1/2 and issue-only do not. Contiguous code/cost is invariant. Full record: [`direct-strided-cost-sensitivity-20261202`](hardware_review/characterization/direct-strided-cost-sensitivity-20261202/README.md), result SHA-256 `0787f58e59d45c4b84ed63efc1ea8e75a0d7132bca4d5a020c4b3787ce8f05da`. | This is compiler sensitivity, not a coefficient recommendation. N=64 remains held out. s2102 has no valid workload rows; its sole authorized follow-up was consumed before image creation or dispatch. No retry is authorized. |
| TSVC direct-strided candidate s114 | s114 has a fresh five-role same-source build, fixed ELF hashes, exact patch/source provenance, and full-array QEMU correctness for all roles. Request=3/issue=3 emits the direct-strided RVV loop; issue=4 scalarizes it at the GCC profitability boundary. Its sample-002 attempt ran about 6.6 hours and ended at the S99run launcher without guest-entry/role markers or target rows. The workload outcome is unknown, not evidence of benchmark runtime. | Do not rerun this full contract unchanged. Preserve its QEMU/compiler boundary evidence and use a short, bounded direct-strided C batch with guest markers before considering another TSVC-scale attempt. |
| Bounded s114-shaped C kernel | The fixed-trip 16/32/64 probe was run once on worker 2 using four exact roles. UART main-entry, counter-gate, start and checksum-bearing completion markers confirmed all 15 cases per role completed; manager elapsed time was 176.9 s and simulation wall time 100.4 s. Scalar and Saturn request3/issue4 matched checksums at all bounds. Stock vector differed at all bounds and was internally variable; request3/issue3 matched at N=16/32 (its vector path is not reached) but differed and varied at N=64 (where vector code is reached). Every role exited zero and passed the counter-scale gate, but the cross-role oracle rejected the batch. Therefore no cycle rows are timing-eligible and no performance claim is allowed. Assembly uses `vlse32.v` (1024-byte stride), `vle32.v`, `vfadd.vv`, `vse32.v`, e32,m1. This correlation does not identify whether compiler, target execution, or another factor caused the mismatch. The separate full TSVC s114/s2102 timeout cause remains unknown; this probe demonstrates only that this generic-C guest path can complete bounded work promptly. Result: [`s114-bounded-hardware-correctness-20261203.json`](hardware_review/characterization/s114-bounded-hardware-correctness-20261203.json); private raw evidence is hash-bound there. The build used raw `marshal build -I` instead of the reviewed wrapper; protected hashes/no-op trigger checks passed, but future builds must use the reviewed guard. | Keep this kernel out of performance evaluation. Do not retry the consumed stage. Use the result as a correctness negative for CHIA feedback, then select a different short kernel with known-correct stock/Saturn alternatives. Old TSVC timeouts remain unresolved; retain direct workload markers and do not treat simulator heartbeat as progress. `rdcycle` semantics remain uncertified. |
| TSVC `s31111` reduction control | Scalar, stock, Saturn, bypass and intrinsic-selector passed the exact QEMU oracle (sum bits `0x4205e000`, input FNV `a7e1574711afa3a1`; receipt SHA-256 `66289855…71b51af`). The exact trace [`s31111-current-profile-cost-trace-20261202.json`](hardware_review/characterization/s31111-current-profile-cost-trace-20261202.json) finds the four-iteration reduction loop unprofitable and later BB SLP emits its vector body; stock and Saturn function instruction sequences are identical after local-label normalization. The new generic-C sample 001 passed guarded image verification and reached S99run, but the 20,000-outer-iteration guest produced no result after 1,910 seconds and was stopped. There are no target correctness or cycle rows; see [`tsvc-s31111-sample001-timeout-20261203.json`](hardware_review/characterization/tsvc-s31111-sample001-timeout-20261203.json). | Retain the local correctness/codegen contrast as a negative control and the target attempt only as a runtime timeout. Do not repeat the same full workload or change reduction costs from this result. Select a shorter TSVC kernel or a separately identified bounded reduction case if target timing is still informative. |
| TSVC `s122` vector-width/data-movement screen | Existing pilot10 ELFs were run locally under QEMU for `s122` and `s122_ref` with the suite arguments `n1=1,n3=1`, seed 17. Scalar, stock, Saturn and bypass all exited 0 and each pair returned the exact same printed checksum `175734.781`; this is aggregate checksum validation, not a full-array oracle. Existing role ELFs show a static codegen difference: stock has an e32,m1 gather/add path plus scalar cleanup (168 instructions); Saturn adds a statically present e32,mf2 cleanup path with element loads/stores and gather/add (205 instructions). The diagnostic record is [`s122-qemu-correctness-codegen-screen-20261202.json`](hardware_review/tsvc-rvv-pilot/s122-qemu-correctness-codegen-screen-20261202.json). Hash-bound GCC `vect`/`vecinfo` traces show both roles use scalable estimated VF `[4,4]`; a representative SLP trial has vector body cost 5 and scalar iteration cost 4 for both, but stock estimates two epilogue scalar iterations (cost 11, thresholds 4/5) while Saturn estimates four (cost 19, thresholds 8/8). The traces contain multiple mode trials, so these are not universal thresholds. A hash-recorded rerun reproduced all 12 stock and all 9 Saturn s122 cost blocks, and both object files were byte-identical; exact commands and raw dumps are preserved privately on scratch. QEMU output contains emulated cycle reads and is excluded from performance evidence. The standard argument `n3=1` does not validate general non-unit strides, and execution of the added cleanup path is not established. For the standard 32,000-element extent, e32,m1 VLMAX is 8 at VLEN256 and the extent is divisible by 8, so the mf2 path is likely dormant if the main loop runs at VLMAX; this is an inference, not dynamic evidence. Do not prioritize this standard case for target timing. | Retain as a locally correctness-screened codegen candidate only. Before using as a variable-stride calibration case, validate non-unit `n3` against an independent oracle and identify whether the added path is live. Prefer the existing s114 candidate for target timing if an exact admitted image path becomes available; none is currently available. |
| NAB direct-strided x2 | Deferred. The exact historical candidate ELF and its official validation-bound intake/target receipts are unavailable. A different ELF cannot be called that candidate. If recovering it is not quick, the latest direction permits a separately identified fresh matched build from the existing working compiler/source, with new correctness and artifact identities; keep historical results separate. | Prefer the exact artifact if readily recovered; otherwise evaluate a fresh matched comparison under a new ID, and keep it off hardware until correctness, image and provenance gates pass. |
| CHIA optimization loop | The N=12 DIV/REM numeric proposal now has two correctness- and scale-passing boots; complete per-group results are recorded, but remain exploratory because worker and order co-vary and `rdcycle` semantics are incomplete. CHIA round3 incorporated the feedback but repeated N=12 and overstated direction; review rejects that as a next experiment. Round4 proposes a distinct loop-context split for direct-strided RMW versus store-only. Source review finds the current model already records separate load/store prologue entries; the proposed grouping has no demonstrated hardware basis and the store-only controls do not change codegen. Round4 is deferred until its cost consumer and per-stream/per-loop accounting are precise. See the [`round3 review`](hardware_review/characterization/proposal-review-20261206t152148z-6de91437.json) and [`round4 review`](hardware_review/characterization/proposal-review-20261206t152444z-ab435fcc.json). | Keep N=12 closed and do not promote element=4. Require CHIA's next proposal to explain how all prior outcomes constrain a distinct mechanism or falsifiable local sensitivity test. Broaden compiler screening across integer/FP arithmetic, vector width, reductions, loop control, and memory. Any memory-context patch must first show exact cost-record multiplicity for load-only, store-only, and RMW controls without duplicating existing entries. Refresh worker admission immediately before bounded hardware batches. |
| Compiler/artifact availability | The working profile-interface GCC 15.1 driver/cc1 and source are present at the previously recorded scratch build. The fresh stride-176 sample used the checked-in fixed manifest and artifact hashes recorded in its receipt; no historical binary recovery or GCC rebuild was needed. A local attempt to recreate convenience checker executables stopped at static linking because the build-tree xgcc lacks installed `crtbeginT.o`/libgcc search paths; no new checker ELF was produced. Existing same-compiler/QEMU-validated profile artifacts remain the usable candidates. | Do not recover old binaries or rebuild GCC. If a further comparison is justified, build a separately named artifact epoch only with an explicit compile/link provenance record; avoid weakening the current fixed manifest solely to rerun selected roles. |
| Current-profile integer DIV mode choice | A reproduced GCC 15.1 compile of `int_div` at N=64 matches all three prior ELF hashes and passes QEMU correctness. Rocket selects scalable `RVVM1DI` at cost-estimated VF2 and emits runtime AVL; Saturn's width estimate makes the scalable candidate VF4, after which GCC selects fixed VLS `V16QI` at VF2 through its VLS-unrolling heuristic. Both emit `vdivu.vv`; Saturn's loop uses AVL2 and twice as many vector iterations at VLEN256. Both charge DIV as one generic `vector_stmt` unit, with no opcode-specific service cost. A matched N=2–64 screen passes QEMU for all 18 builds and finds the mode difference only at N=64. A `max-completely-peel-times=15` diagnostic switches Saturn to VLA and produces the exact Rocket ELF. A separately built mode-aware prototype uses the target's `POLY_VALUE_MIN` estimate for the VLS iteration count. All 14 Rocket/Saturn local binaries at N=2–64 and held-out N=128 pass QEMU. At N=64 it removes the false VLS-unroll preference and selects scalable VLA; all seven benchmark kernels change from fixed AVL2 loops to runtime AVL loops, and the two tune-role ELF files are byte-identical. Patched Rocket `.text` matches its prior control for N=2–64. An initial `rdcycle` harness pair passed QEMU but independent disassembly review found GCC specialized the control helper and removed its loop; the pair was not dispatched and its subtraction is invalid. The corrected v2 harness marks the shared measurement helper `noipa`; both current N=64 ELFs retain the same 512-iteration indirect-call loop for treatment and empty-`ret` control, as confirmed in disassembly. QEMU correctness passes for both and each emits the exact 35-row protocol; QEMU cycles are functional-only. The fixed generic-C v2 manifest and strict result validator are present, and the 20 focused adapter tests pass. Parent/candidate ELF hashes are `f527a62c…b4b1ef2` / `a3569462…e525c23`. No valid target timing exists. The first r5 stage was consumed when FireSim ran from the shared deploy root while the descriptor/guard used the isolated worker-2 root; this infrasetup failure occurred before simulation and must not be retried. A fresh unique sample 1 later passed image verification and infrasetup, then was dispatched on worker 2; Linux panicked in `vfs_statx+0x4e` at guest uptime 0.319963 s before the workload marker, so it yielded no correctness or cycle rows. Its exact identities and limits are in [`vls-v2-boot-panic-20261202.json`](hardware_review/characterization/vls-v2-boot-panic-20261202.json). This failure is startup evidence, not a VLS candidate outcome. Full codegen record: [`mode-aware-vls-unroll-v1`](candidates/saturn-mode-aware-vls-unroll-v1/README.md); v2 timing/provenance: [`mode-aware-vls-timed-pair-20261202-r5.json`](hardware_review/characterization/int-divrem-v1/mode-aware-vls-timed-pair-20261202-r5.json) and [`arithmetic-autovec-boundary-cycle-v2.json`](microbench/generic_c_lane_v1/arithmetic-autovec-boundary-cycle-v2.json). | Keep the candidate isolated. The r5 stage is consumed and must not be retried; do not alter the accepted image, driver, bootbinary or trigger helpers. The offline generic-C adapter now binds the copied manager adapter to the platform-pinned FireSim source root and fails closed if the accepted adapter layout differs; 21 focused tests pass. This is not yet manager-validated. Before a new attempt, verify the exact accepted adapter source on the manager, prepare a fresh unique stage, and obtain fresh formal preflight. Do not claim improvement from loop counts or QEMU output. Keep DIV/REM service costing separate and use actual target cycles to inform the next hypothesis. |
| Roadmap phase status | Phase 0 is largely complete for the accepted platform/lane. Phase 1 remains partial: compiler decision traces exist, while workload hotness and broad generalization are open. Phase 2 has reusable structural/parameter hooks; each change still needs isolated review/build. Phase 3 is experimental, not a calibrated integrated model. Phase 4 includes repeated DIV/REM, reduction, and direct-strided kernel observations; target `rdcycle` semantics are still uncertified and there is no application-level validation. The s114 progress diagnostic stopped without proving ELF-level execution. Phase 5 remains incomplete: CHIA has confirmed a bounded request-cost prediction, but no CHIA-driven structural proposal has completed implementation, independent target evaluation, and evidence-informed iteration. | Feed the verified second reduction boot, direct-strided repeat, and s114 diagnostic limits into CHIA. Then select short, held-out kernel boundaries, compare local compiler cost/codegen/correctness, and use both workers for distinct admitted batches. Keep panic and TraceRV analysis parallel. |

### What the current memory evidence distinguishes

The coefficient grid establishes different GCC sensitivities, not which
coefficient is a better performance predictor:

| Formulation | Observed effect | Scope and open test |
|---|---|---|
| Fixed issue/intercept | On stride-176, each issue step adds 2 body-cost units for the load/store pair; issue=1 changes N=8 to scalar while N=16 stays vector. On s2102, issue=1 raises cost 1→2 without changing its emitted code; issue=7 reaches the VF=8 scalar boundary. On s114 at request=3, issue=3→4 adds one body-cost unit (31→32) and crosses the selected VF8 profitability boundary; issue=5 adds another unit but leaves the ELF identical to issue=4. | The GCC issue hook is currently gated to Saturn 32-bit vector elements. This is compiler sensitivity, not speed evidence or a coefficient recommendation. Check broader translation-unit effects and another access pattern before treating it as general. |
| Estimated-lane request term | On stride-176, each request step adds 16 units for two memory operations at estimated `cnunits=8`; request=2 scalarizes N=8/N=16. On s2102, request=0 emits `vsse32.v` while request=1 costs 9 and selects scalar stores. | Request cost applies to supported direct-strided operations across widths, but it remains an estimated-lane scalar surrogate, not a measured count of Saturn transactions. Its effects need cross-pattern and target validation. |
| Pattern/operation-conditioned service demand | Hardware evidence distinguishes contiguous, indexed and strided behavior; the current request term does not separately model load versus store or stride class beyond its direct-strided gate. | Only justify extra classes if matched screens on s2102 (one strided store), stride-176 (load/add/store), and a contiguous control show the simpler terms leave repeatable, systematic errors. Keep a trip count or kernel out of calibration as held-out evidence. |

The CHIA issue=1/request=2 proposal is a falsifiable candidate profile, not a
general recommendation. Its current source scope is narrower than the proposal
wording suggests: the issue term is e32-only, while the request term applies to
supported direct-strided records at other widths too. The exact s2102 pilot
manifest instead compares parent request=1 scalar code against request=0
vector code. Under issue=1/request=2, s2102 is also predicted to remain scalar,
so that CHIA profile would not create a distinct s2102 treatment. The s2102
pilot produced no guest execution or workload result, so it does not challenge
the scalar-versus-vector performance decision or inform a cost coefficient.
It is an execution timeout, not a candidate outcome. The proposal's predicted
improvement remains unconfirmed: the stride-176 repeat produced no valid
vector timings and s2102 produced no target timing.

### Separate reduction-model hypothesis from s31111

Independent assembly and GCC-source review identified a possible structural
extension for reduction costing. The s31111 bypass shape uses a VL4 input load,
VLMAX initialization, tail-preserving copy, extra vector configuration, then
reduction and extraction; normal Stock/Saturn use an e32,mf2 VL2 helper with a
smaller setup sequence. A reduction descriptor could distinguish ordered vs
unordered reduction, proven live lanes, vector mode, body vs epilogue phase,
configuration transitions, materialization/copy operations and extraction
count. First map existing GCC cost records to actual instructions to avoid
double-counting. An independent source audit found that the original V4
group-streaming hook scales arithmetic `vector_stmt` costs without a reduction
exclusion, while V5 adds `!vect_is_reduction(stmt_info)`; the predicate is true
for reduction-chain statements. The current s2102/s31111 profile-interface
compiler is a memory-model build whose exact patch (`41b804ec…62b98c`) does not
modify `riscv-vector-costs.cc` or contain the group-streaming hook, so the V4
issue is not a live overlap in these ELFs. Any combined model must preserve the
V5 reduction exclusion. First map the current GCC reduction cost records to
instructions and distinguish existing lowering from new setup charges.
Candidate consumer: Saturn-local `add_stmt_cost()` and `finish_cost()` in
`riscv-vector-costs.cc`, using record origin/phase from
`vect_model_reduction_cost()` in `tree-vect-loop.cc`. CHIA has now proposed
this as a distinct structural hypothesis in
[`chia-followup-20261202`](hardware_review/characterization/chia-followup-20261202/).
Independent review agrees it is novel relative to memory issue/request costing,
but flags two gates: the cited mixed-reduction trace used xgcc SHA
`1acb8400…ae2b3`, not the current profile compiler `db7a73f2…34b9a8`, and its
aggregate four-unit inside cost is not yet attributed to a fold-left record.
Recreate the detailed trace with the intended compiler/model parent and
attribute every body/epilogue record before implementation. The proposal's
4→3 change is only a local boundary perturbation; it has no hardware rationale
as a direction and is not a coefficient recommendation. Compare matched
stock/current Saturn/cost-only Saturn/scalar/bypass on diagnostic s31111; keep
3- and 5-element reductions held out. Do not imply this cost change can enable
a length-aware unordered lowering: ordinary reduction expansion currently
uses VLMAX, so any lowering redesign requires a separate legality and
correctness review. s2102's timeout provides no target performance feedback;
its local request=0 codegen/correctness evidence is useful input but must not
be confused with a performance result. Keep memory and reduction claims
separate.

Worker 2's first source preflight correctly rejected one generated descriptor/
README pair outside the exact allowlist. Recovery used a detached worktree at
the accepted root and four submodule pins plus a copied lock changing only
`chipyard_root`; strict source verification and fresh read-only preflight then
passed. The original checkout and descriptor remain untouched. The fixed
s2102 stage was hash-verified, and FireMarshal built a rootfs that passed image
verification against the accepted baseboot. No infrasetup or worker execution
occurred. The current blocker is source closure: the measure hook still
directs FireMarshal/FireSim operations at the original checkout, whose status
is not covered by the isolated preflight. Preserve the verified rootfs and
both newly created stage descriptors; resolve and review the runtime path
binding before any further image or worker operation. See live state in
`SATURN_COORDINATION.md`. Worker 1's s116 task was stopped using reviewed
exact-task cleanup; its pre-stop UART is archived and idle postflight passed.
Do not retry s116.
The reduction contract remains an
optional future kernel: its historical exact ELF bundle/compiler are absent,
so any later use must be a separately versioned matched rebuild. NAB remains
deferred rather than blocking TSVC. No new Codex
installation is required: the research host already has Codex CLI, and the
manager already has Codex CLI plus the working CHIA/Ray Python environment.
The research host's system Python lacks CHIA's `ray`/`pydantic`/`openai`
dependencies, so reuse the existing CHIA environment instead of creating
another installation. The evaluation loader now accepts SPEC, generic-C, and
stride-176 result receipts. It requires trip-count selection only for stride-176
and rejects aliased code comparisons. Its artifact hashes are not all resolved
to source files by the loader, so audit the referenced patch/build/trace/receipt
files before accepting a feedback packet.

### December 2 execution checkpoint

The stride-176 profitability discrepancy is resolved: the detailed final
`RVVM1SI` N=8 dump gives runtime thresholds 8 (Saturn x1), 12 (Rocket), and
15 (issue-only coefficient 1), with vector body costs 18, 10, and 20. The
issue-only profile is scalar at N=8 and vector at N=16. This threshold includes
GCC's prologue/outside accounting; the earlier body-only ratio explanation was
incomplete. In the one accepted-image boot, x1's N=8 and N=16 vector cases
were slower than scalar; Rocket's role failed later at N=16 and remains an
excluded partial result, with no RTL conclusion. See the sanitized
[`vectorizer-threshold-trace.json`](hardware_review/characterization/stride176-compiler-v1/vectorizer-threshold-trace.json).
CHIA was rerun with that corrected trace and now proposes issue coefficient 1
as a local sensitivity, with hardware performance direction marked unknown.
It is not approved as a general coefficient or application improvement.

The TSVC `s116` fixed-contract adapter is implemented locally. It binds five
role invocations to four unique static ELFs, fixed selectors/seed, a
post-timing full-array hash, and a single positive target-cycle row. Adapter
tests and bundle hash/ELF checks pass. No local RISC-V runtime emulator is
available, so the nontrivial-input outputs remain unverified. The guest built
and passed image verification, but the one guarded FireSim run panicked during
early Linux initialization before the TSVC runner launched. No selector, output
hash, or cycle row was produced. Watchdog stopped the exact driver; postflight
found the worker idle and platform hashes unchanged. This is a consumed
pre-workload boot failure, not evidence against TSVC or the compiler. A
read-only manager audit established
that the 470-path preflight failure was one retained generic-C descriptor/README
pair in addition to 234 existing SPEC-generated pairs. Their exact IDs are
pinned by SHA-256 in
[`saturn_spec/spec_workload_allowlist.json`](saturn_spec/spec_workload_allowlist.json).
The source-status validator admits only those observed IDs, exact stage IDs,
and each descriptor JSON plus README; other IDs/files are rejected. The
retained generic descriptor is admitted by its exact ID only. A read-only
formal preflight then passed with that exact retained ID and
confirmed the worker idle on the accepted AGFI/driver/SDK/shell with about
12.1 GB free. The first offline TSVC stage attempt failed while copying the
intrinsic role's aliased Saturn ELF and was preserved without a plan or
workload descriptor. The deduplicating fix passed stage verification with four
ELFs/five selectors; fresh preflight passed using the exact retained ID plus
the staged ID. There is no target correctness or cycle evidence for TSVC yet.
Do not expand into RTL/platform debugging. Any retry must use a fresh guarded
sample after fresh preflight, and should stop after one further boot failure.

The matched compiler controls and local Stock/V4/width-only/V5 NAB comparison
are complete. All variants pass the official NAB test under QEMU. V5 and
width-only produce the same NAB ELF; V5 changes thresholds but adds no distinct
code to measure. The existing verified stock/V4 NAB invocation samples are
33,525,364,716 and 33,538,114,334 target cycles (+0.03803% unpaired,
exploratory). See [SATURN_V5_LOCAL_COMPARISON.md](SATURN_V5_LOCAL_COMPARISON.md).

The single width-only/V5-equivalent NAB hardware pilot has now been collected
after resolving the manager's schema-2 verifier compatibility. Stock role 2
sample 6 recorded 33,525,364,716 workload-invocation cycles; the width-only/V5
role 3 sample 1 recorded 33,983,325,276 (+1.3660%, one run per role). Both
used the same test input, `rdcycle` wrapper, AGFI, driver, and platform. The
candidate passed the existing 1% numerical output validator, but its output is
not byte-identical: one numeric value differs slightly. This is preliminary
feedback, not a confirmed regression or improvement. Whole-boot counts were
37,599,367,577 and 38,062,468,292 respectively and are not the primary metric.
The V5 pilot worker passed postflight. A fresh read-only manager audit found
the former Cactu worker still has an orphaned FireSim process after its manager
stage ended rc=1; the separate accepted worker is idle with about 50.65 GB free.
The orphan was reclaimed through the reviewed exact-process cleanup helper;
postflight found zero drivers/screens and passed idle preflight. Do not dispatch
until another fresh preflight. Pilot provenance and limitations are
recorded in [SATURN_IMPLEMENTATION_STATUS.md](SATURN_IMPLEMENTATION_STATUS.md).

The bounded VL1 readback has now completed: repeats 0–6
matched the QEMU reference and repeat 7 returned 200002 instead of 200001; the
guest then logged a sync Oops and stopped producing output. That failed
diagnostic is preserved privately, is not a timing result, and received no
further retry. The task was stopped and worker 1 passed idle postflight. The
case-isolated FP suite v6 passes all QEMU functional checks and completed on
the target with clean guest power-down. It produced the expected 481 CSV rows:
84 scalar repeats passed; of 301 attempted vector repeats, 180 failed value
checks and 35 were skipped after five vector warmup failures. All vector rows
reported the requested VL. Add and FMA account for the reported value failures;
vector multiply had none. Only the 205 correctness-passing eligible repeats
contribute to per-case summaries; do not pool failed configurations. In
correct vector multiply runs, four-chain adjusted median cycles/vector-op were
0.965 at VL1/2 and 1.458 at VL3/4, qualitatively tracking the predicted one
versus two DLEN128 groups. This is one-run preliminary evidence, not a GCC cost
unit conversion. The 4,542,797,492 target cycles are whole-run cycles, not
application or microbenchmark timing. The accepted image/driver/kernel remain
unchanged. See
[hardware_review/characterization/fp-v6/README.md](hardware_review/characterization/fp-v6/README.md)
for the sanitized per-case record. See
[SATURN_IMPLEMENTATION_STATUS.md](SATURN_IMPLEMENTATION_STATUS.md) and
[SATURN_V5_LOCAL_COMPARISON.md](SATURN_V5_LOCAL_COMPARISON.md) for evidence.

## Objective and current stage

Develop and evaluate an agent-assisted, microarchitecture-informed GCC cost
model for the **existing accepted FireSimREFV256D128RocketConfig image**. V4
completed the first structural-model hardware experiment. The four-way
Stock/V4/width-only/V5 comparison and current v6 FP suite are complete. The
current stage is local compiler screening and structural-model work with the
existing profile-interface GCC: select a reachable cost consumer, reproduce
its diagnostic trace, and retain correctness-ready code-generation variants.
The s114 direct-strided screen is the next TSVC memory candidate: scalar,
stock, request=1, request=3/issue=3, and request=3/issue=4 ELFs pass the
full-array QEMU oracle and have a locally validated fixed generic-C timing
contract. Fresh manager/worker2 admission and stage checks remain before guest
construction; QEMU cycle counts are diagnostic only. s31111 is a local
code-generation null result;
s122 is a lower-priority static codegen difference whose narrower tail path is
likely dormant for its standard case. The s2102 retry authorization is
consumed, with no image/task/result; do not retry. s116 and stride-176 are
closed. Memory remains the first calibration focus, while the design remains
open to other Saturn mechanisms. A genuine CHIA proposal-to-implementation-to
target-evaluation-to-feedback cycle remains incomplete.

Continue from the completed Stock/V4/width-only/V5 local comparison, targeted
FP characterization, the single stock-versus-width-only/V5-equivalent NAB
pilot and the memory screen without restarting completed work. Cactu is
deferred; its failed manager stage and orphaned simulator were preserved, then
the orphan was reclaimed with the reviewed cleanup helper. The latest local result is documented in
[SATURN_V5_LOCAL_COMPARISON.md](SATURN_V5_LOCAL_COMPARISON.md): V5 and
width-only produce the same NAB ELF, so do not dispatch another run for that
executable. The first FP suite attempt failed an output check; its partial data
is excluded and preserved. The bounded readback found a target-only wrong
result followed by a kernel Oops, but no performance sample. The revised suite
completed and preserved its per-case failures; analyze only correct
timing-eligible repeats and do not spend more hardware runs debugging add/FMA
failures. The one NAB pilot was exploratory and had one small output difference
within the existing tolerance. Do not let repeated platform debugging displace
cost-model development.

The model can change its representation as well as numerical weights. The
model should combine independently understood components only after their
costing path, correctness, code-generation effect, and hardware basis have been
recorded. A lack of speedup from one isolated component is a useful result and
does not block investigating another mechanism.

Sanitized per-suite target measurements are cataloged by
[`hardware_review/characterization/index.json`](hardware_review/characterization/index.json);
individual suite summaries remain the source of truth and state their own
failure and interpretation limits.

## Workload transition: TSVC-RVV pilot

SPEC2017 remains preserved as prior evidence, but it is no longer the primary
calibration workload. MCF is dominated by irregular graph and pointer behavior;
NAB exercises relevant FP and memory code but does not make the dynamic weight
of changed loops easy to interpret. These limits make a controlled loop suite a
better next development workload, while larger workloads remain reserved for
later validation.

The matched compiler-generated stride-176 boundary pilot now has an exploratory
target result. Saturn x1's RVV selections at N=8/16 measured median raw
`rdcycle` of 109.020/160.538 cycles per call, versus 39.006/73.006 for the
scalar executable (x2 is byte-identical to scalar); these are +179.5% and
+119.9% in one hot-kernel run. The scalar and Saturn x1 each passed all 35
rows. Rocket failed at N=16 trial 5, so its partial rows are excluded and the
full three-role task is marked failed. The worker shut down cleanly and passed
idle postflight. Counter semantics remain uncertified; this is not an
application result or calibrated GCC-cost mapping. Details and variability are
in the sanitized [stride-176 record](hardware_review/characterization/stride176-compiler-v1/README.md).

This result supports investigating the direct-strided cost boundary before
promoting TSVC. It does not change the workload-transition gate: TSVC becomes
the primary CHIA calibration workload only after its Linux ABI, per-kernel
correctness, cycle counter and measurement boundary, and clean shutdown have
passed on the accepted image.

A broader disassembly of the existing full-TU screen found that `s1112` has a
smaller Saturn function body in static instruction counts (176 versus 202 for
stock), but the steady `e32,m1` loop instruction sequence is the same. With
VLEN256, its 32,000-element extent is divisible by the eight-lane m1 VLMAX, so
the differing tail paths are not exercised in the dominant loop. Saved GCC
traces estimate identical body/prologue/epilogue costs for stock and Saturn;
both are well beyond the profitability threshold. No independent s1112 runtime
correctness or target timing receipt exists. Do not prioritize s1112 as a
performance candidate based on static counts alone. Preserve it as a useful
screening example that motivates examining hot-loop code and dynamic trip
counts, not whole-function size.

The existing `s112` screen is a more useful expected-width/tail diagnostic,
but not a dedicated performance candidate yet. Its descending recurrence
`a[i+1] = a[i] + b[i]` has a negative-distance anti-dependence preserved by
the reverse traversal. Stock and Saturn both vectorize the same steady m1
loop; at VLEN256, the 31,999-element extent leaves a seven-element tail that
uses an mf2 path and scalar cleanup. GCC's estimated m1/mf2 body costs match,
while the reported scalar epilogue estimates differ (12 stock versus 28
Saturn). The static code differences do not change the dominant loop, and no
runtime correctness or target timing receipt exists. Reuse this case for a
future expected-width/tail-cost audit or a batched correctness diagnostic;
prefer a hot-loop codegen change for the next standalone performance slot.
Hashes, estimated costs, ELF identities, and explicit scope limitations are in
the machine-readable
[`codegen-screen-20261202.json`](hardware_review/tsvc-rvv-pilot/codegen-screen-20261202.json).

A current-GCC full-TU re-screen confirms the same boundary story and adds one
important caveat. Stock Rocket and Saturn vectorize the same 112 of 158
functions; only s1112, s112 and s122 differ in RVV instruction/configuration
counts. s122 gains an additional Saturn epilogue-vectorized path (main
profitability threshold 4 stock versus 8 Saturn, epilogue threshold 4), while
s1112 and s112 retain their common steady loop. The fixed-argument Saturn
s122 ELF previously failed its target full-array oracle, so this extra path is
not a performance candidate until correctness is understood. The exact
current-source/compiler screen is in
[`portable-tsvc-stock-saturn-config-screen-20261206.json`](hardware_review/characterization/portable-tsvc-stock-saturn-config-screen-20261206.json).
Do not count code-shape differences or thresholds as gains without a
correctness-passing execution and hardware timing.

Pilot the upstream [TSVC-RVV suite](https://github.com/nthu-pllab/tsvc_rvv) at
commit `70718d5eaf03e8112be95d1f7439f81278f13881`. Preserve its license if
vendored. First prove its Linux ABI, accepted-image `cycle` counter, per-kernel
timing boundary, checksum behavior, and clean shutdown on Saturn. Its README's
wall-clock mode is not a performance metric. Use `SIMULATOR=1` and `USE_CYCLE`
only after disassembly and a target smoke test verify the CSR read; include a
serialization/control experiment to bound measurement overhead. Initialization
and checksum work are outside the suite's current timing region, while loop
bodies and `dummy` calls are inside it.

For each selected kernel, keep ISA, optimization, input seed, trip count and
measurement wrapper identical across these roles: scalar (`tsvc_novec`), stock
GCC, Saturn-tuned GCC, cost-model-bypass capability control, and a correctness-
audited intrinsic reference. Treat bypass as removal of profitability vetoes,
not a legality override. Intrinsic code is a comparison point, not a Saturn
optimum. Audit chosen references before using them: upstream contains at least
two loops (`s000_ref`, `s4115_ref`) that use an uninitialized `vl` in the loop
increment before assigning it in the body. Fix only in a private derived copy,
record the patch and retain upstream untouched. The built-in correctness
checker compares checksums, not every output element; strengthen validation for
the pilot where practical.

The suite provides FP32, LMUL1/2/4/8 intrinsic variants and fixed default
problem sizes (LEN_1D=32000, LEN_2D=256), but no runtime short-trip selector and
no FP64 coverage. Keep the existing custom C kernels for integer, FP64, and
hardware mechanisms the suite does not represent. Use targeted kernels to
probe short-trip and stride boundaries; reserve `s242` and at least one memory
kernel from coefficient tuning as held-out validation. Do not conflate a
failure of code generation with an unprofitable compiler decision: compare the
default vectorizer with the bypass control and inspect diagnostics and assembly
before interpreting timing.

Only after the target pilot produces reliable per-kernel cycle receipts and
correctness evidence should TSVC-RVV become the primary CHIA calibration
workload. Then optimize cost representations and coefficients against selected
development kernels, using held-out kernels for validation. Keep SPEC/other
larger workloads for independent generalization tests and avoid expensive SPEC
searches during initial calibration.

## Parallel development workstreams

Run these workstreams in parallel when people and compute are available. Only
the designated hardware owner may dispatch FireSim jobs or modify worker state;
one worker still executes one leased task at a time. Keep local builds and
patches isolated, independently reviewable, and bound to exact source/model
hashes.

1. **Arithmetic:** finish FP64 add/multiply/FMA characterization and interpret
   it against the capacity-based V5 rule. Keep active-VL a separate ablation.
   Extend the source and hardware analysis to integer ALU, multiply, divide,
   and other arithmetic/resource classes.
2. **Vector memory:** prioritize the next structural component. Analyze
   contiguous, strided, indexed, and segmented Saturn paths and GCC's distinct
   representations/cost consumers. Develop request-demand hypotheses and
   targeted memory microbenchmarks. See
   [SATURN_VECTOR_MEMORY_COST_AUDIT.md](SATURN_VECTOR_MEMORY_COST_AUDIT.md).
3. **Data movement:** inspect permutations, slides, gathers, scalar/vector
   transfers, and reductions; distinguish hardware execution mechanisms that
   GCC currently prices alike. Prepare narrow structural proposals and
   microbenchmarks. The current lowering distinction and characterization
   matrix are recorded in
   [SATURN_DATA_MOVEMENT_COST_AUDIT.md](SATURN_DATA_MOVEMENT_COST_AUDIT.md).
4. **Characterization infrastructure:** reuse the accepted image, worker lane,
   `rdcycle`, correctness checks, and run controls. Batch independent cases in
   one boot. Emit one result/status per case and continue past an isolated
   correctness failure when remaining cases are safe. Preserve failure rate;
   only correctness-passing cases contribute to preliminary timing summaries.
   Keep a machine-readable, provenance-bound characterization record for
   future agents.
5. **Agentic optimization:** reuse CHIA's existing numeric feedback lane and
   structural proposal lane, but evaluate them as separate methods. Preserve
   the original 28-parameter numerical search as the numeric-only baseline.
   The structural proposer accepts hash-bound supplemental evidence, and a
   reviewed prior-evaluation packet loader now validates generic-C result
   receipts. The end-to-end feedback loop is still unproven: the current raw
   proposal is not patch-bound and must not be edited in place. Continue only
   through a reviewed derived record and evaluation packet bound to the proposal,
   patch/build hashes, full GCC cost trace and profitability threshold,
   generated-code/ELF differences, correctness outcome, and parent/baseline
   target cycles with limitations. Require CHIA to state whether its previous
   prediction held and why the next experiment follows. Keep proposal-only
   work distinct from autonomous search; no patch generation or hardware
   dispatch comes from the model call. Existing isolation, review, correctness,
   and measurement gates remain mandatory. The lifecycle/evidence contract is
   [saturn_structural_proposal.schema.json](saturn_structural_proposal.schema.json);
   it records proposals and review state but does not grant agents build,
   shell, or manager access.

For each new mechanism use the sequence: hardware analysis; GCC consumer and
representation analysis; targeted characterization; falsifiable structural
proposal; isolated implementation; correctness and assembly validation; then
application performance evaluation. Record negative results and uncertainty.
Do not require a performance improvement from every isolated change before
starting the next mechanism.

## Fixed target and scope

| Property | Fixed value or authority |
|---|---|
| Hardware | One Rocket core with Saturn, VLEN256, DLEN128 |
| FireSim configuration | `FireSimREFV256D128RocketConfig` |
| Accepted image | AGFI `agfi-012e92467d7d2149a` |
| Driver and guest platform | Accepted matching driver, boot binary and platform configuration in the hardware/lane manifests |
| Compiler source | GCC `1b306039ac49f8ad91ca71d3de3150a3c9fa792a` |
| Initial application treatment | Unchanged licensed SPEC source and matched official input |
| Performance backend | The accepted Saturn target on F2; QEMU checks correctness |

Use the [hardware gate](saturn-hardware-gate.json),
[source manifest](saturn-firesim-discovery.json), and existing private platform
lock as identities. Keep image, driver, Linux/boot environment, modeled memory
settings, and workload invocation fixed within a comparison. A different worker
requires the same target and recorded provenance, with its own paired controls.

Hardware configuration exploration, RTL fixes, new FPGA images, handwritten
SPEC source optimization (roles 4–5), and arbitrary compiler-pass generation
are outside this milestone. Guest payload construction still uses the existing
admitted workload lane. This plan does not require rebuilding the platform.

## Evidence we will use

The [28-parameter analyses and three independent reviews](hardware_review/parameters/README.md)
and [reviewed conclusions](hardware_review/parameters/CONCLUSIONS.md) establish
specific mechanisms and GCC consumers. They do not establish calibrated costs
or the dynamic bottleneck of an application.

Historical MCF/NAB records are useful for artifacts and code-generation leads.
Their screened percentages are not hardware calibration or confirmed winners.
The earlier MCF nominal best did not reproduce in a later recorded pair;
identical cycle counts do not establish identical code. Do not treat an old
pair count, a timeout without artifact binding, or static RVV count as proof.
Any BOOM result used in a paper needs its exact branch, commit, workload/input,
metric, and confirmation evidence. Reuse its methodology after inspecting the
implementation; do not transfer its numerical costs or claimed speedups.

## Phase 0: establish a usable controlled comparison

Reuse existing infrastructure and receipts. Inventory the accepted platform,
stock compiler, binutils/sysroot, source/input hashes, invocation, correctness
oracle and representative private artifacts. Inspect actual live process/task
handles before changing a worker or controller. Record capacity and execution
ownership; use available storage rather than modifying frozen artifacts.
Use official SPEC validation, including benchmark tolerances where required.
Exact hashes are suitable only for outputs with an established bitwise oracle;
matching token structure or a zero exit status alone is insufficient.

Build a no-op stock compiler through the same environment that will build the
structural candidate. Compare its generated application code with the frozen
stock compiler. Save raw ELF hashes, executable-section/layout evidence and
normalized function differences. Normalization may omit declared metadata; it
must not conceal instruction, alignment, address/layout or relocation changes.
An unexplained difference blocks attribution to a later structural patch.
If a matched rebuilt-stock control is necessary, declare a new baseline epoch
and report the relationship to the old baseline.

Check correctness, timing, clean exit, worker locking, and collection using the
existing admitted stock receipts first. Reuse completed valid work; do not rerun
it just to satisfy an old checklist. Add a fresh control only when a concrete
unverified timing/collection condition requires one. Recover stale state
through existing receipts and recovery tools. Keep infrastructure failures
separate from compiler results.

**Deliverable:** a baseline/platform record and an executable path for fresh
paired comparisons. Do not require an exhaustive historical-results audit or
an entirely new manager framework before proceeding.

## Phase 1: make one real compiler decision observable

Select a small number of existing stock/candidate artifacts, rather than every
historical pair. Capture vectorizer remarks and detailed cost records, relevant
assembly, and function fingerprints. First check whether diagnostic collection
changes the executable; if it does, keep diagnostic and measured builds
separate and establish their correspondence.

Identify at least one real region that reaches a proposed mechanism. Record
its operation/access class, effective widths, LMUL, copies, expected VL and
tail behavior, cost category/count/region, GCC decision and selected lowering.
Measure or establish runtime importance where possible; otherwise label it
unknown. A static code change alone is not evidence of performance importance.

MCF and NAB are available starting points, not assumptions about the mechanism.
If neither exercises it, inspect another compatible SPEC workload and admit
its scalar/vector correctness and baseline using the existing process. Do not
choose a program merely because it contains many static RVV instructions.
Exchange2 remains correctness-restricted and is excluded from current
performance claims. Any other previously screened workload needs its own
artifact and hardware validation.

Each experiment record must bind:

```text
target/platform identity; compiler source/build and patch hashes
model structure/version and calibration parameters
source/input/invocation and baseline/candidate ELF hashes
region identity and runtime-importance evidence or uncertainty
hardware mechanism and original-source citations
GCC consumer, cost kind/count/location, and relevant width estimates
predicted compiler decision and expected code change
observed decision, code/layout fingerprints and predicted-change verdict
correctness, paired run identities, timing scope and failures
performance result, uncertainty, alternative explanations and next hypothesis
```

Exact duplicate ELFs need no redundant hardware run under unchanged conditions,
apart from predeclared control, repeatability and confirmation measurements.
A changed ELF with an unchanged predicted region fails that hypothesis check;
inspect other changes before classifying it as a whole-program duplicate or
dispatching it under a revised, recorded hypothesis.

**Deliverable:** one artifact-bound compiler-to-hardware hypothesis and reusable
diagnostic records. Relevant source and raw assembly remain private.

## Phase 2: support reviewed structural compiler patches

Extend the compiler build path beyond the current `BASE_COSTS` integer edits.
Reuse its pinning and immutable snapshots. Accept versioned, reviewed multi-file
patches with an explicit model identity and allowlisted source files.

Each build uses verified pristine sources in an isolated tree or equivalently
protected immutable copy. Parallel candidates must not mutate shared sources.
Record patch content/hash, affected-file before/after hashes, build environment,
recipe, flags, toolchain/sysroot and frontend identities. A failed build must
not contaminate its successor. Reusing an existing artifact requires matching
the complete treatment identity, not only a candidate label.

Prefer RISC-V backend hooks. A Saturn-specific selector must keep ordinary
Rocket tuning unchanged. Preserve ISA legality and known correctness gates.
Changes to the generic vectorizer require a separately reviewed justification
and checks that unrelated targets retain their behavior.

**Deliverable:** reproducible no-op and structural builds, focused tests of
patch isolation/model accounting, and evidence that only the declared target
path activates the model. Implement this using existing CHIA preparation and
artifact machinery rather than a second build/dispatch framework.

## Phase 3: choose and implement one structural model

Choose from the following source-grounded hypotheses after Phase 1 establishes
a real exercised path. Width/group normalization is a prerequisite whenever
another rule depends on expected vector width; do not change one side alone.

| Model | Implementation and evidence requirements |
|---|---|
| Consistent expected width and group demand | A Saturn-specific LIKELY VLEN256 estimate, paired with appropriate DLEN128 operation demand. Preserve ISA minimum, scalable legal modes and semantic MIN/MAX. Trace broader estimate-hook consumers and scalar/vector VF consistency. |
| Dedicated indexed/strided memory | Distinguish actual scalar memory from native RVV IFN lane surrogates, including strided IFNs. Preserve scalar-cost context, copies and counts; replace the surrogate rather than adding a full vector charge per counted lane. Model vector TL routing separately from scalar L1. |
| Operation-class costing | Distinguish relevant opcode/lowering families and assigned resources. Group-streaming arithmetic differs from elementwise division, gather/compress and reduction recurrence. Pipeline depth is not initiation interval or statement cost. |
| Segments, materialization and reductions | Later extensions unless selected by clear evidence: a shared NF/EEW/VL/load-store rule, actual SLP/conventional counts, real versus absorbed broadcasts, and extraction versus whole ordered reductions. |

Current investigation order (hypotheses, not numerical conclusions):

1. Native indexed/strided vector IFNs: replace their lane-scaled scalar
   `scalar_load`/`scalar_store` surrogates with a distinct target category;
   do not add a second charge. This has the clearest GCC representation gap and
   compile-time NAB reach. Dynamic importance remains unknown.
2. Segmented memory: separate the dedicated Saturn segmenter from ordinary
   indexed memory and generic `vec_perm`; investigate NF, EEW, VL, load/store
   direction, and startup/drain.
3. Data movement: distinguish group slides from elementwise vector-index
   gather/compress, plus setup/selector work and scalar/vector transfers.
4. Arithmetic resources: distinguish ALU/shift, integer MUL/MAC, FP add/mul/FMA,
   and iterative divide by assigned sequencer, initiation demand, and
   dependencies; do not interpret pipeline depth as latency or GCC units.
5. Reductions and transfers: separate ordered recurrence/accumulator use from
   final extraction, and absorbed `.vx`/`.vf` operands from materialized
   broadcasts.
6. Active VL and mask density remain separate later policies. V5's LIKELY
   polynomial estimate is a target capacity point; it does not observe runtime
   VL, active mask population, or trip distribution. The exact-trip feasibility
   limits and falsifiable ablation are in
   [SATURN_ACTIVE_VL_COST_AUDIT.md](SATURN_ACTIVE_VL_COST_AUDIT.md).

The [vector-memory audit](SATURN_VECTOR_MEMORY_COST_AUDIT.md) and existing
[`hardware_review`](hardware_review/parameters/CONCLUSIONS.md) reports give
the source anchors and limits. RTL-derived request/group bounds are neither
elapsed cycles nor GCC cost units; calibrate any numeric rule separately.

For ordinary positive-length, same-width group-streaming operations, a starting
resource-demand bound is `ceil(VL * EEW_bits / 128)`. Widening, masks,
elementwise operations, reductions and tails need their actual progress rules.
For a legal contiguous positive byte span, a first request bound is
`ceil((offset_in_16_byte_beat + bytes) / 16)`; zero bytes mean zero requests.
Ordinary unmasked nonsegmented indexed operations request one element at a
time. These bounds are not total instruction latency or DRAM transaction counts.

The direct-assembly memory screen under [microbench/memory_rvv](microbench/memory_rvv/README.md)
has completed on the accepted Saturn image. The vector-only run and the later
matched-scalar extension are separate boots and must not be pooled. The
scalar-control extension covered e64,m1 unit-stride, byte-strided, and indexed
loads/stores at VL1/2/4: 36/36 warmups and 252/252 repeats passed, with correct
VL readback and clean worker postflight. Its sanitized distributions are in
[memory-scalar-v1](hardware_review/characterization/memory-scalar-v1/README.md).
This is a hot fixed-address, one-result-path screen with control/fence overhead;
it is neither streaming bandwidth nor independent-issue throughput, and its
cycle values must not be converted directly into GCC cost units.

Use a common cost scale. Account for shared-resource demand and critical paths;
do not sum all independently overlapping latencies. Segment startup/drain and
finite buffering cannot be inferred from asymptotic stage bounds. Keep
uncertain coefficients and assumptions explicit. Defaults retained as controls
are not calibrated hardware conclusions.

Review the patch and cost arithmetic before application measurement. Match cost
traces to generated code and check that the predicted decision actually changes.
If it does not, record the failed prediction and revise the model; do not spend
F2 time to validate a mechanism that the compiler did not exercise.

**Deliverable:** one compilable model with a falsifiable, observed code-generation
effect and passed local correctness. A second independent model and their
combination are subsequent ablations, not required simultaneously for the pilot.

## Parallel track 1: four-way compiler accounting comparison

Keep the compiler experiment isolated from the hardware characterization. Build
and compare stock, frozen V4, width-only, and combined V5 from the same pinned
GCC baseline and build environment. Preserve V4 as the earlier experiment;
width-only isolates the estimated-width change, and V5 combines that width
change with FP execution-group costing.

| Variant | Estimated vector width used for vectorizer costing | FP execution-group costing |
|---|---:|---|
| Stock | 128 bits | No |
| V4 | 128 bits | Yes, group factor based on 256 bits |
| Width-only | 256 bits | No |
| V5 | 256 bits | Yes, group factor based on 256 bits |

The width-only and combined V5 hooks are broader than statement accounting:
the likely-width estimate also reaches data-reference peeling, spill/LMUL,
VLS unrolling, runtime profitability/guards, prologue/epilogue probabilities,
and main/epilogue loop-selection heuristics. Report these variants as
**estimated-width vectorizer policy changes** and explicitly state which of
those paths changed in the workload. The local NAB comparison is
recorded in [SATURN_V5_LOCAL_COMPARISON.md](SATURN_V5_LOCAL_COMPARISON.md).
V5 currently changes cost thresholds but is ELF-identical to width-only on
NAB, so do not schedule a redundant V5 hardware run.
The pinned-source audit of the next indexed/strided memory hypothesis is in
[SATURN_VECTOR_MEMORY_COST_AUDIT.md](SATURN_VECTOR_MEMORY_COST_AUDIT.md). It
identifies a real native-IFN cost path, but static reach does not establish
dynamic workload importance; do not assign a numeric cost until this path is
traced and then evaluated against measured cycles.

For each variant, trace the affected NAB loops through actual mode and
polynomial coefficients, estimated VF and lane count, operation counts,
statement costs, profitability thresholds, vectorization decision, and emitted
assembly. Compare scalar/vector instructions, `vsetvli` SEW/LMUL/VL, loop
structure, unrolling, spills, reductions, and correctness.

Use the already-validated Saturn-tune-only build as an attribution control in
addition to the four named variants. Its private receipt records that its NAB
ELF is byte-identical to stock role 2, while its tune selector matches V4,
width-only, and V5. Therefore compare tune-only-to-V4 to isolate the original
FP group rule, tune-only-to-width-only to isolate the width estimate,
and width-only-to-V5 to isolate the added FP group rule. Keep stock role 2 as
the user-facing baseline and verify the tune-only identity again for this
experiment's source/build artifacts. Do not select a hardware candidate based
on a cost trace alone: establish the predicted code change and pass correctness
first.

## Parallel track 2: targeted FP characterization

The first structural experiment does not wait for a comprehensive
characterization suite. In parallel with the local compiler comparison, use a
small hand-written scalar/RVV FP suite to test assumptions behind the V4/V5
arithmetic rule. It characterizes this fixed hardware; it does not replace SPEC
correctness/performance evaluation and its results are not automatically GCC
cost units.

Start with scalar FP64 and RVV FP64 add, multiply, and FMA. Sweep vector active
VL 1–4 at LMUL1. For each operation, separate a dependency chain (latency)
from 2, 4, and 8 independent destinations (throughput), with comparable scalar
references. Eight chains are a saturation check, not a guaranteed saturation
point. Inspect disassembly to confirm the intended instructions and `vsetvli`
SEW/LMUL/VL configurations. Use one guest invocation, warmup, seven repeated
measurements, and a same-boot empty-loop control for every case. Alternate
control/treatment order. Make result stores depend on all accumulators and
fence before the ending `rdcycle`, so the boundary includes completion rather
than stopping after issue. Record raw/control/adjusted cycles, trip counts,
correctness, and within-boot variability. QEMU establishes functional checks,
not target timing.

Each operation/VL/dependence case must produce its own pass/fail status and
failure reason. A failed correctness case is preserved and excluded from timing
summaries; continue to other independent cases if execution state is still
known-safe. Stop the guest only when the failure could corrupt subsequent
cases, the target becomes unhealthy, or collection cannot distinguish valid
from invalid rows. Never silently drop a case or reject correct independent
cases because another failed. Report the number attempted, passed, failed, and
timed, including failure rates. Keep original failed attempts and raw outputs
private; never overwrite them with a diagnostic or retry.

The summarized result should report, for each operation, SEW, vector VL (or
scalar reference), and dependence class: predicted DLEN128 groups, median
control-adjusted dependent cycles per operation (latency estimate), median
control-adjusted cycles per operation at each independent-chain count
(throughput estimate), repeat variability, and the raw-cycle range. Keep all
per-repeat rows and raw guest output privately. The expected ordinary FP group
bound is a prediction, not a measurement; actual results may show overlap,
startup, or other effects that make the bound inadequate. State these limits
when using the measurements to calibrate a GCC decision.

Defer Cactu until a development workload shows a meaningful performance
improvement; then revisit it as a generalization test. Its prior role-2 manager
stage ended with return code 1 and left an orphaned simulator. The designated
hardware operator must safely reclaim that worker after rechecking the exact
process and preserving its evidence, without deleting Cactu artifacts. Keep both
accepted workers productive: run independent characterization and application
evaluation in parallel on separate workers after fresh preflight and exclusive
leases; one task at a time per worker.

Treat active-VL costing as a distinct later hypothesis. V5 first compares
consistent VLEN256 capacity-based estimates against V4 and a width-only control;
it must not add an active-VL multiplier. If the assembly/cost trace shows that
the full-capacity assumption is material, use the microbench data to design a
separate active-VL ablation rather than folding it into V5.

For application importance, use existing counters/tools without changing the
accepted image. The frozen kernel has `CONFIG_RISCV_PMU` disabled and the minimal
guest has no `perf`; user `rdinstret` is invocation-wide, not a function profile.
No NAB `.gcda`, `.gcov`, `gmon.out`, or `perf.data` currently exists. The pinned
GCC 15.1 cross-toolchain includes matching `gcov`/`gcov-dump`; use a separate
`-fprofile-arcs -ftest-coverage -fprofile-update=atomic` build on the same SPEC
input under QEMU. Keep its binary and counters separate from performance runs:
coverage counts estimate function/loop execution frequency, not cycles. Treat
test-size counts as preliminary and use train/reference input if they are not
representative.

Where useful, characterize dependent and independent work separately, warm up
appropriately, validate outputs, and amortize timing overhead. Batch small
admitted tests in one guest when the existing lane supports it. Preserve the
image, driver and Linux environment. Characterization explains hardware; it does
not rank SPEC candidates or replace full-program correctness/performance.

Use target cycles when available and validated. A guest-clock fallback requires
evidence of simulated target-time semantics and sufficient resolution. QEMU time
and host setup/emulation time are not target performance measurements.

## Phase 4: perform the first controlled target experiment

All compiler variants use unchanged source/input and the same accepted target:

| Variant | Purpose |
|---|---|
| Stock scalar, role 1 | Application-level context; freeze its build identity. |
| Stock RVV, role 2 | Primary compiler control; reuse the verified workload-cycle sample unless a fresh run is needed for an identified comparison. |
| Matched no-op rebuild | Detect build-path/environment confounding; not an optimization result. |
| Width-only, role 3 | Next distinct NAB treatment; use the already-built, QEMU-validated ELF. |
| V5, role 3 | Cost-accounting ablation; its NAB ELF equals width-only, so do not run it separately. |
| Isolated model ablations | Attribute effects when multiple model components are introduced. |

For the first hardware feedback, one successful stock role-2 run and one
successful model role-3 run with the same workload, inputs, invocation, target,
and cycle-measurement wrapper are sufficient. Sample IDs are bookkeeping and
need not match; preserve failed attempts separately and exclude them from the
comparison. This is an exploratory result, not statistical confirmation or a
final improvement claim. If that result is worth pursuing, predeclare the
additional run count, order, exclusions, practical-effect criterion, and
uncertainty method before collecting more measurements. Do not spend repeated
F2 runs to confirm an effect smaller than the measurement noise. The bounded
readback and revised v6 FP suite are complete. The published FP target CSV,
manager summary, and UART hashes bind to the F2 attempt; the local QEMU files
are separate and are not used for timing. Multiply is the only complete vector
FP family. Continue analyzing its per-chain data, but do not spend more
hardware runs debugging add/FMA failures. A guarded width-only NAB role-3
guest has passed image verification and completed on worker 1. Its
workload-invocation count is 33,983,325,276 cycles versus the existing stock
sample's 33,525,364,716 cycles (+1.366%, unpaired and exploratory). The
official output validator passed within tolerance; this is not an exact-output
hash match. Worker 1 then completed the one-boot memory screen with 18/18
warmups and 126/126 repeats passing, and passed idle postflight. A prior
configuration transfer was rejected before worker contact because an SSH
startup banner contaminated YAML; that attempt is preserved and contributes no
timing data. Cactu remains deferred. Its orphaned simulator was reclaimed with
the reviewed exact-job helper and the worker passed postflight; preserve its
artifacts and do not restart it until a development-workload improvement
justifies generalization.

Use the existing user-mode `rdcycle` counter around the unchanged workload
invocation as the primary metric, with an identical wrapper and output
validation for both variants. Record guest elapsed seconds as a secondary
sanity field and whole-boot cycles as infrastructure evidence. The wrapper's
scope includes process launch/wait and small OS overhead; report it explicitly.
If only whole-boot cycles are available, label them as such and do not describe
them as application-cycle changes. Existing verified NAB samples are valid
unpaired exploratory context: stock role 2 is 33,525,364,716 invocation cycles
and V4 role 3 is 33,538,114,334, or +0.03803%; do not dispatch another stock
run unless needed for the width-only comparison.

Reuse the existing worker lease, fresh preflight, image admission, health,
retry and collection mechanisms. Pre-workload infrastructure failures can use
the existing bounded retry policy with fresh attempt identities. Preserve every
attempt. Program crashes, wrong outputs and timeouts are not samples to rerun
until one passes; investigate or reject the candidate. Never use a retry to
overwrite a failed result or silently change a frozen component.

**Deliverable:** predicted-versus-observed code evidence, correctness, and an
initial workload-invocation-cycle pilot for one mechanism. Improvement, no
meaningful change, and regression are reportable outcomes. Repeat only a
promising result or when the first measurement is inconclusive.

## Phase 5: connect the agent loop to the validated representation

Use two iteration rates:

- **Structural iteration:** agents inspect the reusable hardware/GCC knowledge
  base and relevant workload evidence, propose one modeling hypothesis, and
  implement a reviewed versioned patch. Independent review checks semantics,
  counts, units, legality, predicted changes and regression scope.
- **Calibration iteration:** within one validated compiler that exposes reusable
  bounded memory-cost options, a proposer chooses a hash-bound profile for setup,
  issue and request coefficients. Do not rebuild GCC for each profile; rebuild
  the SPEC executable, validate correctness, and measure only distinct candidates.
  Feed prior GCC cost traces, profitability boundaries, assembly diffs, correctness
  outcomes, application cycles and reviewer feedback into the next proposal, with
  a concrete explanation of how each result selects the next sensitivity.

Do not repeat the 28-agent investigation for every candidate. Reuse citations
and fetch deeper source context when needed. The bounded measurement-side
proposer does not publish arbitrary GCC patches. Record exact model/provider
identity, request, response, rationale, supplied evidence and selection history;
keep protected workload content out of external prompts.

The reusable proposal/evidence records and generic-C prior-evaluation loader
now exist; focused loader tests pass. Do not start unrestricted patch
generation. The bounded optimization loop still needs one complete, reviewed
proposal-to-implementation-to-correctness/codegen-to-hardware-to-follow-up
cycle. After that gate, preparation can overlap a sequential leased hardware
measurement. Confirmed incumbents, correctness failures, unchanged code,
absent predictions, per-case benchmark failures, and uncertain results all
return as distinct feedback, not just a scalar score.

## Later evaluation and optional extensions

After the first mechanism is understood, evaluate a second compatible workload
and a held-out input. Use test input for inexpensive screening, training input
for optimization where feasible, and reserve reference input for final checks.
Freeze model selection before held-out evaluation. If resource/correctness
limits prevent this, narrow the reported scope rather than claim generality.

The eventual comparison can include stock scalar, stock RVV, the old numerical
table search, structural model, calibrated structural model, and separately
declared compiler-policy variants. Admit old numerical profiles only with fresh
correctness and comparable measurements; no historical nominal best is assumed.

Use a deterministic calibration search with the same space, evidence access,
build/measurement budget and confirmation protocol to test agent search value.
A better structural model alone does not prove an agent advantage. Claims about
agent model construction additionally need recorded interventions/provenance and
an appropriate development baseline; describe supervised work as supervised.

Broader LMUL, unrolling, scheduling or vectorization-policy changes require
inspection of existing GCC support and separate controls. They follow the
cost-model experiment. RTL modification, new hardware configurations and a
complete cycle-accurate compiler simulator remain outside this plan.

## Historical execution snapshot (preserved; superseded by current state above)

The following records the earlier compiler-comparison and characterization
stage. Keep it as evidence; do not treat its task ordering as current marching
orders. Current execution ownership and gates are in
[`SATURN_COORDINATION.md`](SATURN_COORDINATION.md).
The v6 target FP characterization is complete; report multiply by VL and
independent-chain count, retain raw and adjusted cycles, and leave add/FMA
failures documented without further debugging. The width-only NAB role-3
pilot completed, passed the official output tolerance, and reported 33.983B
workload invocation cycles versus the existing 33.525B stock sample
(+1.366%, unpaired exploratory). Worker 1 completed the one-boot memory
screen with 18/18 warmups and 126/126 repeats passing, then passed idle
postflight. A distinct scalar-control extension then passed all 36 warmups and
252 repeats in one accepted-image run, with clean guest shutdown and idle
postflight; its 4,035,591,947 cycles are whole-boot cycles. The sanitized
per-case report is linked below. The first config-transfer stage was rejected before contacting the
worker because an SSH startup banner contaminated YAML; it is preserved
separately and contributed no timing data. V5 and width-only NAB ELFs are
identical, so do not schedule a second V5 run. The Cactu manager stage ended
with return code 1 after 17,979 seconds; it had no watchdog cleanup receipt, so
watchdog attribution remains an inference. The matching simulator orphan was
confirmed and stopped with the reviewed exact-job helper; postflight verified
the worker idle. Preserve Cactu artifacts and do not restart that workload yet.
Use both accepted workers for separate, admitted application and
characterization tasks after fresh preflight. Develop and test the isolated
memory costing path while target tasks run sequentially per worker.

| Package | Current work | Exit evidence |
|---|---|---|
| Compiler comparison | Complete locally with stock/tune-only/V4/width-only/V5 traces; V5 and width-only are code-identical. Stage only the distinct width-only ELF for hardware. | Exact build/patch/ELF identities, correctness, costs/thresholds, generated code and documented non-cost hook reach. |
| FP characterization | Complete for the current v6 suite. Correct multiply data suggests a one-group throughput plateau by four independent chains; two-group eight-chain adjusted regressions are subtraction-sensitive because raw 4/8-chain distributions overlap. Do not debug add/FMA further without a specific experiment. | Preserve raw and adjusted per-case rates, within-boot variability, failure counts, and the limit that these data do not calibrate GCC cost units. |
| NAB performance | Width-only role-3 pilot complete; no duplicate V5 run because its ELF is identical. | 33,983,325,276 candidate invocation cycles vs 33,525,364,716 existing stock sample (+1.366%, unpaired); SPEC output tolerance passed; report as exploratory. |
| Vector-memory model | Target memory screen is complete (e64,m1; contiguous/strided/indexed load/store; VL1/2/4; 18/18 warmups and 126/126 repeats). The distinct scalar-control extension has also completed one target run: 36/36 warmups, 252/252 repeats, no failures/skips, and correct VL readback. See the sanitized [scalar-control characterization](hardware_review/characterization/memory-scalar-v1/README.md) and [machine-readable summary](hardware_review/characterization/memory-scalar-v1/summary.json), which contain raw and adjusted per-case distributions for matched scalar and RVV paths. Do not pool it with the prior vector-only boot or convert cycles into GCC units. V3 shares the direct-strided support predicate with lowering; its full NAB test build passed QEMU/specdiff against width-only, with 19/20 objects identical and one inlined indexed-load guard changing from 6 to 12. The `saturn-indexed-memory-split-v1` patch decomposes native indexed cost into setup plus estimated full-width lane requests, replacing the scalar lane surrogate only on Saturn's indexed path. Coefficient 0 exactly matches V3; coefficient 1 is an uncalibrated sensitivity (+1 generic gather/scatter unit per indexed operation). The synthetic VLEN256 screen passed QEMU and Rocket controls: coefficient 1 changed indexed-load/store thresholds but no instructions or ELF bytes. Matched NAB diagnostics show setup=1 raises `molutil.c` indexed gather body cost 12→13 and static threshold 20→24 without a codegen change; in `regcomp.c` it raises the main gather body cost 22→23 and runtime threshold 14→15, changing only the `p_bracket` trip-count immediate 12→13. All 20 C objects were compiled under matched role flags; instruction disassembly differs only in `regcomp.o`. V3 and setup=1 test executables passed the same official test-size QEMU input and specdiff reference. This is test-size correctness only, not full-reference workload validation or FireSim timing. An independent review approved the setup=1 delta for exploratory local use; it does not calibrate its abstract setup unit. The exact setup=1 ELF now passes official SPEC CPU2017 `runcpu --action validate --size test` for NAB under QEMU, with byte-identical reference output; the sanitized receipt is `candidates/saturn-indexed-memory-split-v1/spec-harness-validation.json`. This is a different candidate: the exact direct-strided x2 ELF and its official validation-bound manager receipts are still absent. Defer that x2 comparison rather than bypassing the verifier or substituting another ELF. Keep the full-reference workload and repeated confirmation out of the first pilot unless exploratory results warrant them. Do not treat estimated full-width lanes as active VL or measured requests, or convert memory cycles into GCC units. Keep segments separate. The follow-on direct-strided request split is independently source-reviewed in simplified neutral form atop setup=1. It adds no setup term: NAB `molutil.c:603` exposes `.MASK_LEN_STRIDED_LOAD`, and the neutral dump replaces four scalar-load lane surrogates with four separately named direct-strided load requests at total cost 4. The isolated GCC build succeeded; the focused Saturn object is byte-identical to the setup=1 parent, and the ordinary Rocket control emits no new request category and matches its parent. GCC segment `VMAT_LOAD_STORE_LANES` costing is outside this path. A separate x4 multiplier sensitivity changed direct-strided vectorization decisions in four translation units; both x1 and x4 NAB test ELFs passed local QEMU/specdiff. The detailed `molutil.c:603` trace says its x4 vectorization is not profitable; several other changed loops lack detailed cost traces. Treat x4 as an aggressive uncalibrated sensitivity, not a candidate cost value; its layered ELF is not manager-admissible. The earlier coefficient-one split itself has no codegen or performance effect. A matched x2 direct-strided sensitivity now compiles all 20 NAB objects and changes only `select_atoms.o`; detailed GCC traces at `select_atoms.c:409` show vector body cost 10→18 while scalar cost stays 3, crossing the VF4 profitability boundary (`18/3 >= 4`) and selecting scalar code. At `select_atoms.c:484`, body cost 12→20 with scalar cost 5 similarly rejects the VF4 vector version. The x2 test ELF, linked from the x1 object set with only this object replaced, passes the official test input under QEMU and exact `specdiff`; no official `runcpu` receipt or target timing exists. Disassembly confirms the affected strided vector operations disappear from `select_atoms` and `clear_attr`, while `set_attr_if` remains vectorized. Treat x2 as an exploratory, uncalibrated candidate rather than a win or loss based on vectorization counts. The hot stride-176 screen makes scalarization plausible but does not predict NAB performance. If the provenance and official validation gates pass, compare x2 with its x1 parent and stock using workload-invocation target cycles; do not convert the microbenchmark ratio into GCC cost units. |
| Arithmetic/data movement | Ordinary unsigned DIV/REM are reachable: pinned GCC vectorizes them to `vdivu.vv`/`vremu.vv`, currently charged as generic vector statements at cost 1. The direct-assembly `int-divrem-v1` suite now has one accepted-target Saturn run: 54/54 configurations passed; all rows retain raw and no-op-adjusted `rdcycle`, CPI and CPE. In e64 four-chain cases, adjusted vector DIV/REM CPE is about 67–68 cycles/element versus about 64 adjusted cycles per scalar DIV/REM. This is consistent with serialized element service through one iterative MulDiv, but each case has one sample and the e32 `vremu.vv` VL4/four-chain row is a correctness-passing high outlier (90.36 CPE). Do not use these data to calibrate GCC cost units or infer signed/width-specific costs. Next, inspect DIV/REM reach in existing workloads and test a single shared unsigned per-estimated-lane cost only if the exact compiler path is exercised. The separate slide/gather suite remains QEMU/opcode-validated only; do not infer hotness from assembly. Keep transfers/reductions separate to avoid absorbed broadcasts and double-counted recurrence costs. | Accepted-image/driver provenance, per-case raw/control/adjusted cycles, operation codes and target costs, source/dump reach, correctness and falsifiable cost/codegen prediction. |
| CHIA agent workflow | Two proposal-only Codex calls completed using the existing Python 3.10/Ray/CHIA runtime, `gpt-6-sol`, and SHA-256-bound memory characterization evidence. Its indexed setup/request hypothesis is preserved with reviewer notes under `hardware_review/characterization/memory-scalar-v1/`; the review limits “active elements” to compiler-estimated lane counts and requires a separate direct-strided ablation. The first call did not build, queue, or dispatch. A second proposal-only call then used the hash-bound e32/stride-176 target result; its generated proposal and review are recorded under `hardware_review/characterization/nab-stride176-v1/`. Review corrected runtime-VL wording to compile-time estimated lanes (`cnunits`) and identified the proposed setup record as per vector-body iteration, not one-time loop setup. No patch, queue change, or hardware dispatch came from either proposal. | Evidence hashes/source locators, proposal/feedback history, schema validation, and existing build/QEMU/codegen admission; two reviewed proposals based on explicit current evidence. |
| Cactu and measurement lane | Cactu pilot-role2 ended with return code 1 after 17,979 seconds; no stage watchdog receipt exists, so watchdog attribution remains an inference. The matching orphan was stopped through the reviewed exact-job helper; postflight found no FireSim driver or screen and passed idle preflight. The other accepted worker was not touched. | Cactu remains deferred with no accepted workload result. Preserve its artifacts; do not restart until a development-workload improvement justifies generalization. Reuse both workers for separate, admitted application and characterization tasks after fresh preflight. |

The new e32, 176-byte-stride screen passed on the accepted target: 12 cases,
12/12 warmups and 84/84 repeats, with raw target cycles retained separately
from matched-control subtraction. Raw median cycles per 100,000 loop iterations
for vector loads at VL1/2/4 were 9.000/9.001/14.001; scalar load batches were
3.000/4.000/6.000. Vector stores were 9.000/9.001/20.000; scalar stores were
3.000/4.000/6.000. The approximately two-cycle control makes adjusted scalar
values especially subtraction-sensitive. This is a fixed hot-address,
single-destination screen with distinct scalar/vector routes; it does not
calibrate GCC cost units, establish NAB application performance, or choose a
strided coefficient. See the
[machine-readable result](hardware_review/characterization/nab-stride176-v1/summary.json)
and [interpretation](hardware_review/characterization/nab-stride176-v1/README.md).
Before changing the direct-strided model, trace whether the relevant RTL/GCC
path is better represented by estimated lane requests or DLEN execution
groups, then compare a narrowly scoped candidate against neutral x1, stock,
and Rocket controls. A reviewed proposal-only CHIA call can use this
hash-bound hardware record; no patch or queue action is authorized by that
proposal.

Software diagnostics, workload-code analysis, and guest preparation can proceed
in parallel when resources permit. FireSim execution remains sequential per
worker and only the designated hardware owner may dispatch. Do not wait for a
comprehensive framework or for one mechanism to improve performance before
testing the next independently understood mechanism.

### TSVC-RVV primary-evaluation addendum (2026-12-04)

TSVC-RVV is now the primary CHIA calibration and evaluation workload; SPEC is
secondary application validation and remains deferred until kernel-level
improvements justify it. Reuse the pinned upstream kernels, existing full-suite
screening and code-generation analysis, and current fixed hardware configuration
(Rocket + Saturn, VLEN=256, DLEN=128). Keep optimization, validation, and held-out
sets frozen and disclose kernels already used in model development. Do not
hand-vectorize evaluation kernels. Include scalar, stock GCC, Saturn-parent,
numerical-only, and structural-plus-numerical CHIA roles under comparable
budgets where correctness and execution permit.

The first fixed small batch reached hardware but is not a performance result:
QEMU showed the requested primary/reference selectors, while target UART showed
unexpected extra loops after the same selectors, a scalar-role load fault, and
a stock-role stall before completed initialization. The 900-second manager
invocation was bounded and the exact driver was stopped; no target cycle rows
were accepted. Preserve this failed sample and investigate selector state and
the initialization path before reusing the batch. This result is not an
explanation of historical TSVC timeouts or the s114 correctness failure.
Continue other short TSVC batches once they pass exact selection and correctness
gates; do not block the campaign on panic or TraceRV work. Keep cycle results
exploratory until completion/order semantics and independent-boot repeatability
are validated. Use per-kernel outcomes, correctness/execution coverage,
regressions, and defined matched-set aggregate speedups; report exclusions.

Publish model code/patches, tests, source references, sanitized decision summaries,
protocols and result manifests. Keep licensed sources/inputs/outputs, raw assembly,
binaries, manager logs and credentials private. A phase completes only when its
listed evidence exists; this draft does not mark those implementations complete.

### Original portable TSVC isolation (2026-12-04)

To determine whether prior runtime and selection failures are specific to
TSVC-RVV, the campaign includes an isolated diagnostic from the original
portable C TSVC source. The first case, s000, is a standalone extraction of the
original `X[i] = Y[i] + 1` loop with only its initialization and full-array
oracle. It links neither the TSVC-RVV selector nor explicit RVV reference
intrinsics. Its scalar-only and ordinary GCC auto-vectorized ELFs both pass
QEMU correctness, and their semantics and deterministic inputs match TSVC-RVV
s000. This is not standardized-suite evidence or hardware performance data.

The first Saturn pilot was admitted to worker 1, but normal FireMarshal image
construction is blocked because its action graph marks the accepted base image
stale after historical dependencies disappeared. Do not let the inherited
graph rebuild the accepted base. A narrow `locked-rootfs-overlay-v1` path is
under local review for this fixed diagnostic: FireMarshal `ConfigManager`
resolves the normal distro run-script builder, then the adapter removes
inherited host-init, kernel, firmware and trigger-file inputs, uses the exact
platform-locked rootfs as an input-only file, and directs the fresh image and
mount paths into the private stage. Its `--plan-only` mode must show the exact
image target, no task dependencies, and no protected target before construction.
The FireMarshal checkout is derived from the accepted rootfs path and checked
against the pinned Chipyard gitlink. If that graph or source binding is
rejected, or the accepted rootfs hash changes, stop. If manager graph review
and image verification pass, run one paired scalar/stock pilot. Continue
TSVC-RVV debugging independently; adopt original portable TSVC as the primary
suite only if hardware execution demonstrates a reliable path and broader
kernel coverage preserves comparable semantics, flags, and inputs.

For standalone original-C diagnostics, progress reporting must use the
benchmark process's inherited stderr (or another channel proven not to fail
benchmark startup); it must never gate `main()` on opening `/dev/console` or a
per-process device path. Keep scalar-only roles free of explicit RVV reference
intrinsics, use the same original kernel body and initialization for compiler
variants, and perform the independent full-array/scalar oracle outside the
timed region. These extracted-kernel results are diagnostic coverage, not a
standardized full-suite result.

### Direct-strided store-cost split candidate (2026-12-05)

CHIA's evidence-informed follow-up separated GCC's existing
`vector_strided_request_store` cost record from the shared direct-strided
request multiplier. The new Saturn-only parameter defaults to 1, preserving
the previous profile. On the bounded portable s2102 kernel, the parent trace
has body cost 9 at estimated VF 8 and rejects vectorization; store-request=0
reduces the candidate body cost to 1 and changes the selected code to an RVV
strided store. The parameter remains experimental: this is one decision
boundary and does not justify globally treating Saturn stores as cheap.

The exact matched parent/store-request-zero ELFs now have a fixed generic-C
contract, source/profile/patch hash checks, a reproducible build script,
full-array QEMU correctness and a local code-generation record. QEMU timing is
discarded. One bounded target pilot may establish exploratory hardware
feedback; final interpretation still requires counter scaling and repeated,
balanced runs. Test other direct-strided store shapes and unchanged load/
indexed controls before retaining a global coefficient. Continue expanding the
original portable TSVC batch in parallel rather than making s2102 the only
evaluation kernel.

### Store-only direct-strided request split: implementation checkpoint

**Updated target status (2026-12-05):** The exact parent and store-request=0
programs completed one paired worker-1 pilot. Parent reported 197,276,028
cycles; store-request=0 reported 38,018,730 cycles. Both passed the full-array
oracle with hash `acd96c78c2c8fb25`, zero mismatches, and clean guest shutdown.
The one-boot, parent-first result is exploratory (5.19x ratio), not a validated
performance claim: scale/completion gates, reversed order, and independent
boots remain outstanding. See the sanitized pilot result JSON and private
archive identity in `SATURN_COORDINATION.md`. The single-kernel runner now
relays captured progress stderr into UART before role end; its ordering test
and the relevant 114-test local suite pass. Continue with multi-kernel
portable TSVC, held-out trip counts/strides, and unchanged load/indexed
controls rather than promoting a global store coefficient from s2102 alone.

The local s2102 store-request split changes GCC's final vectorization decision:
the matched parent rejects the vector candidate (body cost 9 at estimated VF
8), while store-request coefficient 0 selects a VLA strided-store path (body
cost 1). Its emitted `vsse32.v` is EEW32/EMUL=m1 with a 1024-byte stride. Both
exact programs pass the full identity matrix oracle in QEMU. The exact pair
also completed one correctness-passing target pilot, reported above; do not
confuse that exploratory single-boot sample with validated performance.

The second CHIA feedback call proposed a new matched-demand cost representation
after its first response merely repeated the already tested split. It would
represent elementwise store demand shared by scalar and vector choices without
dropping request cost from absolute accounting. The source trace shows an
interesting s2102 boundary, but equal estimated request counts do not prove
equal hardware service. Only local source/trace feasibility work is currently
justified, with double-count protection and direct-strided-load/indexed
negative controls. Do not implement or promote the new term until this audit
passes; continue held-out trip-count/stride and multi-kernel portable TSVC
evaluation in parallel.

### s2102 repeated-pair and CHIA tie proposal update (2026-12-05)

The exact parent/store-request0 ELF pair completed two fresh, scale-gated,
correctness-passing worker-1 boots in opposite role orders. Both roles passed
the full-array oracle at 25/50/100 sweeps with FNV-1a
`acd96c78c2c8fb25`, and both passed the 1x/2x/4x cycle-scaling gate. The
parent/candidate ratios were 5.12x/5.20x/5.21x in the parent-first sample and
5.14x/5.20x/5.18x in the candidate-first sample. The same candidate ELF also
failed the final scalar oracle in a worker-2 run. Since both successes are on
worker 1 and the worker-2 failure is unresolved, correctness is not yet
reproducible across all observed environments. The cycle adapter still marks
semantics unverified and `timing_valid=false`; retain these as exploratory
counter observations, not performance claims. Stock Rocket is a
provenance-bound byte-identical parent alias, not a separately executed role.
The full identities and outcomes are in the
[`s2102 repeated-pair summary`](hardware_review/characterization/s2102-store-request0-two-boot-summary-20261205.json).

In response, CHIA proposed an exact-zero-savings tie exception for one
direct-strided-store case rather than deleting store request cost. GCC source
confirms the current `<= 0` rejection is reachable at s2102's
`1*8 - 8 = 0` boundary. This is a valid decision-boundary hypothesis, but a
tie only says the current model predicts equal body cost; it does not show
vector code is faster. The candidate predicate and codegen reach must be
screened across direct-store ties, non-ties, loads, indexed memory, and
ordinary controls before implementing. Keep the proposal deferred until
that local screen and the cycle-semantics/correctness gates are addressed.

Separately, the direct-strided request=2 versus parent comparison has been
reproduced for nine hot-memory kernel cases across two workers/boots. It
scalarizes all nine: it is faster in the recorded samples at N=8/16 but slower
at N=32, with request2/parent median ratios reproduced within 0.1 percentage
point. This reinforces the trip-count-dependent boundary and rejects global
request=2. The associated CHIA entry=16 proposal is not a new candidate: that
coefficient has already been evaluated on stride-176 N=24/32/48 and direct
store controls. Treat any follow-up as reversed-order/reproducibility work,
not as another independent coefficient discovery. See the machine-readable
two-boot summary in `hardware_review/characterization/` and the existing
`direct-strided-entry16-two-worker-results-20261204.json`.

### Integrated short-trip request implementation checkpoint (2026-12-05)

CHIA's bounded direct-strided short-trip request proposal was implemented and
built in an isolated GCC 15.1 source/build directory. The new override defaults
to zero; under default flags its complete nine-kernel benchmark ELF matches the
saved parent ELF byte-for-byte. Setting the override to two changes the final
codegen decisions to scalar for all six N=8/16 kernels and leaves all three
N=32 loops vectorized. This matches the proposal's predicted boundary. Scalar,
stock, parent, global request=2, and conditional variants passed full-array
QEMU correctness at VLEN128 and VLEN256. QEMU timing is not used.

The integrated conditional ELF has not been measured on target. CHIA's
post-build follow-up repeated the <=16 gate and labeled performance as
improving without target data; the review rejects that performance prediction
as unsupported. Treat this as validated implementation reach/codegen and
correctness, not a speedup. The `<=16` classifier remains a small-family
hypothesis. Trip counts 17–31, unknown trips, indexed memory and ordinary Rocket
controls still need local screening. Stride-176 N24/32/48 is distinct evidence
and does not support a universal trip-only threshold.

The s2102 request-zero scale-gated pair remains exploratory. Two worker-1 boots
in opposite orders pass correctness and 1x/2x/4x scaling, but one worker-2
candidate run fails its final scalar oracle. `rdcycle` semantic validation is
still open and the results remain marked `timing_valid=false`. Preserve both
successful and failed evidence; do not call the 5.1x counter contrast a
confirmed performance improvement. See the current
[`coordination checkpoint`](SATURN_COORDINATION.md), the
[`integrated candidate record`](candidates/saturn-direct-strided-shorttrip-request-v1/README.md), and the
[`post-build CHIA review`](hardware_review/characterization/chia-entry16-generalization-followup-20261205/postbuild-review.md).

The first bounded target pilot has since completed; see the dated result below.
The accepted FPGA/driver/base artifacts remain frozen. The result is
exploratory only and does not validate target counter semantics.

### First short-trip target pilot (2026-12-06)

One worker-2 boot ran the fixed five-role contract (scalar, stock, parent,
global request=2, conditional shorttrip) across nine direct-strided cases.
All roles exited successfully, all exact full-array oracles passed, all 225
role/kernel/trial rows were collected, and the guest shut down cleanly. The
machine-readable receipt includes raw per-call samples, medians, ranges,
adjusted values marked diagnostic, exact ELFs, image identities and the
private-evidence archive hash:
[`shorttrip-request-v1-worker2-sample001-20261206.json`](hardware_review/characterization/shorttrip-request-v1-worker2-sample001-20261206.json).

The shorttrip codegen matches the proposal boundary: scalar for N=8/16 and
parent vector code for N=32. In the one-boot readings, shorttrip is close to
the scalar role for N=8/16, and close to parent at N=32; global request=2 is
also close to scalar at short trips but slower than parent at N=32. This is
useful exploratory evidence that trip-selective costing avoids the large-loop
regression seen with a global surcharge. It is not a certified performance
claim: this contract has no target 1x/2x/4x scaling gate, the counter semantics
are not certified, role order across binaries is fixed, and the sample is one
boot on one worker with outlier trials. The corrected raw values and ranges
must be retained; control subtraction is diagnostic only.

Next validation should keep all five ELFs frozen, add an explicit counter
scaling/completion gate, and perform an independent boot with reversed role
order if the fixed runner can support it without relaxing the contract. Check
whether worker1 has a usable pinned FireMarshal/rootfs construction path before
using it for the independent repeat. Do not promote the coefficient or claim
improvement from this pilot alone. Feed the N=8/16 versus N=32 results to CHIA
as evidence for its next proposal, including the global-request regression.

### CHIA follow-up after the first target pilot (2026-12-06)

The existing CHIA structural proposer runtime was recovered using the already
installed private Python environment; no dependency install or new framework
was needed. Its first post-pilot proposal repeated the implemented `trip <=16`
request-cost branch because the prompt did not include that prior proposal.
We rejected that draft as duplicate feedback and persisted the review. After
binding the prior CHIA proposal, its review, and the new pilot data, CHIA
shifted to a distinct N=24 decision-boundary experiment. It proposes comparing
scalar, parent, and global request=2 on one-load/two-load stride64/stride512
cases, plus two boots, reversed role order, and 1x/2x/4x scaling. The generated
proposal, evidence manifest, and coordinator review are in
[`chia-shorttrip-feedback-20261206`](hardware_review/characterization/chia-shorttrip-feedback-20261206/).

This is a measurement-only proposal, not an implementation or improvement.
The N=24 point is missing for this direct-strided request-cost family; prior
stride-176 N=24 entry-cost results are a different workload/configuration and
must not be used as a substitute. Before staging, compile the exact N=24 roles
with the existing GCC and source, inspect the cost trace/assembly, and omit
the conditional ELF from hardware runs if it is byte-identical to parent (but
record that equality). The target protocol must make the scale gate explicit
and require accumulated result dependence, full-array correctness, clean
shutdown, and an independent reversed-order boot. Even passing those checks
does not by itself certify Rocket `rdcycle` semantics. CHIA's earlier duplicate
is a process-learning result: subsequent proposal context must include the
already implemented candidate and prior proposal outcome to prevent proposing
the same branch again.
### Fixed target contract for short-trip request candidate (2026-12-06)

The integrated CHIA candidate now has a fixed generic-C workload contract at
`microbench/generic_c_lane_v1/direct-strided-shorttrip-request-v1.json`. It
binds five locally validated executables (scalar, stock, Saturn parent,
global request=2, and conditional shorttrip), the nine exact trip-count / stride
cases, source and proposal patch hashes, and the existing full-array output
protocol. The private, bundle-verified payload is
`/scratch/trazzaque/Corey/saturn-shorttrip-request-v1-build-20261205/pilot-bundle-v1/`
(manifest SHA-256
`05674ce64da5745e9ffac41482b71a94cc08b432c259afa416897a4073fb5308`).

This contract preserves the existing five-trial cycle harness and alternating
case/control order, but it does not add a 1x/2x/4x scale gate. It explicitly
marks `rdcycle` semantics unverified and timing invalid for final claims. Thus
the proposed target run, if admitted by the existing guarded path, is only an
exploratory comparison to obtain feedback for this integrated compiler build.
No target stage or execution has been created in this checkpoint. A new
formal worker preflight is required because the last successful read-only
receipts expired at 00:03 UTC on 2026-12-06.

## V2 experimental integration update (2026-12-07)

The comprehensive V2 executable now exposes a separately ablatable scalar-IV,
scalar-backedge, and vector-backedge accounting mechanism for fully-with-length
direct-strided-store loops. These controls are default-off in the conservative
V2 profile; a named balanced candidate turns them on. The change was proposed
by CHIA round3 and compiled into the same V2-capable GCC build. It demonstrates
why a structural term can be implemented without being promoted: the corrected
local trip sweep reproduced the N17 decision but also reproduced N23/N24
vectorization, while vector-backedge-only had no codegen effect. This candidate
is not validated for correctness or target performance and is not promoted.

The current V2 context has a new immutable evidence snapshot, registry v28,
and inventory v8. Preserve the earlier V2 context and round1-round3 snapshots.
Use the corrected loop-control screen as negative feedback for CHIA and for
future integrated-model reasoning; do not treat the invalid first trip sweep as
evidence. Target hardware remains subject to fresh admission, exact correctness,
and per-kernel measurement gates.

## Comprehensive V2 execution update (2026-12-07)

The executable V2 profile now includes independently parameterized integer
ALU/multiply and FP operation classes, configurable VLEN/DLEN group costing,
indexed setup, separate direct-strided load/store request terms, integer
DIV/REM element service, and default-off scoped scalar/vector loop-control
terms. These are component-level representations in one GCC source/build, not
validated hardware-cycle equations. Contiguous transfer-byte costing,
segmented transposition, register-pressure spill prices, reduction recurrence,
permutation/transfer synchronization, and overlap remain parent behavior until
source and workload evidence identifies non-overlapping cost consumers.

CHIA round4's indexed setup 1→2 proposal produced a compiler-local codegen
boundary on an ordinary C kernel (N32/N64 vector to scalar); QEMU correctness
passed and s2102 controls were unchanged. CHIA round5 therefore requested a
single target comparison before coefficient acceptance. This proposal does not
establish that scalarization improves Saturn performance. See
`SATURN_COORDINATION.md` and registry v30 for bound evidence.

### Comprehensive V2 feedback checkpoint (2026-12-07)

The comprehensive experimental V2 model now includes the CHIA round12 NF2
segmented-load group-cost consumer using raw pre-lowering data-reference group
metadata. That implementation reaches GCC's hook on the ordinary-C AoS probe
and changes the vector estimate 4→8 at residual-service=1, but does not change
assembly. Its default remains zero. The earlier reachability screen remains in
the immutable history as the result that motivated the representation change.

The FP32 vector-divide cost consumer is also compiler-reachable: coefficient
0/1 retains vector division, while 8/64 crosses one unknown-trip loop to
scalar division. Exact parent and element-cost-8 outputs pass a new N=257
full-array QEMU oracle. This establishes correctness for those outputs, not
Saturn performance or a globally appropriate coefficient. CHIA round13
proposes a balanced target discriminator only; it does not select a value.

The next integrated-model revision remains experimental. Do not promote either
segmented residual service or FP divide element cost without a target result,
per-kernel measurement validation, and fixed-suite/held-out evaluation. Registry
v43 and inventory v23 preserve this status and the immutable round14 proposal
context.

### Comprehensive V2 QEMU and target-readiness update (2026-12-07)

The revised NF2 grouped-load consumer now passes its exact N=64 full-array QEMU
oracle. Residual service zero and one generate byte-identical executables in
this case; the estimate changes but the compiler decision does not. The main
V2 profile remains neutral for this component.

CHIA's round14 FP32 DIV proposal repeats the round13 parent-vs-element-cost-8
target request. It is now correctness-ready because both exact vector and
scalar binaries pass QEMU. The proposal chooses no value and remains a
measurement-only revisit. The proposal's snapshot summary contains a stale
registry-version label and omits the latest segmented QEMU evidence; review and
registry v45 record this as an evidence-summary quality issue. Do not count
round14 as a new structural improvement.

The next research priority is fresh worker admission and a batched hardware
comparison of distinct stock/V2/diagnostic binaries, not another compiler-local
coefficient-only proposal. The only recent SSH check established manager
connectivity; the Dec 6 worker preflights are expired. Continue local whole
suite evaluation while hardware admission is refreshed; preserve the exact
experimental profile and require per-kernel correctness, scale/completion,
repeated samples, and fresh task identity before timing conclusions.

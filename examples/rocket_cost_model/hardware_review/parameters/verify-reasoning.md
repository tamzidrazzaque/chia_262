# Independent quantitative and methodology verification

Source-only review of all 28 reports and MODEL_DRAFT.md. No builds, hardware runs, workers, timing results, or code changes. Reports are mostly sound about source structure, but their agreement does not establish numerical calibration. Several counting and profitability claims require corrections. A concrete compiler-model program is defensible; a replacement vector of 28 calibrated integers is not.

Aliases: G=<gcc-source>/gcc; S=<chipyard-source>/generators/saturn; R=the sibling rocket-chip. References below are original sources at TASK.md pins. I inspected original cost selection/adjustment, generic count/reduction/profitability paths, estimate hook, IRA mode legality, sequencer progression and segment buffer handshakes. Precise application to an actual generated loop still requires cost-record and lowering correspondence; no such new compilation was performed.

## Findings that change the synthesis

### 1. Reconcile estimated width before assigning hardware occupancy

G/config/riscv/riscv-v.cc:5697-5730 implements estimated_poly_value. With nonconstant/scalable BITS_PER_RISCV_VECTOR its likely/minimum answer is val.coeffs[0]. riscv.opt:650-661 initializes the option to scalable. riscv.cc:10496-10556 builds vector chunks from TARGET_MIN_VLEN. Thus legal length-agnostic compilation for the stated rv64gcv_zvbb flags can estimate minimum128 while the pinned target implements256 (S/chipyard/SaturnConfigs.scala:33-37). There is no Saturn256 tune estimate in this hook's default path. This is conservative legal compilation, not a correctness defect.

Do not insert actual256 occupancy into only VIC while leaving assumed_vf and lane-scaled helper charges at minimum128. GCC explicitly compares SIC*assumed_vf-VIC (G/tree-vect-loop.cc:5109-5110). For a full M1 e32 add, a consistent minimum128 scenario is four useful elements and one DLEN128 group; a consistent actual256 scenario is eight useful elements and two groups. With scalar add cost1, the respective ideal arithmetic savings are 4-1=3 and 8-2=6, both 0.75 per useful element. Mixing four with two gives 0.5 per element and changes the incentive artificially. This example isolates arithmetic service and excludes setup/dependencies; it is not an elapsed-cycle estimate. Fixed VLS128 forms can actually operate on four elements on256 hardware and should retain their actual fixed VL, not be doubled.

A tune-specific likely width is a useful separate model change. Raising the ISA minimum or selecting fixed-vector-bits semantics changes mode availability, VF, tails and lowering as well as estimation, and requires a new baseline. Even a tune-only estimate change is a distinct experimental treatment, although it preserves legal ISA minimum. Do not compare its result with an old baseline as evidence that new cost integers alone worked. Individual mixed-width/SLP modes need their own polynomial/type accounting; there is no universal factor-two correction.

### 2. NF4: steady resource bounds differ from finite instruction completion

Original S/mem/LoadSegmenter.scala:34-42,49-61 increments one element after its field chunks. SegmentBuffer.scala:60-68,89-103 marks a bank full only on row completion/tail and then emits one field per output handshake. A second bank permits overlap. It cannot output the initial tile before its fill completes or eliminate the final drain.

For full M1 VLEN256 NF4 load with all data available, no masks/pages/backpressure, e=1 or4 bytes:

| EEW | VL | Tiles | Fill per tile | Drain per tile | Total fill/output demand | Ideal isolated local schedule |
|---|---:|---:|---:|---:|---:|---:|
| 8 | 32 | 2 | 16 | 4 | 32 / 8 | 16+max(16,4)+4=36 opportunities |
| 32 | 8 | 2 | 4 | 4 | 8 / 8 | 4+max(4,4)+4=12 opportunities |

These local schedules start from empty buffers, use continuously available inputs/ready outputs and count the clock opportunities containing handshakes. They exclude input availability, frontend, compactor, VRF and response stalls. They are not target instruction timing. The source's registered full/empty transitions are respected by starting a tile's drain after its last fill acceptance. Additional gaps elsewhere may extend the schedule.

MODEL_DRAFT's max-stage counts32 versus8 and residual24 versus0 above an assumed base8 are valid *resource lower bounds*. They are unsuitable as finite instruction completion predictions or evidence for segment_permute_4=6 versus0. Under the same deliberately simplified isolated-local normalization, residuals over8 are28 versus4, or7 versus1 per four conventional field records. Neither set establishes a field value: ordinary-load latency/startup was not included in that base8, so the subtraction does not isolate the true incremental segmented cost. Even the lower-bound difference has different semantics from marginal runtime when memory dominates. Preserve both resource demand and finite startup/drain explicitly; do not call zero residual zero hardware overhead.

Stores require separate tile sizes. S/mem/StoreSegmenter.scala:30-38 caps byte tiles at eight rows; SegmentBuffer.scala:207-229 makes a tile drainable after all fields and emits row chunks. A load-derived first-result or startup rule cannot simply be reused for stores.

### 3. NF times p is conventional counting, not universal counting

I inspected G/tree-vect-stmts.cc:11369-11417. SLP lane loads set ncopies=vec_stmts_size/group_size, then increment n_adjacent_loads once per copy; unused-result gaps are a separate charge. Conventional load statements are each visited. Stores explicitly add group_size per copy (:9280-9283). Therefore complete conventional loads/stores have NF*(base+p), but complete single-tuple SLP loads can have a single base+p record through this path. Reports for NF6/7/8 identify this; NF2/3/4/5 need the same caveat. The NF2 wording that copy-count division alone establishes per-field scaling is insufficient. Correct counting first, or a contextual whole-tuple cost divided by NF undercharges the SLP path.

Segment adjustments only cover vector_load/vector_store (G/config/riscv/riscv-vector-costs.cc:1130-1186), not unaligned kinds. Tuple/optab legality also precedes costing; VLS initializer existence proves no reachable VLS tuple. NF2/3/4 should adopt the explicit VLA-versus-VLS qualification used in NF5/6/8. Legal matching-EEW maximum LMUL is4 for NF2,2 for NF3/4,1 for NF5-8; mixed widths use EMUL. These limits prevent arbitrary NF8 M8 occupancy examples.

### 4. Repair native irregular memory records without multiplying lanes twice

Original G/tree-vect-stmts.cc:11603-11612 and9481-9490 record estimated cnunits scalar_load/store for native IFNs; the target add hook then multiplies count*stmt_cost (riscv-vector-costs.cc:1285-1291). Named gather/scatter fields are bypassed. This includes strided IFNs using VMAT_GATHER_SCATTER, not solely statements flagged STMT_VINFO_GATHER_SCATTER_P. Native paths must also be distinguished from real scalar baselines and fallback scalarization.

An eventual native group cost C must replace the existing N*s surrogate. Adding C gives N*s+C and double-counts service; returning C as a per-unit adjusted stmt_cost gives N*C and multiplies lanes twice. Either record native groups with count1 and a suitable cost kind, or preserve N with an explicit per-element estimate whose sum equals C, including setup only once. Integer division C/N loses rounding information; an aggregate replacement is cleaner. Index-array loads and separately costed conversions must remain separate; expansion-only index extension/scaling needs explicit coverage when absent from records.

For one same-VF scalar read and one native gather of N elements, derivative of body savings with respect to scalar_load is F-N (more generally F*L-Q). For F=N it cancels; increasing scalar_load does not independently penalize that gather. The same holds for stores. Under actual M1 e32 VL8, ordinary aligned contiguous traffic needs2 requests and an unmasked nonsegmented indexed operation8 requests in the ordinary generator (S/mem/AddrGen.scala:42-95). This is4x request work, not4x elapsed time or a calibrated gather constant. Masked indexed requests can fall while checking/index traversal persists; no blanket active-fraction multiplier is justified.

### 5. Zero phantom materialization is not zero scalar-input latency

G/tree-vect-stmts.cc:916-930 can record prologue scalar_to_vec although final lowering can use .vx/.vi/.vf. S/backend/Backend.scala:281-286 splats the issued scalar directly into FU input; a preceding vector-register write need not exist. The defensible zero is *incremental standalone materialization* for a proven absorbed source. It does not erase scalar producer readiness, FPR access, frontend issue, configuration or dependent consumer delay. A target hook must establish an eligible lowering and account for multiple users: eliminating a shared splat's cost for every consumer independently can remove necessary materialization for other uses.

Typed broadcast/extract defaults are base1+regmove2=3; constructors are estimated N*(1+2), without a second adjustment (G/riscv.cc:12517-12551; riscv-vector-costs.cc:1120-1129). Distinguish exact element-zero moves, full splats, heterogeneous constructors and whole reductions. G/tree-vect-loop.cc:5384-5401 represents supported fold-left body work as vec_to_scalar, while :5444-5449 separately records ordinary epilogue reduction arithmetic and extraction. Price full recurrence only in the former; charging it again to the latter extraction double-counts reduction work.

The four regmove reports correctly qualify allocator effects. I independently checked riscv.cc:9740-9781 and ira.cc:1544-1584: ordinary scalar and vector classes cannot both admit the same mode, so IRA's normal same-mode matrix does not query these cross-file entries. Hook existence at riscv.cc:9650-9676 proves a consumer definition, not changed allocation/spills. LRA direct cost==2 tests remain possible consumers requiring a reaching RTL example. Preserve allocator semantics while changing vectorizer transfer costs; do not promise allocator improvements.

### 6. Branch direction arguments omit the static threshold

The two branch reports correctly distinguish predicted outcomes from recovery and correctly restrict the fields mostly to guards/peeling. Their examples saying a larger scalar outside charge can favor vectorization need a narrower conclusion. Runtime profitability subtracts SOC, but G/tree-vect-loop.cc:5223-5273 explicitly computes the static estimate with +SOC and takes max(static,runtime). Increasing scalar outside branch cost can lower the runtime threshold while raising the static threshold. No general claim about final vectorization direction follows without both gates and trip-count knowledge. This is a methodological correction, not evidence for different branch constants.

## Per-parameter verdicts

Supported means source/category conclusions are supported, not that a default has been validated. Needs qualification identifies a specific missing condition. All28 defaults match the manifest/source tables. No report establishes a universally calibrated replacement integer.

| Parameter (default) | Verdict | Concrete qualification/correction |
|---|---|---|
| int_stmt (1) | Needs qualification | Opcode/group split supported; use same expected width as VF and account for copies before occupancy. Do not infer a global upward GCC weight from actual256 alone. |
| fp_stmt (1) | Needs qualification | Same width/count requirement; independent FMA group initiation differs from dependent recurrence and elementwise DIV. |
| align_load (1) | Supported with limits | Byte/offset request model belongs here for natural alignment; request counts are demands, not additive full latency. Width estimate must be consistent. |
| align_store (1) | Supported with limits | Shared egress plus ack-window demand; no universal2. VL/masks determine extent; ack latency is not charged per lane without overlap. |
| unalign_load (2) | Supported | Element misalignment/legality differs from16-byte offset. Do not declare globally dead: conditional routes/flags matter. |
| unalign_store (2) | Supported | Same distinction; unaligned base replaces aligned base and bypasses segment additions. |
| gather_load (1) | Supported | Native bypass proven; include strided IFN sibling, replace rather than add surrogate. Named field globally unreachable remains unproven. |
| scatter_store (1) | Supported | Same native bypass/counter correction; scalar_store retuning is not a substitute. |
| segment_permute_2 (1) | Needs qualification | NF2*p conventional only; SLP asymmetry and VLA tuple reachability require explicit wording. Finite fill/drain survives wide EEW. |
| segment_permute_3 (1) | Needs qualification | NF3*p conventional only; non-power-two NF support sound. Max resource demands omit finite startup. |
| segment_permute_4 (1) | Needs qualification | NF4*p conventional only; width-dependent32/8 demand valid but isolated ideal36/12. Zero stage residual is not zero segment overhead. |
| segment_permute_5 (1) | Needs qualification | NF5*p conventional only. EEW32/64 row splitting and byte store tile cap supported; actual record count must normalize residual. |
| segment_permute_6 (1) | Supported with limits | Correct SLP/width/direction caveats; max bounds require separate finite startup. Positive demand excess is not necessarily exposed runtime. |
| segment_permute_7 (1) | Supported with limits | Same; cannot infer a calibrated residual or dynamic bottleneck from source-only row counts. |
| segment_permute_8 (1) | Supported with limits | Correct byte load/store count asymmetry and SLP caveat; wider matched rate still has initial fill/final drain. |
| permute (1) | Supported with limits | Elementwise gather/compress versus group slides sound; prospective expansion and setup region must be identified before assigning costs. |
| scalar_to_vec (1) | Supported with limits | Base+move accounting sound; zero only proven absorbed materialization, not transfer/readiness latency. Constructors require consistent estimated N. |
| vec_to_scalar (1) | Supported | Whole fold-left versus plain extraction distinction is actionable; region and separate arithmetic record prevent double-counting. |
| gr_to_vr (2) | Supported | Correct allocator non-reachability caveat; separate vectorizer rule, zero only absorbed write. |
| fr_to_vr (2) | Supported | Same; FPR provenance does not imply FP execution sequencer or a standalone transfer. |
| vr_to_gr (2) | Supported | Element-zero extraction independent of LMUL occupancy; no demonstrated allocator benefit. |
| vr_to_fr (2) | Supported | Same; null-type records bypass additive regmove and loop live-out coverage is incomplete. |
| scalar_int_stmt (1) | Supported with limits | Split iterative MUL/DIV from ALU; raising scalar cost also raises vector guards/helpers, with thresholds considered jointly. |
| scalar_fp_stmt (1) | Supported with limits | Type classification differs from execution domain; dependencies and iterative occupancy require separate rules. |
| scalar_load (1) | Supported | F*L-Q sensitivity/cancellation sound conditional on matching VF/N; cache route makes global scalar-relative direction unresolved. |
| scalar_store (1) | Supported | Same cancellation; finite store tags bound throughput but do not establish achieved rate. |
| cond_taken_branch (3) | Needs qualification | Hardware recovery reasoning supported; runtime threshold may improve while static threshold worsens. No global direction. |
| cond_not_taken_branch (1) | Needs qualification | Same static/runtime gate issue; one issue-slot prior is conditional, not additive elapsed delay. |

## Prioritized concrete compiler-model changes

1. **Establish consistent expected-width accounting and explicit cost-record normalization.** Keep legal ISA flags fixed for the initial model comparison. Introduce target expected width only as a labeled separate change; use it consistently for assumed VF, lane costs, groups and candidate comparisons. Preserve fixed-VLS lengths and ncopies. Record model units as resource service priors, not measured cycles.
2. **Replace native irregular-memory scalar surrogates with explicit group records.** Cover indexed and strided native IFNs, preserve scalar baseline/fallback behavior, count group once, and include contextual request/checker work. This fixes demonstrated reachability and coupling; increasing inactive gather/scatter fields does not.
3. **Normalize segment groups across conventional and SLP paths and aligned/unaligned categories.** Cost grouped hardware once, distribute only if necessary using actual record count, preserve tuple legality, split load/store and EEW/VL. Use finite fill/drain for short isolated operations and stage demand for sustained bounds. Do not set all p to zero or infer universal p from NF4.
4. **Separate transfer semantics.** Remove proven phantom splats, split element-zero insertion/extraction, full splat and constructor. Give fold-left/reduction-like body records their actual operation cost while keeping ordinary epilogue arithmetic plus extraction distinct. Keep allocator move weights independent unless a reaching allocator example justifies coupling.
5. **Split operation/resource classes before tuning broad arithmetic constants.** Ordinary group SIMD, mask-only, elementwise gather/compress, iterative divide, multiply-sequencer assignment and ordered recurrence need separate rules on both scalar and vector sides. Source pipeline depths cannot substitute for initiation/dependency models.
6. **Refine ordinary memory by actual expected byte span and beat offset.** Use shared TL request work and finite occupancy, with locality/dependencies as contextual terms. Keep strict element-alignment legality. Extend guard estimation only after including both profitability gates and actual lowering direction.

For aggregation, max(frontend demand, each sequencer's demand, shared TL demand, port demands, critical-path bound) is an optimistic bound when demands and dependencies are complete. It is not an attainable schedule: shared FIFO order, finite buffers and resource conflicts can make execution longer. Summing full stage latencies is also invalid for overlapping streams. A future practical model can retain conservative additive approximations but should state which service it represents, avoid repeated bottlenecks, and distinguish finite setup from per-iteration demand. Exact numerical fitting remains unresolved; the structural classification/count/reachability repairs above are concrete and actionable without pretending timing calibration exists.

## Final reconciliation with revised reports

After drafting this audit, I re-read the parent's updated MODEL_DRAFT.md and the new correction text in the segment/branch reports. The draft now explicitly distinguishes NF4 32/8 stage bounds from isolated36/12 local opportunities, states zero bound residual is not zero overhead, includes strided IFNs without GATHER_SCATTER_P, and documents minimum128 versus actual256 width consistency. All seven segment reports now carry the conventional-versus-SLP and VLA/VLS scope note; NF2-5 formulas are explicitly conventional non-SLP. Both branch reports now explicitly state opposite SOC signs and both thresholds. Those corrections resolve the corresponding textual defects identified above. Read the table's “needs qualification” for NF2-5 and both branches as **supported subject to the now-added qualification**, rather than an uncorrected rejection. The arithmetic width/normalization conditions and lack of calibrated constants remain material qualifications. Original evidence and the prioritized implementation recommendations are unchanged.

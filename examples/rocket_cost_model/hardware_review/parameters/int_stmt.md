# `int_stmt`: broad vector-operation prior, not integer pipeline latency

## Scope and recommendation

**Replace the constant conceptually with an opcode-, width-, and resource-aware rule. Keep exposed `int_stmt=1` only as an uncalibrated control until that rule or targeted measurements are available.** Source supports upward occupancy corrections for full-width vectors relative to one scalar issue unit, but does not support a universal replacement number. In particular, setting this field to 4 because integer multiply has four pipeline stages is unjustified. It also changes shifts, mask setup, conversions, and reductions.

Read-only manual analysis. No builds, hardware runs, benchmark timings, MCF/NAB evidence, or historical winning profiles were used. Source references use G=`<gcc-source>/gcc`, S=`<chipyard-source>/generators/saturn`, R=the sibling `rocket-chip`. The task identifies their pinned revisions as GCC `1b306039ac49f8ad91ca71d3de3150a3c9fa792a`, Saturn `dfe75de2a8868d51d42c20612821431a9fcf645e`, Rocket `55bcad0f59436de98ea510334121de8546b9e9d7`. This is source-level exact-target reasoning; the original FPGA builder netlist is unavailable.

## Definition, reachability, and decisions

`common_vector_cost::int_stmt_cost` is documented as the cost of integer vector operations excluding special categories (G/config/riscv/riscv-protos.h:224-229). Both VLS and VLA initializers are **1** (G/config/riscv/riscv.cc:379-404). The wrapper `<repo>/examples/rocket_cost_model/vector_cost_model.py:30-31,57-60,117-146` maps exposed `int_stmt` to that member, edits both VLS and VLA tables together, and attaches generic costs to Rocket. Thus the search cannot express distinct short fixed-length and full scalable-vector arithmetic costs. Changes are integral 1–64 (`:70-79`), so a downward change from default is unavailable.

Actual path:

1. Generic vectorizer analysis records cost items. `vect_model_simple_cost` uses `ncopies` or `SLP_TREE_NUMBER_OF_VEC_STMTS`, records body `vector_stmt`, and separately records scalar operand broadcasts as prologue `scalar_to_vec` (G/tree-vect-stmts.cc:895-930). `vectorizable_operation` reaches it after support checks (`:7052-7153`); shifts reach it too (`:6699-6703`). This is not an RTL instruction scheduler and the generic comment explicitly warns that a single modeled op can expand into several instructions (`:897-900`).
2. The overload derives `vectype` from `STMT_VINFO_VECTYPE`, not an ISA mnemonic (G/tree-vectorizer.h:2414-2437). `record_stmt_cost` stores count/kind/region/type and returns a preliminary hook estimate (G/tree-vect-stmts.cc:95-115). Stored items are later replayed through `add_stmt_cost` (G/tree-vectorizer.h:1948-1985), rather than the preliminary value being added a second time.
3. `riscv_vector::costs::add_stmt_cost` invokes `riscv_builtin_vectorization_cost`, optionally calls the adjustment hook, then records **count × unit cost**, preserving prologue/body/epilogue (G/config/riscv/riscv-vector-costs.cc:1255-1294). The adjustment switch has no `vector_stmt`/`vec_promote_demote` specialization (`:1115-1252`), so no opcode, LMUL, VL, SEW, dependency, or mask-density correction is applied to this field.
4. The builtin hook selects VLS costs only for a nonnull VLS mode, otherwise VLA, including null type (G/config/riscv/riscv.cc:12465-12471). `fp` is `FLOAT_TYPE_P(vectype)`, default false. **Both `vector_stmt` and `vec_promote_demote` select `int_stmt_cost` when that test is false** (`:12488-12509,12542-12543`). Classification therefore follows supplied vector type; a mnemonic-based integer/FP split is unsafe, especially for boolean results and conversions.
5. Recorded cost is accumulated by region with inner-loop frequency adjustment (G/tree-vectorizer.cc:1860-1887). Loop profitability uses scalar per-iteration cost × assumed VF minus vector body cost, rejects nonpositive savings, then accounts for outside overhead (G/tree-vect-loop.cc:5055-5199, especially :5109-5125). It also contributes to comparing legal vector strategies/modes and SLP scalar-vs-vector costs (G/tree-vectorizer.cc:1893-1906; G/tree-vect-slp.cc:9009-9021). Changing the weight can change whether/when to vectorize and which candidate wins; it does not directly alter FU execution latency or apply generally to hand-written RVV intrinsics/RTL instruction selection.

## What is charged, and what is separate

| Modeled item | Reachability of `int_stmt` |
|---|---|
| Supported nonfloating add/sub/bitwise/min/max, integer multiply and integer divide/remainder represented by generic operation modeling | `count × int_stmt` when classified `vector_stmt`; no ALU/MUL/DIV distinction in this hook |
| Integer shifts | Same base, via `vectorizable_shift` and simple cost; immediate/scalar/vector operands do not inherently change this base |
| Integer width promotion/demotion and widening arithmetic | `vec_promote_demote` or `vector_stmt`; multi-step cost records successive doubled instruction counts (G/tree-vect-stmts.cc:939-969) |
| Promotion invariant setup | Explicit `vector_stmt` prologue charges in that model (`:964-969`), so increasing this weight also penalizes some setup |
| Integer reduction finalization | When a direct reduction function is available, one epilogue `vector_stmt` plus a **separate** `vec_to_scalar` charge (G/tree-vect-loop.cc:5421-5449) |
| Fully masked-loop mask generation | Null-typed `vector_stmt`: `num_masks` in prologue and `num_masks-1` in body, hence charged as integer even without a data integer operation (G/tree-vect-loop.cc:4885-4910) |
| FP-classified `vector_stmt` / FP-classified promotion | Zero direct effect: `fp_stmt` instead |
| Loads, stores, gathers/scatters, `vec_perm`, scalar operations, branches, construction and explicit scalar/vector moves | Zero direct effect in the builtin switch; independent fields apply (G/config/riscv/riscv.cc:12498-12556) |

“Zero direct effect” is not “cannot change compilation”: those costs participate in the same profitability sum. A vector-only increase leaves scalar integer work priced by `scalar_int_stmt`, so it can suppress vectorization without repairing the corresponding scalar divide/multiply estimate. Also, reducing or widening a type can be classified using the vectorizer's type rather than input hardware domain; check the saved cost type for a particular conversion.

Normalization is **per estimated vector statement**, not per lane or 128-bit micro-op. The multiplier is compiler `ncopies`/SLP vector-statement count, not automatically LMUL group occupancy. Distinguish multiple architectural instructions already counted by promotion modeling from multiple internal groups per instruction. Adding both a full instruction count expansion and an extra instruction-count factor would double count; multiplying once by actual internal groups would instead model a missing occupancy dimension. Broadcast/setup, final extraction, memory, and branch terms must remain separate. Summing independent-resource work as elapsed time can overcount overlap.

## Original HDL facts relevant to this broad bucket

### Divider service is a serial per-element path

The pinned source has a more precise behavior than “vector divide is
iterative.” In the checked Chipyard snapshot (`f503763b0c702ac3c423e58d8cc9d0975796a8c2`),
`generators/saturn/src/main/scala/exu/int/IntegerDivide.scala` marks DIV/REM
instructions as both `elementWise` and `iterative`, instantiates one Rocket
`MulDiv` with a 64-bit datapath, and sets only `mulUnroll` in
`MulDivParams`. The inherited Rocket defaults are `divUnroll=1` and
`divEarlyOut=false`. The Saturn wrapper asserts stall while the divider is not
ready and while a valid vector instruction has not completed its current
element write; `last` is driven by `io.write.fire`. The response-ready signal
is also tied to write readiness. This couples acceptance of the next element
to completion/acceptance of the current result: it is not a SIMD divide pipe
that launches all lanes together.

In Rocket `Multiplier.scala`, `minDivLatency` is `1 + w/divUnroll` when
early-out is disabled. Here `w=64` and `divUnroll=1`; the divider's recurrence
performs one subtract/compare step per `s_div` cycle and terminates after the
64-step count. The source therefore supports a structural estimate dominated
by roughly a full-width iterative service per active element, plus request,
response, and possible signed-normalization work. It does **not** establish a
GCC cost-unit value or a precise target cycle count. Signed operations can
take extra normalization/output state transitions when sign correction is
needed. Because `divEarlyOut` is false, operand magnitude alone should not
shorten the 64-step recurrence in the Saturn vector path. The scalar Rocket
tile in the same checked Chipyard tree is configured with `divEarlyOut=true`
(`WithNHugeCores` in Rocket `Configs.scala`), so the scalar and vector paths
have a real early-out asymmetry. Early-out depends on the normalized
dividend/divisor MSB gap and quotient class, not operand width by itself. In
the N=12 full-width fixture, both values have the same top-bit position and
the divisor is greater than or close to the dividend, yielding a quotient of
zero or one; Rocket can skip most recurrence steps. The small fixture's
dividend has many more significant bits than its small divisor, so more steps
remain. This predicts a larger scalar advantage for this particular
full-width class, consistent with the element-cost=4 versus parent raw median
ratio (about 0.11 full-width versus 0.35 small across the two samples). The
result remains exploratory: only one boot per worker, worker/order are
confounded, source-to-AGFI binding and per-kernel timing completion remain
unverified. Do not interpret element-cost=4 as a distribution-independent
coefficient.

Source binding and limits: `IntegerDivide.scala` SHA-256
`7639bf2cc8978b8ec0b770544b1be5fbb9b3244624c5dfc6c5df54591e0585e3`;
Rocket `Multiplier.scala` SHA-256
`6a12af5508adc292c77b58cb31697c93c49e65c937590441c83b8e4cb825851a`.
Rocket scalar tile configuration `Configs.scala` SHA-256
`78e97e9c2d1fa129629a3ee200a21f89a597aacee43c9ee50f403f74cf098254`.
These files were clean in the checked snapshot. The snapshot is a source
reference, not a cryptographic binding from these exact source files to the
accepted synthesized AGFI. Treat the divider organization as source-verified
and the mapping to deployed hardware as not independently proven.

The REF configuration specifies VLEN256, datapath128, 128-bit system bus and one Huge Rocket (S/chipyard/SaturnConfigs.scala:33-37). `refParams` chooses a shared execution issue path with depth 3, four VRF banks, segmented integer multiply, and separate vector FP implementation (S/src/main/scala/common/Parameters.scala:23-35). The selected Shared structure has **one `fp_int` path and two sequencers**: `int` receives integer ALUs/divider/permute; `fp` receives all FP FUs **and integer MAC/multiply** (`:138-149,195-208`). `useIterativeIMul=false`, multiply depth4 and chaining enabled are parameter defaults (`:333-348`). Hence “all integer work competes with all integer work on one unit” is false.

Original opcode factories establish:

- Integer add/sub/min/max/compare/merge, widening arithmetic and integer reductions are pipelined depth1; saturation depth2 (S/src/main/scala/exu/int/IntegerPipe.scala:176-210).
- Bitwise/mask logical operations are depth1 with `io.stall=false` (exu/int/BitwisePipe.scala:12-28).
- Shift/narrowing/clip family is depth2; its SIMD pipe also has `io.stall=false` (exu/int/ShiftPipe.scala:179-208).
- Selected segmented integer multiply/MAC is pipelined depth4 and `io.stall=false` (exu/int/SegmentedMultiplyPipe.scala:12-39 plus Parameters defaults). This permits ideal group initiation every cycle internally; depth4 does not mean a four-cycle initiation interval.
- DIV/REM is marked **elementwise iterative**, backed by one 64-bit Rocket MulDiv and stalled by request availability/active state (exu/int/IntegerDivide.scala:30-47,75-85). Its local MulDiv construction only changes `mulUnroll`; Rocket defaults `divUnroll=1`, `divEarlyOut=false` (R/src/main/scala/rocket/Multiplier.scala:32-37), with the 64-bit division state counter finishing at `w/divUnroll` (`:129-145`). Thus short-SEW vector divide does not acquire SIMD ALU throughput or a SEW-sized fast divider. Sign correction and result delivery add details; no measured exact effective statement latency is claimed.

`ExecuteSequencer` selects maximum operand/result EEW for progress (S/src/main/scala/backend/ExecuteSequencer.scala:121-129,160). `Sequencer.get_next_eidx` advances elementwise ops by one element, mask-only ops by datapath bits, otherwise by datapath/EEW groups (backend/Sequencer.scala:46-55). Ordinary same-width unmasked SIMD instructions therefore require ideal `g=ceil(VL*SEW/128)` group issues. At full LMUL1, g=2 regardless of SEW; full LMUL2/4/8 gives 4/8/16. Widening uses the wider EEW and mask-only operations require their own rule.

These group counts are structural service-demand bounds, not full elapsed timings. Micro-op issue additionally waits for RAW/WAW/WAR hazards, all source/mask VRF readiness, permutation supply, pipeline/write availability and reduction accumulator availability (backend/ExecuteSequencer.scala:235-269). Group hazards clear incrementally with chaining (`:335-360`), and writes of different-depth pipes share collision-constrained output selection (exu/ExecutionUnit.scala:100-139). These constraints can add stalls even when a FU says `stall=false`.

## Analytical examples, not experimental results

**Independent ALU work:** Assume operands resident, no memory/branch/configuration stalls, unmasked SEW32, VL8, LMUL1. One `vadd.vv` consumes two 128-bit groups; three independent vector adds demand at least six int-sequencer issue slots. GCC simple modeling can price three statements at 3. A cost of 2 is an intelligible *conditional prior* if one cost unit means one scalar issue-cycle and this is the representative form. It is not calibrated latency and says nothing about frontend delivery, VRF contention or scalar baseline calibration. VL1–4 only requires one group, while full LMUL8/VL64 requires sixteen per add. A universal 2 overprices short vectors and underprices long ones.

**Dependency and resource mix:** Replace one independent add by a shift, then by a dependent multiply. Shifts still need two group issues, though the pipeline has depth2; multiply has depth4 and runs on the fp sequencer. Independent int and multiply work may overlap, subject to shared-path ordering and operands/write resources, whereas dependent multiply chains expose result availability. One base weight cannot represent both overlap and dependency. Charging all shifts at 2 and all multiply at 4 merely from depths confuses service demand with latency.

**Divide:** At SEW32, VL8, ordinary integer divide is eight elementwise divider operations rather than the add's two SIMD groups. The 64-bit iterative divider state makes this qualitatively more expensive even before dependencies and delivery. Raising `int_stmt` enough to represent it would heavily overprice add/bitwise/mask work. Conversely retaining 1 does not mean vector divide is cheap; the scalar comparison also needs opcode-aware costs to decide whether SIMD division pays.

**Widening, tails and masks:** VL8 SEW16 widening to EEW32 progresses by the largest EEW, giving two groups rather than one based on input width alone. A VL3 SEW32 tail has one SIMD group; a sparse predicate cannot be assumed to reduce that to three scalar operations or zero cost, and predicate reads/setup remain real resources. Mask-only logical operations progress in bits and are not `ceil(VL*SEW/128)` data operations. GCC's generic mask setup can charge `int_stmt` even in floating-point loops. A scalar final reduction extraction remains separately charged. Cache and branch state are held fixed in these arithmetic examples; in a memory-bound loop these arithmetic costs can overlap load/store service, so increasing all arithmetic linearly can mispredict marginal elapsed cost.

## Proposed rule, interactions, and falsification

A defensible future model should identify the actual vectorized operation/type and expected active VL, then compute (a) per-sequencer group service demand using maximum EEW or elementwise/mask progression, (b) recurrence/result-availability penalties when exposed, and (c) startup/setup/extraction outside costs. Aggregate resource demand with overlap constraints, rather than equating sum of instruction pipeline depths to runtime. Divider and reduction paths need explicit categories. Model scalar counterparts in the same units. An approximate group-based service cost for simple arithmetic is a prior conditional on operands, writes, and sequencing being ready; exact launch, VRF, pipeline completion, and shared-FIFO costs remain unknown.

Cross-parameter traps include `fp_stmt` sharing the physical sequencer with integer MUL; `permute` charging different instructions that can occupy the int side; `scalar_int_stmt` setting the profitability denominator; moves and reductions adding extraction/setup; memory costs dominating or overlapping arithmetic; and both VLS/VLA tables being tied by the wrapper. Uniformly scaling all weights often preserves comparisons, whereas changing just this broad bucket biases integer-heavy vector bodies relative to scalar and memory work. The wrapper's integer range cannot express fine fractions or scheduling overlap.

Resolve with separate verification of cost-dump items (count, kind, type, region) and emitted ISA under the pinned compiler, then isolated measurements separating independent vs dependent add/shift/MUL/DIV, VL/SEW/LMUL, widening, masks, reduction, and mixed integer-MUL/FP contention. Track VRF/output stalls and actual group issue counts. Falsify the occupancy model if group counts do not match sequencer progression; falsify a proposed numeric weight if it misprices short VL or changes unrelated mask-dominated FP loops. No such measurements were run for this report. Original F2 generated-netlist recovery remains an evidence limitation.

| default | hardware-supported direction | numeric confidence | proposed rule | evidence limits |
|---|---|---|---|---|
| 1 in VLS and VLA | Upward group-service correction for full LMUL1+ relative to one scalar issue unit; no uniform change across all charged forms | High for structural group counts; low for any global numeric weight | Retain 1 only as uncalibrated control; replace with opcode/EEW/VL/sequencer and dependency-aware model, explicit DIV/reduction handling | No calibrated cycle unit, effective stalls/startup or netlist/timing recovery; scalar and overlapping resource costs also require modeling |

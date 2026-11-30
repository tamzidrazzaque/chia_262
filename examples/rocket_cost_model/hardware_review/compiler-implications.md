# Compiler implications of exact Rocket/Saturn source audit

Initial hardware-review record. The subsequent [reviewed parameter conclusions](parameters/CONCLUSIONS.md) and [independent verification](parameters/README.md) qualify GCC reachability, counts, allocation effects, and numerical interpretations.

Read-only trial review, November 29, 2026. No compiler build, worker access, hardware run, or controller change. This report uses sibling config.md, scalar.md, vector-execution.md and pinned source. It does not claim a dynamic MCF/NAB bottleneck was measured.

## Source anchors

G = `<gcc-source>/gcc/config/riscv` (wrapper pins GCC revision `1b306039ac49f8ad91ca71d3de3150a3c9fa792a`; a pristine source hash and build identity are recorded by the wrapper; this review does not certify every current local compiler snapshot).
R = `<repo>/examples/rocket_cost_model`.
S = `R/.vector-validation/chipyard-f503763b/generators/saturn`, pinned Saturn `dfe75de2a8868d51d42c20612821431a9fcf645e`. Sibling reports cite exact implementation mechanisms and provenance limitations.

## What the existing search can actually express

`R/vector_cost_model.py:30-62` exposes **28 fields**, not 29: 18 common vector fields, 4 register-move fields, and 6 scalar/branch fields. All values are bounded integer weights 1..64. These weights are not pipeline cycles. Common fields are applied to both VLS and VLA tables (`:116-147`); the Rocket vector-cost pointer is set to generic_vector_cost, equivalent to its pristine fallback (`G/riscv.cc:12475-12481`). This is a vectorization profitability search, not a full target scheduler or whole GCC cost-model replacement.

| Hardware mechanism | Present field or connection | Expressiveness limit |
|---|---|---|
| Scalar/vector integer arithmetic comparison | int_stmt vs scalar_int_stmt | One class cannot distinguish ALU add, pipelined SIMD multiply, elementwise iterative divide, or operands/SEW/LMUL |
| FP arithmetic profitability | fp_stmt vs scalar_fp_stmt | Cannot separate 4-stage FMA from iterative div/sqrt or represent dependent chain vs independent throughput |
| Contiguous, unaligned, indexed memory | align/unalign load/store; gather/scatter | Broad classes can discourage an access category; cannot encode stride, useful bytes/request, cache path, page crossing, cache residency or outstanding-window saturation |
| Segmented memory | segment_permute_2..8 plus load/store costs | Per-field overhead approximation; not the actual segment buffer bandwidth/dependency/latency mechanism |
| Scalar/vector transfers | scalar_to_vec/vec_to_scalar plus GR2VR/FR2VR/VR2GR/VR2FR | Captures average transfer bias; no dynamic result arbitration, consumption distance, or scalar pipeline waiting |
| Permutations | permute | Cannot separate streaming slide from elementwise gather/compress or bank/supply stalls |
| Branches and scalar alternative | scalar fields and taken/not-taken weights | No actual predictor state, scalar dependency chain, cache miss overlap, or operand-dependent MulDiv time |
| Register-file banking and future write slots | No direct field | Requires generated register/op schedule analysis or richer model |
| Shared integer/FP issue queue; integer MUL on FP sequencer | No direct field | Requires instruction-to-sequencer/resource map and schedule/dependency modeling |
| VL/SEW/LMUL occupancy and useful tails | Not a direct tunable field | GCC already has mode/LMUL reasoning, but these scalar table edits do not add the Saturn progress/latency rules |
| Scalar vsetvl and loop setup hazards | No dedicated field in current wrapper | Can only be biased indirectly; direct treatment requires examining compiler costing and emitted vsetvl behavior |

`G/riscv.cc:12486-12553` receives a statement cost category/type, selects int/fp classes, and returns table constants; `misalign` is ATTRIBUTE_UNUSED. It has no statement opcode or resource schedule. The FP/int distinction comes from vector type, not target functional-unit placement. A hardware-derived divider penalty cannot be honestly represented by raising int_stmt for all integer arithmetic.

The richer `G/riscv-vector-costs.cc:1119-1291` adjustment has stmt_info, loop info and vector type. It adds register-transfer costs and segmented memory adjustments. The source explicitly marks indexed/ordered/unordered memory costing TODO near :1139. This is a plausible extension point for targeted Saturn-specific profitability rules, subject to checking the actual GIMPLE forms and generic vectorizer cost accounting. Avoid double-counting operations already costed elsewhere.

GCC already estimates register pressure for dynamic LMUL and prefers larger LMUL unless estimated spills occur (`riscv-vector-costs.cc:838-943`). It also contains VLA/VLS and loop-length heuristics (`:960+`, `:1300-1350`). A new methodology must inspect these existing decisions rather than assume LMUL is unmodeled or add a second inconsistent spill heuristic. Table changes alone do not implement a Saturn reservation model or instruction scheduler.

## What must be passed between iterations

Current proposer input (`R/saturn_adaptive_loop.py:168-198`) carries workload context, cycle history, cost profiles and full ELF hashes. candidate_codegen_history has no opcode counts, loop remarks, normalized hot-function code, predicted-change verification, or dynamic profile. It cannot explain a causal compiler-to-hardware chain from those hashes alone.

The new representation should contain linked, provenance-bound records:

1. **Target/config record:** identity, resolved parameters, resource graph, exact source revision and code anchor per fact; supported vs active paths; known correctness restrictions; unknown/missing evidence. Link scalar instruction feed, vector queue, sequencer, FU, VRF bank/ports, memory path and synchronization edges.
2. **Operation rule:** opcode family + SEW/EEW + VL/LMUL + access pattern; resource demands; sequencing occupancy; pipeline depth separate from initiation interval and dependent availability; arbitration restrictions. State confirmed source facts separately from optimistic bounds and measured timings.
3. **Workload-region record:** private function/loop identity/hash, input/trip-count regime, hotness evidence and uncertainty, scalar critical path, vector operations, transfers, vsetvl transitions, reductions, memory access classes, LMUL/spills, legal transformations. Keep licensed source/raw assembly private; model input can use abstract region IDs and sanitized instruction/resource summaries.
4. **Compiler-decision record:** GCC revision/options, vectorizer reason/profitability calculation, dependency/alias/legality barriers vs cost barriers, predicted affected region, compiler hook/table field used, codegen fingerprint before/after.
5. **Experiment record:** exact artifacts, correctness, fresh paired cycles/order, repeated uncertainty, predicted codegen change observed or absent, alternative explanations. Score workload-region hypotheses, not raw RVV counts.

No need to put the complete RTL in every proposal prompt. Give the agent an indexed implementation reference and explicit target/workload evidence. Include the relevant dependency/resource subgraph and allow source retrieval when a hypothesis needs more detail. A long but unverified prose summary would be as weak as today's sparse context.

## Workload evidence and five falsifiable next investigations

These are investigations, not established MCF/NAB performance explanations.

1. **NAB pointer-scan transformation:** methodology plan `R/SATURN_METHODOLOGY_IMPLEMENTATION_PLAN.md:52-59` records a hash-bound static change: two pointer-scan functions contain no RVV in role2 and 15 RVV mnemonics each in one role3. First verify the same regions for the current best ELF, identify runtime contribution and access forms, and find the exact GCC profitability threshold changed by an isolated field. Hypothesis: vectorization increases irregular requests/setup enough to outweigh parallelism. Falsifiers: regions are cold, no relevant codegen change, or controlled correctness-passing local region/workload timing improves in the opposite direction. Do not use the previously unbound timeout as evidence.
2. **NAB short FMA/dependency chains:** inspect hot FP loops for two-group LMUL1 execution, four-stage FMA recurrences, scalar bookkeeping and frequent vsetvl changes. Hypothesis: a larger useful LMUL or independent arithmetic reduces frontend/recurrence exposure without spills. GCC already has dynamic LMUL handling, so document why its choice differs. Falsifiers: no short dependent FMA chain in a hot region, no generated change, spills/tails dominate, or fresh matched timing fails to improve. Changes may require richer cost hooks or scheduling support outside the present table.
3. **Irregular memory traffic:** source audit finds default vector TL path bypassing scalar L1 (confirm in memory.md); ordinary indexed/strided requests can return a full 16-byte TL beat for one useful element. Inspect real instruction strides/indices and element widths. Hypothesis: useful byte/request waste plus iterative fault checking makes some vector gather/stride loops unattractive even if arithmetic is parallel. Falsifiers: actual accesses are contiguous/coalesced, all useful bytes are reused, path differs at runtime, or measured costs lack predicted pattern. Broad gather/scatter weights are only a coarse first probe; aligned load weights do not identify this mechanism.
4. **MCF scalar critical path vs vector coverage:** identify runtime-heavy functions and distinguish dependency/alias/control legality rejection from profitability rejection. Hypothesis: most cycles are on pointer-dependent scalar memory/control paths, limiting cost-table leverage. Falsifiers: hot vectorizable cost-rejected loops dominate. If hypothesis holds, report limited opportunity for this workload and test a more vector-sensitive workload; increasing static RVV elsewhere is not progress.
5. **Shared issue/resource scheduling:** in a hot mixed loop map integer MUL and FP instructions to the shared FP sequencer, integer ALU to integer sequencer, and the common in-order queue. Hypothesis: instruction order/head blocking or multiply/FMA resource pressure limits overlap. Falsifiers: no dynamic mixed path, no blocking dependencies, or a schedule-only comparison does not change time. Existing 28 weights cannot encode this directly; if actionable, use a separately declared scheduling/cost-hook experiment rather than relabel a load weight as resource calibration.

Before any F2 comparison, verify the predicted compiler decision occurred and bind it to codegen evidence. A different full ELF hash alone is insufficient. Whole-workload timing must remain the acceptance metric, with fresh paired controls and repeated confirmation; QEMU remains a correctness tool. These source reviews justify the investigation priorities but do not replace workload profiling or demonstrate a faster compiler.

## Cross-review refinement: active topology and register scheduling

Memory reviewer source-checks `S/src/main/scala/rocket/Integration.scala:84-116`: load/store_use_tl_reg are initialized true and not changed in that module, selecting vector TL bypass of scalar L1. The L1 adapter is an available capability, not evidence it serves default vector traffic. `Integration.scala:38` creates VectorMemUnit with sgSize=None: generic vsgPorts=8 must not become an active gather-throughput fact for this Rocket target. These are examples of why resolving module wiring/active resources is necessary in addition to serializing case-class parameters.

Register reviewer establishes per-bank port classes (`backend/RegisterAccess.scala:41-54,75-90`), with special/mask/accumulator/store competition and future write reservations (`backend/RegisterFile.scala:154-200`). Four banks are not four independent vector instructions/cycle. At VLEN256/DLEN128/four banks, even registers map to banks0/1, odd to2/3. Pairwise register numbering and instruction sequencing can change conflicts, but current vector profitability constants cannot prescribe register allocation or represent those conflicts. This suggests a resource-demand graph plus concrete emitted-register evidence when investigating a bank hypothesis; no blanket bank penalty should be inferred from capacity alone.

## Concise trial pipeline

1. Resolve and review one pinned target's active resource graph, operational rules, source anchors and unknowns. Use all six reports as initial evidence; do not claim the incomplete outer checkout is a certified full image netlist.
2. Select one existing workload region with both a real codegen decision and defensible hotness evidence. Prefer a small, interpretable change over a new unconstrained full-workload field combination. If hotness is unknown, mark it unknown and obtain evidence before promising an improvement.
3. Give the agent region/compiler/target records and ask for one falsifiable mechanism, the exact existing hook or proposed hook change, expected assembly change and competing explanations. Preserve prompt/output/provenance.
4. Check compiler remarks, function/resource fingerprints, correctness and legality before F2. Record absent predictions and codegen equivalence as informative failures without a redundant hardware run.
5. Run fresh paired target measurement only for a changed, correct candidate; confirm promising differences with repetitions and order balance. Return measured result plus predicted-vs-observed mechanism to the next iteration. Keep performance improvement and causal explanation as separately graded claims.

This trial requires no new FPGA image: it first improves source understanding, workload evidence and compiler reasoning using the accepted target. It does not assert that a full cycle-accurate analytical model can be recovered cheaply from RTL or that every hardware limitation needs a new GCC field.

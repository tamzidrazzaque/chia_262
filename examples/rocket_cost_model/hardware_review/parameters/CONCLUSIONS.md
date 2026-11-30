# Reviewed conclusions and first compiler-model changes

**Current goal:** optimize GCC costing for the existing accepted
`FireSimREFV256D128RocketConfig` image (one Rocket core, VLEN256/DLEN128),
keeping its image, matching driver and resolved hardware configuration fixed.
Hardware reconfiguration and new FPGA builds are outside this goal.
See [the canonical experiment goal](../../VECTOR_PLAN.md).

This report supersedes the earlier recommendation to start from NAB align_load=16 or MCF scalar_to_vec=4. Those were empirical screening leads, not hardware-derived settings. No MCF/NAB timing result or previous winning profile is used to justify the recommendations here.

## Investigation completed

Twenty-eight separate specialists inspected one exposed cost field each, followed by three new independent reviewers covering original GCC semantics, original Rocket/Saturn HDL, and quantitative reasoning. The primary agent inspected key sources and reconciled contradictions. All 28 specialist reports and all three verification reports are saved and linked from README.md. No compiler or hardware changes, builds, workload executions or service changes were performed.

The reviewers required substantive corrections: conventional versus SLP segment counting, native tuple versus explicit-VLS reachability, runtime versus static branch thresholds, native strided IFNs sharing scalar-memory surrogates, and stage throughput bounds versus finite-instruction fill/drain. These corrections are incorporated in specialist reports and MODEL_DRAFT.md. Report completion is not validation of a faster compiler or a calibrated numerical model.

## 1. Make estimated vector work consistent before changing weights

The actual target is VLEN256/DLEN128. Current compiler flags describe minimum VLEN128 and scalable vectors. In the pinned GCC, likely/min polynomial estimates use the minimum coefficient by default (riscv-v.cc:5697–5729). Thus an e32 M1 type can be estimated as four elements while the actual machine executes up to eight. This compilation is legal and intentionally length-agnostic; it is not a correctness bug.

A Saturn-specific LIKELY tuning-width estimate of256 is a defensible proposal, preserving ISA minimum, legal polynomial modes and semantic MIN/MAX behavior. It must be paired with consistent operation-demand costing. Changing only the estimate can exaggerate predicted speedup; changing only vector costs can understate it. The hook also influences candidate comparisons and other heuristics, so its scope must be documented. Generic Rocket is not synonymous with this Saturn configuration.

Manual example: normalize a simple scalar add issue opportunity to1. At estimated VLEN128/e32, M1 has VF4 and one DLEN128 group. At actual VLEN256 it has VF8 and two groups. Both predict a resource-only ratio4. Mixing VF4 with two-group cost predicts2; mixing VF8 with one-group cost predicts8. Neither inconsistent mixture is justified. The default minimum-width estimate is therefore not automatically a factor-two performance-model error: linear work ratios can cancel, while setup, tails, recurrence and nonlinear resource behavior do not necessarily cancel.

**Proposed change:** represent expected tuning width and group progress together. For ordinary data operations use the appropriate operand/result EEW and expected active VL; preserve specialized rules for widening, masks, elementwise operations and reductions. Keep scalar and vector alternatives on the same unit scale.

## 2. Separate actual scalar memory from vector indexed/strided memory

The native RVV IFN paths charge estimated lanes times scalar_load/scalar_store (tree-vect-stmts.cc:11603–11611,9481–9488). They include native indexed and strided forms. The named gather_load/scatter_store fields are not the controls for those principal paths; generic remapping elsewhere is not proof of reachability.

Hardware distinguishes these operations sharply. Ordinary unit-stride accesses can consume16 useful bytes/request; nonsegmented indexed/strided access advances one element/request. Vector traffic takes TileLink beyond scalar L1 and nonunit accesses require iterative checking. Scalar L1 loads/stores and vector outer-hierarchy traffic must not inherit one common calibration merely because the generic middle end uses scalar cost kinds as a surrogate.

Manual example: a full e32 M1 load at actual VL8 needs two aligned contiguous requests versus eight ordinary indexed requests. At e64 VL4, the corresponding counts are two versus four. These are address/request demands, not a fourfold/twofold elapsed slowdown or DRAM traffic ratio. Sparse masks, index preparation, translation, response storage and dependencies require additional context.

**Proposed change:** introduce an explicit target costing path for native indexed/strided memory, distinguishing true scalar costing and preserving the generic count/copies. Use statement access type/IFN/context; GATHER_SCATTER_P alone misses strided forms. Do not add a whole-vector cost once per already-counted lane. Retain scalar memory weights for actual scalar work rather than using them as a proxy knob for vector traffic.

## 3. Replace seven independent segment constants with a shared rule

segment_permute_2 through8 are additive abstract surcharges. Conventional complete groups can receive NF charges; SLP lane loads have different local counts. Aligned vector_load/store kinds receive these increments, while unaligned kinds bypass that adjustment. Native tuple optab support and EMUL legality must be established before interpreting a cost branch as reachable.

The meaningful hardware inputs are NF, memory EEW, active VL, load/store direction, transpose batch sizes, masks/tails and available overlap. Load transpose advances through segment rows/chunks. Store intake/drain uses a different batching rule. Double buffering enables overlap but does not eliminate startup or the final drain.

Manual example: NF4 full M1 contains128 bytes both at e8/VL32 and e32/VL8. Ideal dense memory service is eight16-byte requests in either case. The load transpose input requires32 row opportunities for e8 versus8 for e32. For an isolated two-batch load, filling/draining imposes at least36 versus12 local opportunities under the reviewed assumptions. Neither pair is a measured instruction latency. The distinction demonstrates a width-sensitive mechanism that one fixed NF4 surcharge cannot express.

**Proposed change:** compute a tuple-level segment demand and startup/dependency estimate, allocate the already charged ordinary memory work once, then normalize any residual by the actual cost records. Do not universally divide by NF, infer no overhead from a zero stage residual, or set a field to total tuple cycles. A shared NF/EEW/VL rule is preferable to treating seven arbitrary integers as independent hardware properties.

## 4. Distinguish arithmetic and permutation classes

int_stmt/fp_stmt are selected by supplied type rather than actual execution resource. FP comparisons or FP-to-integer conversion can be charged in an integer category. Integer multiply uses the FP sequencer; FP add/multiply/FMA share an FMA implementation. Division is elementwise iterative. Register-index gathers/compress sequence elementwise, unlike group-streaming slides. Pipeline depths1/2/3/4 are not universal statement weights or full instruction latencies.

**Proposed change:** cost opcode families, actual sequencer/FU demand and relevant dependencies. Model scalar operation counterparts consistently; globally increasing scalar_int_stmt also penalizes vector guards, initialization, length bookkeeping and scalarized helper work. A simple scalar ALU unit1 is a normalization choice, not proof every integer expression costs1.

## 5. Separate materialization, extraction and reductions

Typed transfer records normally cost common transfer1 plus register-class move2. Constructors can multiply that sum by estimated lanes. Some conceptual broadcasts are absorbed by .vx/.vf/.vi lowering and do not materialize as separate vector instructions. Real insertion, splat and heterogeneous construction differ. vec_to_scalar can also stand for a whole ordered reduction, not only extraction; it must not receive the same physical move estimate in every context.

The four register-move fields have allocation-hook branches, but ordinary same-mode IRA cross-file alternatives are restricted by legal modes. A hook's existence does not establish a register-allocation effect. Null-typed live-out records can bypass additive class costs as well.

**Proposed change:** charge no separate broadcast materialization when the chosen lowering actually absorbs it, while retaining scalar operand readiness in the operation model. Cost real splats by group work, constructors by selected lowering, forced-element extraction by transfer/result synchronization, and ordered reductions by accumulator recurrence plus seed/return. Keep allocator units separate from vectorizer transfer sums.

## 6. Treat branch fields as limited guard controls

The named taken/not-taken fields price versioning, peeling and outside-loop guards, not all dynamic backedges. Taken is not synonymous with mispredicted. Runtime profitability uses −scalar-outside cost, while static profitability uses +scalar-outside cost and a maximum with the runtime threshold (tree-vect-loop.cc:5223–5275). Changing a branch weight therefore has no simple uniform vectorization direction.

**Proposed change:** retain current guard weights as controls until actual guard layout/prediction context is represented. Do not use these fields to claim calibration of loop-body branch or misprediction behavior.

## Recommended implementation order

1. Add a Saturn-specific tuning description, expected-width policy and explicit cost-record trace. Preserve ISA/legal-mode assumptions and record the scope of all target hooks.
2. Implement consistent ordinary-operation group demand and dedicated native indexed/strided memory costing. Validate semantic category/count changes using compiler evidence before target timing.
3. Add one shared load/store segment rule across NF2–8, with width/batch/count normalization. Use the reviewed analytical examples as acceptance expectations, not synthetic timing results.
4. Separate reductions from extraction and absorbed broadcasts from real materialization. Add opcode-specific arithmetic/permutation rules as their lowerings are established.
5. Use real workloads later to challenge and refine this model, rather than derive hardware properties from whole-boot screening differences.

This is a proposed implementation sequence, not completed compiler work. Numerical anchors available today are source-derived group/request/handshake demands under explicit conditions. A universal calibrated replacement for all28 integer fields has not been established; retaining defaults as controls does not make them the recommended final model.

# Primary-agent reasoning to be challenged by independent reviewers

This is a provisional hardware-first model, not a measured timing model or a proposed patch. Do not use MCF/NAB timing to justify it.

## Consistent units and scope

GCC's vectorizer compares scalar iteration cost times assumed VF against the vector body cost, with prologue/epilogue and guard costs accounted separately (tree-vect-loop.cc around 5050-5180). Thus weights cannot each be set independently to arbitrary pipeline depths. Establish one common scale; a simple scalar ALU instruction/issue opportunity can anchor one unit, without implying every scalar statement takes one cycle.

The current RISC-V add_stmt_cost multiplies count by the selected/adjusted statement weight. No general VL/SEW/LMUL-derived hardware occupancy multiplier is applied there. Statement count, ncopies, vector type and vectorizer VF must be respected to avoid multiplying by the same work twice.

## Hardware resource demands

For an ordinary same-width, non-elementwise, non-reduction vector arithmetic operation, an optimistic sequencing demand is ceil(VL*EEW/128) element groups on its assigned sequencer. This is not a general full instruction latency. Widening, masks, reductions, irregular operations and actual sequencer step rules require specialized handling. Different operation classes need different resources and initiation/recurrence rules; FU pipeline depth is distinct from initiation interval.

A loop cost should account for frontend instruction supply, per-sequencer occupancy, memory requests, register ports and critical dependencies. Their sum is generally not execution time because some overlap; a max of resource bounds plus dependency constraints is a lower bound, not a guaranteed accurate schedule. A simple additive GCC approximation must acknowledge this and avoid adding the same bottleneck repeatedly.

## Memory request rules

For contiguous ordinary traffic, address offset within a 16-byte beat and total useful bytes determine the optimistic number of beat requests. Under simple conditions, ceil((offset+bytes)/16) is a request-count bound; repeated vector iterations can incur repeated boundary requests and load/store response behavior differs. Do not assume cross-instruction coalescing or equal read/write rates.

Ordinary nonsegmented indexed/strided operations advance one element per request, with separate iterative checking and mask/index supply costs. Gather/scatter classification in the compiler can replace align/unalign cost classes. Unit segmented instructions have specialized fast paths; count all fields' bytes once and then assess actual transposition/startup/dependency overhead. Do not derive an arbitrary per-field penalty from NF alone.

Vector TL routing bypasses scalar L1; hierarchy state and working-set locality matter. Do not turn a 128-bit interface width into a fixed miss latency or a universal vector/scalar memory ratio. GCC alignment classification is element alignment, not necessarily memory-beat alignment; legality and profitability are separate.

## Transfers and synchronization

Trace scalar_to_vec/vec_to_scalar and regmove additions together. A logical transfer may be charged base plus register-class weight and may stand for broadcast, construction, extraction, or a reduction-related operation. Avoid double charging one physical crossing, treating broadcasts as one element move, or treating an entire reduction as a scalar register move.

## Numerical recommendation discipline

Retaining default weights is a control until a hardware-normalized rule or calibrated estimate supports a replacement. A structural demand model can justify direction or context dependence without establishing an exact numeric constant. Useful first changes may be richer opcode/memory/transfer rules or eliminating an unjustified surcharge rather than larger search ranges. Independent parameter reports should establish any concrete zero or nondefault candidate; this draft intentionally does not presume their answers.

## Concrete conditional segment example for verification

Assume full LMUL1/VLEN256, no masks/tails/page edges, one source-derived service opportunity per unit, and that a contextual plain load cost has already become two requests per field. For NF4, the per-field base sums to eight. At EEW8, VL32 and the reported one-row/cycle load transpose imply 32 row opportunities; at EEW32, VL8 implies eight row opportunities. Thus an ideal max-stage service model would have a residual above that base of 24 versus zero, or six versus zero per field. These are provisional analytical lower-bound terms, NOT calibrated segment_permute_4 settings or total instruction cycles. Independent hardware verification finds at least 36 versus 12 local fill/drain opportunities for isolated two-batch no-stall loads, rather than the 32 versus 8 stage bounds. Startup, batch draining, VRF and overlap matter; zero residual against a stage lower bound does not imply zero segment overhead. If the base instead remains one per field, the residual changes; this demonstrates why independent numeric optimization of an additive surcharge can double count or misattribute base work. Verifiers should challenge this example against the actual load/store handshake logic, generic vectorizer count/VF and cost-unit conventions before accepting it.

The native gather/scatter IFN paths in tree-vect-stmts.cc around 11603 and 9481 charge estimated lane count times scalar_load/scalar_store, bypassing their named vector fields. A revised statement-aware target hook can detect a vector gather/scatter record even when kind is scalar_load/store using statement/access-type/IFN/context, but must distinguish it from costing_for_scalar and preserve counts. Native strided IFNs share this surrogate path even without GATHER_SCATTER_P; that flag alone is insufficient. Repairing the generic path is an alternative with wider target impact. Verify no double multiplication by cnunits when applying a group-level cost.

## Width-estimation consistency discovered during synthesis

Current vector flags in produce_spec_workload_bundle.py and spec_vector_baseline.py specify rv64gcv_zvbb with scalable vector bits, hence ISA minimum VLEN128, while the hardware has VLEN256. riscv-v.cc:5697-5729 returns coeffs[0] for likely/min scalable estimates, and riscv.cc:10496-10556 derives those polynomial vector modes from TARGET_MIN_VLEN. This is legal length-agnostic compilation, not proof of a compiler correctness error. However, the model must not charge actual256 group demands while comparing against a128-based assumed VF/lane count without reconciling them. A target tuning-width estimate distinct from legal ISA minimum is preferable for a compiler-model experiment; changing ISA flags/minimum is a separate treatment requiring baseline redefinition. Independent verifiers should establish exact applicable modes/counts and avoid claiming every scalable path is necessarily a factor-two error.

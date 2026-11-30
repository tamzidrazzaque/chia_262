# scalar_to_vec: broadcasts, seeds, and construction

Scope: read-only analysis of GCC `1b306039ac49f8ad91ca71d3de3150a3c9fa792a` and Saturn `dfe75de2a8868d51d42c20612821431a9fcf645e` for FireSimREFV256D128RocketConfig. No builds, timings, or historical profiles were used. Below, `G` means `<gcc-source>/gcc`, `C` means `<chipyard-source>`, `S=C/generators/saturn`, and `R=C/generators/rocket-chip` (Rocket pin `55bcad0f59436de98ea510334121de8546b9e9d7`). Paths and line numbers refer to these source snapshots.

## Compiler meaning and reachability

The exposed parameter is `scalar_to_vec`, default **1**, mapped to `common_vector_cost::scalar_to_vec_cost` (`G/config/riscv/riscv-protos.h:252`). Both VLS and VLA initializers use 1 (`riscv.cc:393,416`). The wrapper `<repo>/examples/rocket_cost_model/vector_cost_model.py`, lines 37,59-62,116-145 update both tables together and attach generic vector costs to Rocket. Its legal numeric range is 1–64 (lines 83-85).

The normal call chain is middle-end `record_stmt_cost` → RISC-V `costs::add_stmt_cost` → `riscv_builtin_vectorization_cost` → `costs::adjust_stmt_cost` → regional accumulation (`G/config/riscv/riscv-vector-costs.cc:1260-1305`). `get_common_costs` selects VLS for a VLS mode and VLA otherwise (`riscv.cc:12470-12478`). The direct hook returns the field at `riscv.cc:12520-12521`; with a vector type, adjustment adds **GR2VR** or **FR2VR**, default 2 (`riscv-vector-costs.cc:1122-1125`). Thus one ordinary recorded transfer costs **3 abstract vectorizer units**, not one cycle. Multiplication is by the caller's count, with no direct lane/chime scaling for `scalar_to_vec`.

There is another consumer: `vec_construct` returns `(regmove + scalar_to_vec_cost) * estimated_poly_value(TYPE_VECTOR_SUBPARTS(vectype))` (`riscv.cc:12545-12551`). The `scalar_to_vec` adjustment does not run again for that kind. Construction therefore costs 3 per estimated lane at defaults, whereas a repeated-value splat costs 3 per recorded vector. The scalar-to-vector field itself has **no direct allocator-hook consumer**. GR2VR/FR2VR also feed `riscv_register_move_cost` (`riscv.cc:9650-9676`), so changing those fields changes allocator transfer preferences as well as profitability. Their allocator units are target register-move costs; they must not be interpreted as an additional physical instruction on top of the vectorizer charge.

These regional costs affect loop vectorization profitability and vector-mode comparisons; SLP construction costs also affect SLP profitability. They do not directly change a machine instruction's execution latency or choose how `vsetvli` is scheduled.

## What is actually charged

Representative reachable call sites include:

- Non-SLP constant/external operands: one broadcast per qualifying operand in the **prologue**, alongside `ncopies` body operations (`G/tree-vect-stmts.cc:916-930`). Even an immediate may get this abstract charge.
- Invariant stores, including scatter stores of an invariant value: prologue broadcast (`tree-vect-stmts.cc:8694-8698,8747-8771,9405-9412`). The scatter's memory cost is separate.
- Invariant loads: one scalar load plus one broadcast, in prologue if hoistable, otherwise **body** (`tree-vect-stmts.cc:10673-10699`). This is a recurring broadcast when hoisting fails.
- Reduction initialization: normally one, conditional reduction four, in prologue; conditional-reduction epilogue also records one broadcast (`G/tree-vect-loop.cc:5400-5415,5438-5442`). Recurrences use one initialization; linear/nonlinear induction models often use two (`:9701,10243,10553-10565`). These initializations need not all become identical splat instructions.
- SLP external identical values choose `scalar_to_vec`; nonidentical values choose `vec_construct`; constant SLP vectors instead choose `vector_load` (`G/tree-vect-slp.cc:7940-7986`). Distinct repeated construction slices are deduplicated locally, not globally.

It does **not** charge every emitted `vmv`, every scalar operand of an RVV operation, every vector configuration change, or arbitrary hand-written RVV/RTL outside these cost paths. In particular, the simple-cost prologue broadcast can disappear into `vadd.vx`, immediate arithmetic, or an FP `.vf` operation. Conversely a nonuniform construction may expand into several insertions/slides or loads rather than exactly one transfer per lane. GCC itself flags construction splat pessimism (`riscv.cc:12546`). Raising this field can magnify these mismatches.

## Exact-target transfer machinery

The target's VLEN256/DLEN128 comes from `S/chipyard/SaturnConfigs.scala:33-37` and `S/src/main/scala/rocket/Configs.scala:12-32`. REF selects four VRF banks and Shared issue (`S/src/main/scala/common/Parameters.scala:23-36,195-210`). Shared contains separate int and FP sequencers; both `IntegerPipeFactory` and `MaskUnitFactory(2)` belong to the **integer** functional-unit set (`Parameters.scala:137-147`). FP register provenance therefore does not establish use of FP execution hardware for a move.

Scalar values enter through Rocket's EX rs1 interface; FP operands replace rs1 in the later frontend stage (`S/src/main/scala/rocket/Frontend.scala:34-46`; `frontend/PipelinedFaultCheck.scala:76,165`). The execute sequencer selects register/immediate scalar data and marks OPIVX/OPFVF forms as scalar operands (`backend/ExecuteSequencer.scala:73-74,323-326`). Backend explicitly splats that value to DLEN (`backend/Backend.scala:281-286`). Scalar-vector arithmetic can therefore consume a scalar without first filling a vector register.

Broadcast `vmv.v.x/i` and `vfmv.v.f` use the merge instruction encodings and integer merge datapath (`insns/Instructions.scala:84,104`; `exu/int/IntegerPipe.scala:190-195,212,257-258,326`). The ordinary merge operations are declared one-stage pipelined. A full LMUL1 broadcast writes two DLEN groups; larger LMUL increases the group count. This is a structural work bound, not a measured two-cycle statement latency: launch, queueing, read/mask controls, write reservation, and consumers still matter.

Element-zero insertion is different: `MV_S_X`/`FMV_S_F` carry `ScalarToVD0`, disable VS2/mask reads, and force effective VL to one (`insns/Instructions.scala:144,148`; `backend/ExecuteSequencer.scala:166-168`). The two-stage MaskUnit writes only the SEW-sized low element using the supplied scalar (`exu/MaskUnit.scala:12-19,118-140`). Its depth is not a universal transfer cost. Broadcast versus insertion alternatives are explicitly emitted by GCC's broadcast patterns (`G/config/riscv/vector.md:2196-2256,2258-2284`).

All these writes use the banked VRF scheduling path. ExecuteSequencer tests RAW/WAR/WAW hazards and reserves a future destination-bank write slot (`:195-210,235-268`); VRF pipeline writes compete with other write traffic (`backend/RegisterFile.scala:154-200`). Chaining clears group intents as work advances, but in-flight writes remain hazards. The Shared FIFO can block younger instructions behind a busy sequencer (`backend/Backend.scala:246-255`). These costs depend on surrounding instructions.

`vsetvli/vsetivli/vsetvl` are separate scalar-core configuration operations (`R/src/main/scala/rocket/RocketCore.scala:353,494-520`). This parameter contains no configuration-event count. Assigning their overhead to every abstract broadcast risks repeated accounting when several broadcasts share one configuration, and missing overhead when there are no broadcasts.

## Analytical examples and recommendation

For `a[i] += x`, a modeled prologue transfer contributes 3 once. If lowering uses `vadd.vx`, there is no standalone broadcast or VRF destination write to pay for. Increasing the parameter penalizes a nonexistent instruction. For a materialized eight-element e32 LMUL1 splat, the same 3 covers two 128-bit groups; an e64 LMUL1 splat has four elements but still two groups. A lane-linear broadcast rule would incorrectly distinguish equal byte work. A VL=1 seed touches only one element, while increasing LMUL does not turn that insertion into a full-group broadcast.

For an e32 SLP vector assembled from eight distinct scalar registers, construction costs 24 at defaults. Increasing this field from 1 to 2 adds eight units, versus one for a splat. Actual lowering and dependencies must establish whether eight transfers, slides, stack traffic, or another sequence occurs. An unhoistable invariant load additionally repeats scalar-load latency and broadcast each vector iteration; cache state affects the load, not an intrinsic register-splat latency. Masks and short VL alter useful work and hazards, so neither branch nor memory state belongs in an unconditional transfer constant.

**Retain 1 as an uncalibrated control within the exposed-table-only interface. Prefer a contextual replacement:** zero standalone-materialization cost when absorbed into `.vx/.vi/.vf`; separate element-zero insertion from full splat; model splats by active DLEN groups and construction by the actual lowering, plus exposed dependencies. Count configuration changes once at their actual region. No defensible absolute cycle-derived replacement is available from source alone, and the existing additive default 3 is not validated by pipeline depth.

Falsifying checks are compiler dumps plus final instruction inspection showing which charges survive, followed by exact-target traces separating launch, group issue, bank stalls, and producer-to-consumer delay. Vary VL/SEW/LMUL and independent versus dependent consumers; inspect configuration reuse, masks, and scalar producer readiness. Compare GR/FR origin without assuming different vector pipelines. No such measurements were performed here.

| Default | Hardware-supported direction | Numeric confidence | Proposed rule | Evidence limits |
|---|---|---|---|---|
| 1; usual total 3 with regmove | No universal increase/decrease; absorbed broadcasts need less, large materializations vary | Low for absolute value; high for additive formulas and structural distinction | Retain control; contextual absorption/insertion/splat/construction costs | Pinned HDL only; no exact FPGA netlist recovery, traces, calibrated units, or final workload instruction sequences |

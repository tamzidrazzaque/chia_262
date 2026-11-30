# `gr_to_vr`: transfer estimate, broadcast surcharge, and constructor multiplier

Scope: source-only analysis for FireSimREFV256D128RocketConfig. `G` denotes `<gcc-source>/gcc` at `1b306039ac49f8ad91ca71d3de3150a3c9fa792a`; `C` denotes `<chipyard-source>`; `S=C/generators/saturn` at `dfe75de2a8868d51d42c20612821431a9fcf645e`. All references below are local source references. No benchmark timings, builds, or hardware runs inform this report.

## Definition and compiler decisions

The wrapper `examples/rocket_cost_model/vector_cost_model.py:44-49,59-63,116-133` maps `gr_to_vr` to `GR2VR`, defaults it to **2**, and rewrites `rvv_regmove_vector_cost`. This is one shared register-move table, unlike the separately rewritten VLS/VLA common tables. GCC defines the original initializer at `G/config/riscv/riscv.cc:425-430` and obtains it through `get_vector_costs()` (`:12478-12484`).

There are two distinct interfaces:

* `riscv_register_move_cost` (`:9650-9676`), installed as `TARGET_REGISTER_MOVE_COST` (`:14078`), returns GR2VR only for **exactly** `from == GR_REGS && to == V_REGS`. Its units are allocation-relative move weights: `G/target.def:3722-3748` specifies baseline 2 and explains that exactly 2 also permits reload to assume an ordinary register copy satisfies constraints. It is not a cycle count.
* The vectorizer adds GR2VR to integer `scalar_to_vec` in `G/config/riscv/riscv-vector-costs.cc:1115-1125`. The builtin cost initially supplies `scalar_to_vec_cost` (`riscv.cc:12520-12521`). Thus defaults charge **1+2=3 per recorded integer broadcast**, not 2. Integer `vec_construct` directly returns `(GR2VR + scalar_to_vec_cost) * estimated_poly_value(TYPE_VECTOR_SUBPARTS(vectype))` (`:12545-12552`). `costs::add_stmt_cost` then multiplies by recorded count and preserves `vect_body`, `vect_prologue`, or `vect_epilogue` location (`riscv-vector-costs.cc:1256-1289`). It does not add GR2VR twice to a constructor: the adjustment switch handles scalar_to_vec, not vec_construct.

The vector weights influence vector profitability and candidate comparisons, including setup amortization and SLP construction. They use the scalar/vector statement cost scale, whose ordinary default is 1; importing allocator baseline 2 into this sum does not establish a two-cycle transfer overhead.

## Allocator reachability is restricted

`G/reginfo.cc:545-547` forwards `register_move_cost` to the target. IRA initializes move matrices in `G/ira.cc:1544-1584`, but calls that hook only if **both classes contain a valid register for the same mode**; otherwise it substitutes memory costs or an impossible-cost sentinel. `riscv_hard_regno_mode_ok` (`riscv.cc:9740-9781`) rejects RVV modes in GPRs/FPRs and non-RVV modes in vector registers. Therefore ordinary same-mode GR↔VR allocation does not reach the GR2VR branch through IRA's normal initialization. The presence of a target hook branch alone is insufficient evidence of an allocation change.

The generic matrices subsequently feed frequency-weighted register-class decisions (`G/ira-costs.cc:1390-1425,2457-2458`). LRA directly queries the hook for simple-move constraint shortcuts (`G/lra-constraints.cc:4097-4119`) and invariant inheritance (`:6568-6600`), both testing equality to 2. These are additional consumers to audit, but supported same-mode hard registers again limit an actual GR→VR copy. Scalar insertion and broadcast normally contain a vector operation rather than a plain cross-class same-mode register SET. A claim that changing this field improves spills or coalescing requires an actual reaching RTL example; none is established here. Values other than 2 also change the shortcut predicate, making indiscriminate “latency tuning” conceptually unsafe.

## What is charged and omitted

Generic simple vector operations record a prologue broadcast for each invariant/constant operand (`G/tree-vect-stmts.cc:918-926`). Such an estimate can survive even when RVV later selects a scalar `.vx` operand or immediate `.vi` form and no separate broadcast exists. Conversely, a real `vmv.v.x` splat is an appropriate representative broadcast. `vmv.s.x`, which inserts only element zero, is a different operation that cannot justify a per-full-vector broadcast model.

SLP explicitly costs existing vector definitions at zero; constant vectors as vector loads; identical external scalar elements as scalar_to_vec; and heterogeneous external elements as vec_construct (`G/tree-vect-slp.cc:7925-7984`). Consequently GR2VR does **not** charge every constant vector. The constructor lane multiplier also appears in scalarized/strided load reconstruction (`tree-vect-stmts.cc:10979-10985`) and emulated gather reconstruction (`:11810-11826`), where scalar loads and extraction receive their own costs. Native gather IFNs instead use lane-count times scalar_load (`:11603-11611`), with no direct GR2VR term. Ordinary vector arithmetic, vector loads/stores, vector-register copies, and FP broadcasts do not directly use this field; FP uses FR2VR. Both VLS and VLA select their applicable common scalar_to_vec cost while sharing GR2VR; VLA constructor lanes are estimated polynomial lanes, not measured active VL.

## Exact-target structural evidence

`C/generators/firechip/chip/src/main/scala/TargetConfigs.scala:262-265` selects the target; `S/chipyard/SaturnConfigs.scala:33-37` sets VLEN256/DLEN128 with refParams. `S/src/main/scala/common/Parameters.scala:23-36,195-210` selects four VRF banks and a three-entry Shared arithmetic FIFO feeding separate int/FP sequencers.

The scalar source is carried in the issued instruction: `backend/ExecuteSequencer.scala:73-74,323-326` chooses scalar/immediate data; `backend/Backend.scala:281-289` splats it directly into a DLEN-wide functional-unit input. A `.vx` operand therefore does not intrinsically need a preceding VRF broadcast write. Full-vector move/merge forms use the integer pipeline (`exu/int/IntegerPipe.scala:190,210`), whose base operations are declared pipelined(1). Element-zero `MV_S_X` sets ScalarToVD0 (`insns/Instructions.scala:144`); the sequencer forces effective VL to 1 (`backend/ExecuteSequencer.scala:166-168`). It uses MaskUnitFactory(2) (`common/Parameters.scala:138-144`, `exu/MaskUnit.scala:12-18`), with element-width write masking (`MaskUnit.scala:120-129`). These are different datapaths and declared depths, not interchangeable transfer latencies.

VRF writes require advance reservations and available pipeline slots (`backend/ExecuteSequencer.scala:235-268`); RAW/WAW/WAR hazards gate issuance (`:195-210`). Banks have one data write port each and shared arbitration (`backend/RegisterFile.scala:134-200`). Queues, hazards, and pending loads can delay a transfer. Neither a declared pipeline depth nor the scalar-input mux establishes an effective per-statement cycle weight.

## Analytical examples and recommendation

At SEW32, LMUL1, full VL8, a splat writes two DLEN128 groups; LMUL2/full VL16 needs four. The ideal sequencing occupancy scales with groups, while the current integer scalar_to_vec estimate remains 3 per recorded broadcast. Short VL and fractional LMUL can require fewer groups. For `vadd.vx v2,v1,a0`, direct scalar input avoids that separate write entirely. A loop-invariant real splat can be amortized over many iterations; an in-body reconstruction cannot. Mask/tail policy, register dependencies, and bank reservations alter occupancy and completion. Cache/branch state matters only to surrounding scalar producers, loads, or control; GR2VR itself models neither memory latency nor branch misses.

A four-lane integer constructor receives default cost 12; eight lanes receive 24, before separately charged scalar loads. That can represent repeated insertion/slide sequences, but not a single splat or constant-pool load. Reducing GR2VR to repair an overestimated broadcast simultaneously reduces every integer constructor, including those genuinely requiring serial insertions.

**Retain 2 as an uncalibrated control; replace the vectorizer's unconditional surcharge with contextual rules before claiming hardware calibration.** Charge zero separate transfer for selected `.vx`/`.vi` consumers; charge actual splat group occupancy plus setup for materialized broadcasts; estimate heterogeneous constructors from selected insertion/slide/load sequences. Preserve allocator semantics separately. No defensible universal numeric replacement follows from available HDL. Falsifying checks are cost dumps matched to final assembly and RTL traces distinguishing scalar-ready dependent insertion, independent splats, full/short VL, varying LMUL/SEW, and contested versus free VRF writes. Missing original builder netlist and reaching allocator examples limit stronger conclusions.

| Default | Hardware-supported direction | Numeric confidence | Proposed rule | Evidence limits |
|---|---|---|---|---|
| 2 | Contextual; remove phantom broadcasts, scale real work | Low for a replacement constant | Keep control 2; separate allocator and vector rules | Source structure only; no measured transfer cost or proven allocator reachability |

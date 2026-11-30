# `unalign_load`: distinguish compiler element misalignment from memory-beat offset

## Scope and conclusion

For the pinned GCC and Saturn/Rocket sources, **do not retune this field as a penalty for an ordinary contiguous vector starting off a 16-byte boundary**. GCC normally calls such a naturally element-aligned access `vector_load`, so it uses `align_load`. Actual element-misaligned loads are a legality issue on this Rocket integration: the TLB produces a misaligned exception and Saturn forwards it. Keep 2 only as an uncalibrated control pending reachability checks; a contextual beat model belongs on ordinary load costing, while unsupported element misalignment belongs in legality.

Source notation: `G` = `<gcc-source>/gcc`; `S` = `<chipyard-source>/generators/saturn`; `R` = its sibling `rocket-chip`. Saturn pin is `dfe75de2a8868d51d42c20612821431a9fcf645e`; Rocket pin is `55bcad0f59436de98ea510334121de8546b9e9d7`. This analysis uses source, not workload results, builds, or older smoke RTL. The original FPGA netlist remains unavailable.

## Compiler definition and consumption

The field is `common_vector_cost::unalign_load_cost` (`G/config/riscv/riscv-protos.h:264`), default **2** in both VLS and VLA tables (`G/config/riscv/riscv.cc:397,420`). `vector_cost_model.py:30-57,118-145` exposes it as `unalign_load`, writes both tables, and attaches generic vector costs to Rocket. Its allowed range is integers 1–64; that range is an experiment interface constraint, not hardware evidence.

`get_common_costs` selects the VLS table for RVV VLS modes and VLA otherwise (`riscv.cc:12461-12467`). `riscv_builtin_vectorization_cost` returns this member for `unaligned_load` and explicitly ignores `misalign` (`:12486-12487,12523-12524`). Thus byte offset, EEW, VL, LMUL, mask density, and hierarchy state do not specialize this number.

The generic producer is `vect_get_load_cost` (`G/tree-vect-stmts.cc:1060-1098`). `dr_aligned` records `ncopies * vector_load`; `dr_unaligned_supported` records `ncopies * unaligned_load`, normally in `vect_body`. Despite its comment saying “additional cost,” these are alternative switch cases: **2 is the complete modeled load cost, not 1 aligned load plus a 2-point surcharge**. Explicit software realignment instead charges aligned loads and permutation costs (`:1098` onward), including separate prologue work for its optimized form; it does not substitute this field for all that work.

`record_stmt_cost` rewrites both `vector_load` and `unaligned_load` into `vector_gather_load` when `STMT_VINFO_GATHER_SCATTER_P` holds (`tree-vect-stmts.cc:96-113`). Indexed/gather forms consequently do not retain this charge. The RISC-V final hook multiplies the adjusted statement weight by `count` and records it in the requested region (`G/config/riscv/riscv-vector-costs.cc:1256-1298`); generic recording accumulates region totals (`G/tree-vectorizer.cc:1859-1864`). The weight affects vector profitability and candidate comparison, rather than directly modifying instruction execution. It is not a per-element or per-byte estimate, and scalar loads use another field. Vector epilogues can have separately analyzed costs, but this common load producer does not impose an unconditional prologue or epilogue surcharge.

There is an additional asymmetry: RISC-V's segment-permutation adjustment switches on `vector_load`/`vector_store`, not `unaligned_load` (`riscv-vector-costs.cc:1130` onward). Reclassifying a segmented load can therefore change more than this table entry; assuming that aligned segment adjustments automatically accompany this cost would be wrong.

## Reachability is narrower than the name suggests

RVV preferred vector alignment is **element type alignment**, for both its fixed and scalable vector modes (`G/config/riscv/riscv.cc:12013-12018`). Generic alignment analysis uses that hook (`G/tree-vect-data-refs.cc:1354-1357,1384`). Therefore a `uint32_t` stream beginning at offset four from a 16-byte boundary is normally aligned for this decision. A byte stream needs only byte alignment, even when its vector access spans multiple memory beats. Safe speculative reads associated with early-break vectorization can increase required alignment (`:1359-1381`); these are a documented exception to the ordinary rule.

`vect_supportable_dr_alignment` immediately returns aligned for zero misalignment, rejects unsuitable speculative accesses, and otherwise checks implementation support (`tree-vect-data-refs.cc:7172-7200,7294-7309`). Conditional `IFN_MASK_LOAD`/`IFN_MASK_STORE` have a generic supported-unaligned shortcut, so “strict alignment means this field is globally unreachable” would be too strong. Actual cost records must be inspected for those forms.

For ordinary misaligned moves, `movmisalign<mode>` requires `TARGET_VECTOR_MISALIGN_SUPPORTED` (`G/config/riscv/vector.md:1548-1561`); the RISC-V alignment-support hook delegates to the default optab check (`riscv.cc:11820-11827`). Rocket's tune setting has `vector_unaligned_access=false` (`:459`), and absent explicit `-mno-vector-strict-align`, option setup does not enable it (`:10611-10615`). Changing the cost does not override that legality gate.

## Exact hardware interpretation

`S/chipyard/SaturnConfigs.scala:33-37` selects VLEN 256, DLEN 128, REF parameters and a 128-bit system bus. `S/src/main/scala/rocket/Configs.scala:12-29` defaults MLEN to DLEN, hence memory beats here are 16 bytes. Backend support for rearranging naturally aligned elements across beat boundaries must not be mistaken for support for splitting one misaligned element.

The distinction is explicit in the frontend. `PipelinedFaultCheck.scala:127-131` submits the starting address and **memory element size** to Rocket's TLB. `R/src/main/scala/rocket/TLB.scala:550,644-646` tests address modulo that size and asserts the load/store misaligned flags. Saturn includes `ma.ld` in its exception set (`PipelinedFaultCheck.scala:169-179`) and selects exception instead of normal execution (`:215-232`). Masked faults move to the iterative checker for precise element selection (`:184-189`); that checker also submits element size and recognizes misaligned exceptions (`IterativeFaultCheck.scala:157-160,197-207`). This is structural evidence against assigning an ordinary finite throughput penalty to active element-misaligned accesses. Software trap handling, if any, is outside the inspected evidence.

For legal contiguous accesses, `mem/AddrGen.scala:32-34,62-72` limits each request to remaining elements before the next MLEN boundary. `mem/TLInterface.scala:39-51` emits a full-width aligned Get. The load segmenter obtains compacted data and forwards normal nonsegmented responses (`mem/LoadSegmenter.scala:42-47,65-71`). These mechanisms permit an edge-beat penalty without an elementwise penalty.

The selected route is TileLink rather than scalar L1: `rocket/Integration.scala:27-28,84-105` initializes load routing to TL and selects it. Read/write egress converges through `mem/TLInterface.scala:64-72`. Consequently memory response latency, outstanding requests, and competing stores can dominate exposed delay. Neither frontend stage count nor 128-bit width is an established load statement latency.

## Analytical examples and recommendation

Consider unmasked `vle32.v`, SEW=EEW=32, LMUL=1, VL=8, one page, no translation fault. VLEN allows eight elements, or 32 bytes. At offset zero the address generator needs two 16-byte requests; at offset four it needs three. Ideal request-service work rises by 3/2, but **both normally use `align_load`**, not this field. Independent arithmetic may overlap the extra request; a dependent reduction or scalar-result extraction may expose it. Cache/coherence state and branch-driven trip count determine whether the difference matters. This calculation is a beat-count bound, not a cycle prediction.

At LMUL=4 and full VL=32, 128 bytes require eight versus nine requests, an ideal ratio 9/8. Short VL=1 at offset four still needs one request. A universal factor two cannot describe all three cases, even if these cases were routed through the field. For a naturally aligned contiguous span of B bytes at offset o, use `ceil((o+B)/16)` request work before hierarchy, buffering, and overlap effects; this expression assumes a single span and excludes page cracking and mask-specific suppression.

Now consider an active EEW32 load at byte offset one. The frontend's element-size TLB check produces a misaligned exception. Raising 2 to 8 does not make generated code safe; lowering it encourages an unsupported assumption. Masks can suppress inactive-element faults, while all-false or zero-VL behavior is not representative of an active misaligned access. Strided/indexed forms require separate classification rather than applying the contiguous formula.

**Recommendation:** retain 2 as a control, make no hardware-calibrated numerical claim, and verify strict alignment and actual cost-kind reachability first. If finer modeling is implemented later, preserve legality for genuine element misalignment and add beat-offset/length context to ordinary load costs. Relevant interactions are `align_load`, gather classification, segment permutation, scalar-load alternatives, peeling/versioning, and LMUL/VLS/VLA selection. Avoid counting the aligned base twice or assigning TL miss latency independently to every overlapping request.

Falsifying checks are compiler dumps proving `unaligned_load` records for naturally element-aligned ordinary RVV loads; confirmation of exact build flags enabling misaligned moves; or an exact-target frontend/netlist showing misaligned TLB flags suppressed before issue. Future controlled validation should separate active element misalignment from beat offset, vary VL/EEW/LMUL and mask patterns, and record requests, translation faults, response stalls, and dependent-use delay under known hierarchy state. No such measurement is asserted here.

| Default | Hardware-supported direction | Numeric confidence | Proposed rule | Evidence limits |
|---|---|---|---|---|
| 2 (VLS and VLA) | No supported numerical retune; ordinary beat offsets belong elsewhere | Low for any calibrated finite weight | Keep 2 as control; enforce legality; contextual beat count for legal loads | Source-established exceptions/topology; no exact FPGA netlist, dynamic reachability dump, trap timing, or measured hierarchy/overlap cost |

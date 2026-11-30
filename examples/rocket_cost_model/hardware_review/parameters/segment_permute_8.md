# `segment_permute_8`: eight-field segment surcharge

**Independent-review scope correction:** NF-times formulas below describe conventional complete loop groups (and the corresponding store accounting), not every SLP load. The SLP lane-load path resets copies by group size and increments adjacent-load count once per copy; inspect actual records before applying NF-times scaling (G/tree-vect-stmts.cc:11380–11417). The native tuple lane optabs use RVVM tuple modes; a VLS table branch does not prove native explicit-VLS tuple reachability (G/config/riscv/riscv-v.cc:2003–2021; autovec.md:287–313). Local handshake counts are stage demands, not full instruction timing.

Source-only analysis for FireSimREFV256D128RocketConfig; no experiments, builds, or benchmark evidence. Paths use `G=<gcc-source>/gcc`, `C=<chipyard-source>`, and `S=C/generators/saturn`. Pins are those in TASK.md; original FPGA netlist and runtime memory timings remain unverified.

## Compiler meaning and reachability

Default **1**, in both `G/config/riscv/riscv.cc:391,414`; field declaration is `riscv-protos.h:246`. The wrapper `examples/rocket_cost_model/vector_cost_model.py:35,60-63,83-89` exposes this common field, applies the same value to VLS/VLA tables, and permits integers 1–64. It cannot express zero, different load/store penalties, or EEW dependence.

`riscv-vector-costs.cc:1094-1106` identifies vector_load/vector_store data references whose first group statement has `VMAT_LOAD_STORE_LANES`, then returns its group size. `adjust_stmt_cost:1135-1186` adds this parameter when that size is eight. `add_stmt_cost:1256-1290` obtains the ordinary builtin cost, applies the adjustment, then multiplies by `count` and records in the caller's region. Thus this is **additional cost per charged vector field**, not an eight-field instruction's total cost or a scalar-element cost. Ordinary aligned field costs come separately from `riscv.cc:12511-12515`. Defaults give `(1+1)` per counted field. Increasing the weight can change vector profitability, candidate comparison, and thresholds; it does not change instruction semantics or mandate segment selection.

Generic count details matter. `tree-vect-stmts.cc:1010-1096` records aligned accesses as vector_store/load in `vect_body`. The lane-store branch `:9190-9284,9383-9388` adds `group_size` per copy, including SLP after resetting copies to vector-statement count/group size. A single complete NF8 store therefore adds `8p`, atop eight field memory costs. Conventional grouped loads are costed through their constituent statements; unused load results additionally receive gap costs (`:11369-11414`). However, the SLP lane-load path resets copies to `vec_stmts_size/group_size` and increments `n_adjacent_loads` only once per copy (`:11381-11417`), before its call at `:11530-11536`. It must not universally be described as charging `8p` per load instruction. A complete single-tuple SLP load can receive only `p` through that path. Resolve this normalization asymmetry before calibrating one shared constant.

Representative reachable output is aligned `vlseg8e8/16/32/64.v` and `vsseg8e8/16/32/64.v`, including supported masked/length lane variants classified identically. The hook does not inspect mask density. It does **not** charge ordinary unit-stride, NF2–7, gathers, standalone permutations, scalar accesses, arbitrary hand-written segment intrinsics, or unaligned_load/store cost kinds. The latter bypass this switch even if implemented using segments. These ordinary accesses originate in the body; the hook itself does not hardwire a region and is not a one-time setup surcharge.

Support is constrained before costing: `tree-vect-data-refs.cc:68-105` consults array mode and the relevant lane optab; `riscv.cc:11929-11941` uses `get_tuple_mode`, implemented in `riscv-v.cc:2003-2021`. Actual tuple declarations in `riscv-vector-switch.def:152-155,184-186` and the corresponding SI/DI entries admit NF8 only through M1 or supported fractions, not M2/M4/M8. For equal memory EEW and SEW, the eight-field EMUL bound permits LMUL≤1. In mixed-width settings the relevant bound is eight times **EMUL**, not blindly eight times the current LMUL. Fraction availability also depends on element width/ELEN. VLS has a table entry but requires its own exact subpart/tuple/optab match; its existence does not prove every fixed-length mode reaches it.

## Exact hardware and analytical rates

`S/chipyard/SaturnConfigs.scala:33-37` selects VLEN256, DLEN128 and refParams. `rocket/Configs.scala:26-34` sets MLEN128 by default; this is 16 bytes, not the M64 variant. `common/Parameters.scala:23-36` selects double segment buffers and four-bank VRF. `mem/Mem.scala:124-128` instantiates the actual load/store segmenters. These are memory-path transpose buffers, not eight general execution-unit shuffle instructions.

For a clean, unmasked, page-contained operation with vstart=0, let E=EEW/8. `LoadSegmenter.scala:34-43,48-64,80-96` advances one record after consuming its fields, even when an eight-byte record occupies only half the compactor width. Its 16-byte response buffer stores one row per field and drains one row per handshake (`SegmentBuffer.scala:35-68,89-103`). Each load tile collects `16/E` records and then emits eight rows. `StoreSegmenter.scala:30-35,48-58` instead caps byte-element tiles at eight records through `sub_mlen`; it accepts eight field slices per tile. `StoreSegmentBuffer` drains one record chunk per output handshake, iterating field chunks when `8E>16` (`SegmentBuffer.scala:167-182,207-230`).

The resulting full-M1 counts are:

| EEW | VL | Load input/output handshakes | Store input/output handshakes | Payload bytes |
|---|---:|---:|---:|---:|
| 8 | 32 | 32 / 16 | 32 / 32 | 256 |
| 16 | 16 | 16 / 16 | 16 / 16 | 256 |
| 32 | 8 | 16 / 16 | 16 / 16 | 256 |
| 64 | 4 | 16 / 16 | 16 / 16 | 256 |

These are local resource counts, not measured instruction cycles. Double buffering can overlap filling and draining; summing both columns overstates steady-state service time. Conversely, first-tile availability, registered ownership, compactor stalls, VRF access and downstream memory can extend completion. NF8 EEW8 particularly has a 32-handshake local bottleneck versus 16 for eight independent full-width unit loads/stores. For EEW≥16, transpose ports alone supply no analogous doubled steady-state bottleneck.

As a short-vector example, VL=1 requires load input chunks `ceil(8E/16)` but still eight output field rows; a full-tuple store accepts eight field inputs and emits `ceil(8E/16)` chunks. This setup/tail amplification cannot be represented by one VL-independent surcharge. A dependent arithmetic consumer also waits for its particular output row; draining eight fields is not equivalent to delaying all consumers until final completion.

## Recommendation and limits

Replace the constant with an EEW/VL/direction-aware residual model after fixing count normalization. Model fill/drain occupancy and first-result delay separately, then subtract the ordinary field memory service already charged. With consistent per-field normalization, EEW8 supports a larger residual than EEW16–64; it does **not** justify assigning 8, 16, or 32 directly to `p`. The scalar-to-vector cost-unit conversion and overlap are unknown. Retain **1 as an uncalibrated control** under the current wrapper; no honest universal numeric increase follows from HDL alone.

Account jointly with aligned-load/store costs and generic permutation costs to avoid counting the same bytes/transposition twice. Masks may suppress memory requests without proportionally shrinking transpose scheduling. Page splits invoke frontend iterative handling (`frontend/IterativeFaultCheck.scala:227-254`); cache misses, alignment and branch state belong in separate conditional terms. Vector requests have a TileLink path (`rocket/Integration.scala:27-28,84-89`), so scalar-L1 hit timing is not a segment-latency surrogate. No specialized scratchpad benefit is assumed.

Falsifying checks should inspect dump counts for conventional versus SLP NF8, aligned versus unaligned classification, legal fractional modes, and compare accepted transpose handshakes across EEWs. Future isolated measurements should separate dependent first-result latency, independent sustained occupancy, tails, masks, and resident versus missing memory. No such measurements are claimed here.

| Default | Hardware-supported direction | Numeric confidence | Proposed rule | Evidence limits |
|---|---|---|---|---|
| 1, VLA/VLS | EEW8 residual higher than wider EEWs; no universal increase | High port-count confidence; low cost-value confidence | Normalize counts; contextual load/store, EEW, VL residual; retain 1 meanwhile | Source bounds; overlap, memory timing, original netlist and calibration unresolved |

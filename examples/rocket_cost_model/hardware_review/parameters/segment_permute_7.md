# segment_permute_7

**Independent-review scope correction:** NF-times formulas below describe conventional complete loop groups (and the corresponding store accounting), not every SLP load. The SLP lane-load path resets copies by group size and increments adjacent-load count once per copy; inspect actual records before applying NF-times scaling (G/tree-vect-stmts.cc:11380–11417). The native tuple lane optabs use RVVM tuple modes; a VLS table branch does not prove native explicit-VLS tuple reachability (G/config/riscv/riscv-v.cc:2003–2021; autovec.md:287–313). Local handshake counts are stage demands, not full instruction timing.

Scope: pinned GCC `1b306039`, Saturn `dfe75de2`, Rocket `55bcad0f`, FireSimREFV256D128RocketConfig. Paths below use G=the GCC directory and S=the Saturn directory specified in TASK.md. This is source analysis and analytical counting; no builds, hardware runs, or benchmark evidence were used.

## Compiler meaning and reachability

The exposed default is **1**, in both `rvv_vls_vector_cost` and `rvv_vla_vector_cost` (`G/config/riscv/riscv.cc:390,413`); the member is `common_vector_cost::segment_permute_7` (`riscv-protos.h:245`). The wrapper maps the field to the `segment_permute (7)` comment, changes both tables together, and attaches `generic_vector_cost` to Rocket (`examples/rocket_cost_model/vector_cost_model.py:35,61,120–145`). Its accepted integer range is 1–64; thus zero cannot be proposed through this wrapper.

`riscv_vector::costs::add_stmt_cost` obtains the ordinary target statement cost, calls `adjust_stmt_cost`, then records `count * stmt_cost` in the requested region (`G/config/riscv/riscv-vector-costs.cc:1256–1289`). `segment_loadstore_group_size` requires `vector_load` or `vector_store`, a data reference, and first group member with `VMAT_LOAD_STORE_LANES`; only group size seven selects this field (`1095–1107,1130–1180`). VLA versus VLS selection tests **loop vector mode**, rather than EEW or actual active VL. This is an additive abstract vectorizer weight, not an instruction latency or seven-cycle permutation.

For conventional aligned seven-field loop loads, each participating scalar field contributes its vector result cost, giving seven base load costs and seven increments per complete segment copy; unused load results also receive gap charges (`G/tree-vect-stmts.cc:11369–11412,11530–11537`). Stores explicitly increment `n_adjacent_stores` by group size (`9281`) and pass it to `vect_get_store_cost` (`9382–9387`). Thus with defaults a complete conventional segment costs 7(1+1)=14 units before other loop costs. This count is not universal: the SLP load branch sets `ncopies=vec_stmts_size/group_size` and increments `n_adjacent_loads` once per copy (`11380–11414`), so inspect its actual cost records before assuming seven increments there. The store branch has its own SLP copy calculation (`9210`).

Aligned cost records are body records (`tree-vect-stmts.cc:1010–1098`). Generic recording can apply inner-loop frequency weighting (`G/tree-vectorizer.cc:1859–1887`); there is no division by NF, VL, SEW, or payload bytes at this hook. Its accumulated cost can affect profitability and vector-mode selection, subject to the target's other selection heuristics. It does not directly change scheduler reservations.

Representative charged forms are autovectorized lane-array operations lowering to `vlseg7e8/16/32/64.v` and `vsseg7e8/16/32/64.v`, including applicable masked/length-controlled forms (`G/config/riscv/autovec.md:287–315`; `riscv-v.cc:4670–4710`). Architectural instruction availability alone does not imply this cost path: intrinsics and explicit assembly are not automatically these data-reference cost records. Unit loads, gathers/scatters, explicit shuffle instructions, and other NF values do not select it. Crucially, `unaligned_load`/`unaligned_store` records bypass the adjustment even when their underlying access is segmented (`tree-vect-stmts.cc:1030–1040,1080–1090`).

NF7 is supported rather than a dead setting: `riscv-modes.def:257–260` instantiates `RVV_NF8_MODES(7)` with fractional/m1 subparts; m2 tuples only exist through NF4 (`299–303`). `get_tuple_mode` and `riscv_array_mode` require an existing tuple (`riscv-v.cc:2006–2020`; `riscv.cc:11932–11943`). For ordinary EEW=SEW operations, NF7 therefore excludes LMUL m2/m4/m8: seven times EMUL must fit the eight-register-group limit. Fractional possibilities depend on element type. Do not interpret m8 loop candidates as legal seven-field m8 segments; mixed EEW/SEW requires EMUL reasoning.

## Hardware and analytical row model

The target config chooses VLEN=256, datapath=128 and REF parameters (`S/chipyard/SaturnConfigs.scala:33–37`). `WithRocketVectorUnit` makes mLen default to dLen (`S/src/main/scala/rocket/Configs.scala:12–28`), hence 16-byte memory/segment rows. REF enables double segment buffering and four-way VRF banking (`common/Parameters.scala:23–35`). These are dedicated memory transpose buffers, not seven ordinary execute-path shuffle instructions.

`LoadSegmenter.scala:34–42,74–96` consumes one architectural element's fields at a time, advancing field index in chunks of 16/EEW_bytes and element index by one only after the final field. `SegmentBuffer.scala:32–61,86–105` fills a per-field row, then emits one row per field through a single Decoupled output. A full row holds q=16/EEW_bytes elements. Consequently a block of q NF7 elements requires q*ceil(7/q) input handshakes and seven output handshakes. For m1, VL=256/SEW, there are two full blocks:

| EEW=SEW | VL | Load input handshakes | Load output rows |
|---|---:|---:|---:|
| 8 | 32 | 32 | 14 |
| 16 | 16 | 16 | 14 |
| 32 | 8 | 16 | 14 |
| 64 | 4 | 16 | 14 |

These are interface service requirements, not end-to-end cycle predictions. Byte loads expose a real row-utilization penalty despite their dense 224-byte payload requiring only fourteen ideal memory beats.

Stores differ. `StoreSegmenter.scala:30–38,49–58` limits byte-element blocks to eight elements (`sub_mlen=1`), while other widths use q. It accepts seven field inputs per block. `StoreSegmentBuffer` emits `rows * ceil(7/q)` element/field chunks (`SegmentBuffer.scala:179–183,223–250`). Full m1 byte stores therefore use four blocks, 28 input handshakes and 32 output chunks; EEW16/32/64 stores use two blocks, 14 inputs and 16 output chunks. The compactor can pack these chunks into denser memory transactions; it cannot eliminate the upstream chunk handshakes. StoreSequencer independently uses the same byte-block restriction (`backend/StoreSequencer.scala:27–29,48–50`). Double buffering permits fill/drain overlap but backpressure, bank ownership transitions and startup/drain remain; summing both sides as an obligatory serialized latency would be wrong.

For small VL=1, a byte load has one input chunk and seven output rows; a byte store has seven inputs and one output chunk. The same GCC field charges cannot represent both. Masks preserve segment structure; disabled bytes do not justify scaling row demand by active-mask population. Dependent arithmetic waits for loaded rows, while independent work may overlap; backend load response readiness is coupled to sequencer and VRF write readiness (`Backend.scala:359–374`). Memory misses, page crossings and bank conflicts can dominate. Unit contiguous segments have a flattened address-generator fast path (`mem/AddrGen.scala:42–72`), but split segments lose its conditions. Vector requests use the TileLink route: integration initializes both route registers true and never updates them (`rocket/Integration.scala:84–126`); scalar-L1 hit latency is not a substitute for this path's cost.

## Recommendation and falsifying checks

Replace the shared constant with separate load/store, EEW and active-VL rules when changing GCC is allowed. Model segment service as overlapping row resources, plus startup/tail penalties, and subtract the base load/store allowance already charged. Normalize the residual by the **actual number of cost records**, ordinarily seven per complete copy. Do not set the field to 7 or 32 simply because those counts appear above.

Within the present wrapper, retain **1 as an uncalibrated control**. Source establishes positive overhead and a stronger byte-width concern; it does not establish an honest universal replacement integer. Increasing the scalar could help byte segments while overpricing short-VL or wider cases and cannot repair unaligned bypass or SLP counting. Cross-check aligned-load/store settings, generic permute costs, LMUL legality/pressure, and vsetvl overhead to avoid double counting. Falsify the proposed resource model with independently verified RTL handshake traces for NF7 widths, short tails, masks, page splits, and dependent versus independent consumers; separately inspect compiler cost dumps for conventional, SLP, and unaligned lane groups. The original FPGA netlist and measured target costs remain unavailable.

| default | hardware-supported direction | numeric confidence | proposed rule | evidence limits |
|---|---|---|---|---|
| 1 | Positive residual; byte-width pressure stronger | Low for a universal integer | Separate direction/EEW/VL row model; retain 1 pending calibration | Source service counts, overlapping buffers; no recovered netlist or measured latency |

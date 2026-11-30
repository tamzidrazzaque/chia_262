# segment_permute_6

**Independent-review scope correction:** NF-times formulas below describe conventional complete loop groups (and the corresponding store accounting), not every SLP load. The SLP lane-load path resets copies by group size and increments adjacent-load count once per copy; inspect actual records before applying NF-times scaling (G/tree-vect-stmts.cc:11380–11417). The native tuple lane optabs use RVVM tuple modes; a VLS table branch does not prove native explicit-VLS tuple reachability (G/config/riscv/riscv-v.cc:2003–2021; autovec.md:287–313). Local handshake counts are stage demands, not full instruction timing.

Source aliases: `G=<gcc-source>/gcc`; `C=<chipyard-source>`; `S=C/generators/saturn`. This is a source-based analysis of the specified GCC/Saturn/Rocket pins, not a timing experiment or recovered FPGA-netlist claim.

## Compiler meaning and reachability

Default **1**, in both VLS and VLA cost tables (`G/config/riscv/riscv.cc:389,412`); declaration is `common_vector_cost::segment_permute_6` (`riscv-protos.h:244`). The wrapper's `COMMON_COMMENTS` maps the exposed name to `segment_permute (6)` and applies common-table edits to both tables (`examples/rocket_cost_model/vector_cost_model.py:35,96`); allowed proposals are integers 1–64. It therefore cannot express zero or an EEW-dependent value.

The operative chain is generic vectorizer cost records → `costs::add_stmt_cost` (`riscv-vector-costs.cc:1256`) → builtin base cost → `adjust_stmt_cost` → `record_stmt_cost(where,count*stmt_cost)`. `segment_loadstore_group_size` requires a data reference, `vector_load` or `vector_store`, and the group's first statement to have `VMAT_LOAD_STORE_LANES` (`:1090–1106`). Exactly group size six selects this field (`:1169–1174`). The adjustment chooses VLA by the *loop vector mode*, otherwise VLS. It adds no scalar surcharge and introduces no separate permutation instruction.

Aligned lane loads/stores record body costs (`G/tree-vect-stmts.cc:1010–1090`). Conventional non-SLP six-member loads cost each used result, plus unused-result gaps on the first member (`:11369–11415`), giving six field charges per segment copy. Stores explicitly accumulate `group_size` per copy (`:9281`) and record that count (`:9385`). Thus the usual NF6 operation costs `6*(align_load_or_store+segment_permute_6)`, or 12 default cost units, not one extra unit per instruction. Multiple copies multiply this again. **There is a load-SLP caveat:** the lane branch sets `ncopies=vec_stmts_size/group_size` then increments `n_adjacent_loads` once per copy (`:11380–11415`); its local record is not automatically sixfold. Actual vectorizer records must establish the count before applying a sixfold formula to SLP.

`unaligned_load` and `unaligned_store` use separate kinds and bypass this adjustment entirely, despite lane instructions supporting unaligned accesses (`tree-vect-stmts.cc:1032,1089`; `riscv-vector-costs.cc:1127`). Ordinary unit-stride, gather/scatter, arbitrary `vec_perm`, intrinsic-authored segment instructions, and non-lane deinterleave sequences do not receive this field merely because their final assembly resembles segmentation. Explicit statement records retain their region, but this normal lane path charges the body, not a one-time prologue transpose.

Support also limits reachability. `TARGET_ARRAY_MODE` calls `get_tuple_mode` (`riscv.cc:11932`; `riscv-v.cc:2006`); generic lane support then requires the matching convert optab (`tree-vect-data-refs.cc:68–110`). NF6 tuple modes exist for M1/fractional groups, not M2/M4/M8 (`riscv-modes.def:169–262`). For equal memory EEW and SEW this agrees with NF*EMUL≤8: six M2 fields are illegal. Fractional choices are further restricted by element width (e.g. DI has M1, SI M1/MF2). Fixed VLS modes do not obtain these RVV tuple subparts; their integer fallback lacks the VT lane expanders. Consequently the VLS initializer/adjustment branch is not evidence of an ordinary reachable VLS NF6 lane operation. The actual expanders require `TARGET_VECTOR_AUTOVEC_SEGMENT` (`autovec.md:287–313`) and preserve mask/length (`riscv-v.cc:4670–4715`).

## Exact-target structural limits

`FireSimREFV256D128RocketConfig` selects REFV256D128 (`C/generators/firechip/chip/src/main/scala/TargetConfigs.scala:262`); `S/chipyard/SaturnConfigs.scala:33–37` selects VLEN256, DLEN128. `rocket/Configs.scala:28` defaults MLEN to DLEN, hence **MLEN128 = 16 bytes**. REF enables double segment buffering and four VRF banks (`common/Parameters.scala:23–35`). These are active configuration choices, not generic defaults.

`mem/LoadSegmenter.scala:34–42` consumes one element's fields at a time. Each handshake takes up to `16/EEW_bytes` consecutive fields; NF is encoded as five for six fields. It advances the element only when all fields finish. `LoadSegmentBuffer` accumulates a 16-byte row per field and emits six rows, one handshake each (`mem/SegmentBuffer.scala:11–107`). Completion of filling a bank precedes draining it. Double buffering permits overlap with the other bank, not unlimited fill/drain concurrency.

Let `E=16/EEW_bytes`. A full load tile holds E elements per field: input handshakes are `E*ceil(6/E)`, output handshakes six. Store behavior differs: `StoreSegmenter.scala:31–38` caps rows at eight for byte elements; it ingests one field per handshake. `StoreSegmentBuffer` then emits each element's fields, potentially in multiple chunks (`SegmentBuffer.scala:166–174,224–247`). Full store tiles hold `R=min(8,E)` elements: six input handshakes and `R*ceil(6/E)` output handshakes.

| EEW | Load tile elements | Load in/out | Store tile elements | Store in/out |
|---|---:|---:|---:|---:|
| 8 | 16 | 16/6 | 8 | 6/8 |
| 16 | 8 | 8/6 | 8 | 6/8 |
| 32 | 4 | 8/6 | 4 | 6/8 |
| 64 | 2 | 6/6 | 2 | 6/6 |

These are **handshake occupancy counts**, not measured cycles: compactor availability, writeback, VRF hazards, memory responses and bank switching can add stalls. They also are not necessarily memory-bus beat counts. At reset the integration selects TileLink for loads/stores (`rocket/Integration.scala:90–119`); scalar L1 warmth does not establish vector-hit latency. Cache-line/page splits and downstream state remain separate costs.

## Analytical examples and recommendation

For equal EEW/SEW, LMUL1, full VL=32/16/8/4 at SEW8/16/32/64, the two load tiles require total input handshakes 32/16/16/12 and 12 output rows. Full stores require input counts 24/12/12/12 and output counts 32/16/16/12. The byte case therefore has distinctly greater segment-path pressure despite the identical compiler surcharge. In a sustained ideal double-buffered stream the bottleneck is the maximum of input/output counts; a single dependent load followed immediately by computation additionally exposes filling and draining. Short VL pays underfilled tiles; masks do not justify multiplying occupancy by active-mask density because transpose counters do not count only active elements. Store masks propagate separately (`StoreSegmenter.scala:51`; `SegmentBuffer.scala:170`). Branch prediction and loop-control costs should stay outside this transpose term.

**Recommend a contextual rule, retaining 1 only as an uncalibrated control meanwhile.** Estimate load/store segment-path occupancy from VL, EEW, NF, tails and available overlap; subtract the already charged ordinary memory/VRF service, then divide residual cost by the actual charged count. Establish the cycle-to-cost-unit scale jointly with `align_load`/`align_store`. No honest single numeric replacement follows from these counts: increasing the field helps represent byte transpose pressure but can overcharge EEW64, and baseline six vector costs already account for substantial transfer work. Avoid adding complete segment latency on top of those base costs.

Falsifying checks should inspect lane-versus-unaligned cost records, load-SLP multiplicity, legal LMUL selection, masked/tail occupancy, ready/backpressure traces, and sustained versus dependent instruction timing on the exact target. Changing this field cannot repair absent surcharge on unaligned kinds, unsupported VLS tuples, or spill costs from register pressure. No benchmark history is evidence here.

| default | hardware-supported direction | numeric confidence | proposed rule | evidence limits |
|---|---|---|---|---|
| 1 | EEW/VL/context dependent; strongest upward pressure for byte segments | Low for a scalar value; high for structural counts | Residual segment occupancy / actual cost count, with separate load/store and EEW rules | No recovered FPGA netlist, cycle calibration, or measured overlap; unaligned and SLP reachability caveats |

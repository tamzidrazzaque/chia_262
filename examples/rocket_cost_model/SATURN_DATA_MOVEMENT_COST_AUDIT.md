# Saturn data-movement cost audit

Status: source-grounded hypothesis and characterization design; no data-movement
cost patch or target timing has been produced. This audit uses the pinned GCC
and Saturn/Rocket source reviews in hardware_review because the full Saturn
source checkout is not present in this worktree. The audited pins are GCC
1b306039ac49f8ad91ca71d3de3150a3c9fa792a, Saturn
dfe75de2a8868d51d42c20612821431a9fcf645e, and Rocket
55bcad0f59436de98ea510334121de8546b9e9d7. Source-derived pipeline depths
and progress rules are not GCC cost units or elapsed cycles.

## Strongest representation mismatch

GCC represents many vector shuffles as one vec_perm cost record. Its RISC-V
base cost is a single permute_cost (config/riscv/riscv.cc:12539–12540), which
does not inherently distinguish SEW, VL, or the final lowering. RISC-V
lowering can emit a single gather or a two-gather sequence with selector
arithmetic/masks (config/riscv/riscv-v.cc:3004–3091; vectorizer callers
include tree-vect-stmts.cc:3365–3405,11030–11042 and
tree-vect-slp.cc:11082).

Saturn has distinct progress mechanisms. Group slides make progress by
128-bit datapath groups (Sequencer.scala:46–54,
ExecuteSequencer.scala:146,160,360), while vector-index gather and compress
are sequenced elementwise (Instructions.scala:214–218). The permute unit is
pipelined (PermuteUnit.scala:12–26), but that depth is not initiation
interval, whole-operation latency, or cost per vector. A global increase to
permute_cost would conflate these paths and could make slides worse while
still underpricing vector-index gathers/compress.

## Related transfer and reduction traps

- GCC's scalar_to_vec and vec_construct costs may charge a materialization
  that final .vx/.vf arithmetic absorbs. Confirm the instruction stream before
  changing transfer weights.
- A fold-left reduction can record vec_to_scalar in the loop body as a proxy
  for the ordered recurrence (tree-vect-loop.cc:5384–5401); another reduction
  path records vector work and extraction in the epilogue (:5444–5449).
  Treating every such record as just a scalar extraction can misprice the
  recurrence, while adding the whole reduction again can double-count it.
- Indexed-memory gathers are separate from register vrgather; do not group
  memory IFNs with vec_perm.

## Small characterization matrix

Use direct assembly, read back actual VL, and inspect disassembly before
dispatch. Start with e32,m1 VL 1/4/8 and e64,m1 VL 1/2/4 (short, half, and full
VLMAX on this target):

| Mechanism | Contrasts |
|---|---|
| Permute | vslideup/down group progress; vrgather.vx scalar-index progress; vrgather.vv vector-index elementwise progress; vcompress.vm dense versus sparse masks |
| Scalar/vector transfer | Materialized vmv.v.x/vfmv.v.f versus .vx/.vf arithmetic operands; isolate vmv.x.s/vfmv.f.s extraction and vmv.s.x/vfmv.s.f insert |
| Reduction | Integer vredsum.vs; only add vfredusum.vs/vfredosum.vs after verifying target factory support and scalar-reference semantics |

For indexed forms, use in-range indices. For vrgatherei16.vv, stay within the
legal e16 register group and verify the target supports the instruction.
ISA legality does not prove assembler, backend, or Saturn execution support.
Measure dependent result chains and independent chains separately. Keep
vsetvli outside the timed body or include it in every matched case. Validate
all outputs and fence/consume results before ending the cycle interval.

## Avoiding double counts

Selector arithmetic, masks, and invariant setup around multi-gather lowering
may already be recorded or hoisted. Do not price all final assembly on top of
those records without tracing each cost entry. Do not charge a broadcast if
.vx/.vf absorbed it. Do not add an entire ordered reduction to a vec_to_scalar
record that already proxies the body recurrence. A masked compress may still
sequence over VL rather than only active population; do not assume sparsity
scales issue demand without measurement.

## Next experiment

First extract vec_perm, transfer, and reduction cost records from a selected
workload and map each to final assembly/lowering. Then characterize the narrow
mechanisms above on Saturn. Propose a lowering-aware cost abstraction only for
the records whose costs and final instructions show a mismatch. Keep this
track independent of the indexed/strided-memory and active-VL experiments.

The first targeted screen should contrast `vslideup.vx`, `vslidedown.vx`,
`vrgather.vx`, and `vrgather.vv` at e64,m1 VL1/2/4 (12 cases). Use fixed
nontrivial source lanes and in-range gather indices; initialize all VLMAX lanes,
and seed the slideup destination before timing. Verify each active output lane,
the actual VL, SEW/LMUL, and final disassembly. The existing
`microbench/memory_rvv` checker assumes load/store outputs and its summary
schema reports memory request estimates; adding shuffle cases as new pattern
strings would silently misdescribe them. Reuse its case-isolated run and cycle
collection pattern in a separate operation-specific suite/schema, keeping
matched output-store/fence control and per-case failure continuation. Treat
these as repeated single-destination path measurements first; add dependent or
independent chains only if the initial screen distinguishes mechanisms.

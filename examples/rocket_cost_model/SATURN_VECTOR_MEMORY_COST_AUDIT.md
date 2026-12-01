# Saturn vector memory costing audit

Status: pinned-source audit, target memory screen, local V3 implementation,
full NAB test-input build/correctness and assembly comparison are complete.
All 18 warmups and 126 target memory cases passed. The non-neutral V3 factor
remains an exploratory GCC-cost sensitivity, not a calibrated coefficient.

## GCC cost path

For GCC revision `1b306039ac49f8ad91ca71d3de3150a3c9fa792a`, native RVV
gather/strided memory IFNs take a different path from ordinary contiguous
vector loads and stores:

- The gather-load IFN branch in `gcc/tree-vect-stmts.cc:11603–11612` records
  `vect_nunits_for_cost(vectype)` scalar-load costs.
- The matching scatter-store branch at `gcc/tree-vect-stmts.cc:9479–9485`
  records the corresponding number of scalar-store costs.
- The generic `vector_load`/`vector_store` remapping in
  `record_stmt_cost` (`gcc/tree-vect-stmts.cc:95–109`) does not intercept
  these direct scalar-cost records. Changing the RISC-V
  `vector_gather_load_cost` or `vector_scatter_store_cost` table fields alone
  therefore will not change this native-IFN path.
- Ordinary contiguous/unaligned vector accesses are costed separately at
  `gcc/tree-vect-stmts.cc:1010–1155`. Segment adjustments have their own
  path in `gcc/config/riscv/riscv-vector-costs.cc:1093–1107,1152–1210`.

The first implementation should replace the lane-scaled scalar surrogate at
the native gather/strided IFN consumers, rather than add another charge on top
of it. Keep scalar memory, contiguous vector memory, and segment costs
independent. Record the IFN, source location, EEW, estimated lanes, copies,
mask assumptions, and old/new cost so changed units are auditable.

## First isolated implementation

The reviewed neutral candidate is
[`candidates/saturn-vlen256-native-memory-v1`](candidates/saturn-vlen256-native-memory-v1/README.md).
It layers on the width-only baseline, then adds a target hook whose default is
false. Only the two `gs_info.ifn != IFN_LAST` costing branches select the
existing `vector_gather_load`/`vector_scatter_store` categories when the
Saturn tune is active. It preserves the original `cnunits` count, statement,
and `vect_body` location, so it replaces the scalar category instead of
adding a second charge. Scalar-baseline costing, non-Saturn tunes, contiguous
accesses, segments, and the `IFN_LAST` emulation paths remain unchanged.

The current scalar and vector gather/scatter weights are all 1. Therefore this
version predicts a cost-trace category change but no numeric cost,
profitability, or assembly change **relative to the same width-only compiler**.
The full patch also includes width-only changes, so it is not expected to match
pristine stock code in general. The category reroute is an attribution/control
step, not a calibrated model. A subsequent treatment must change only the
Saturn native indexed/strided price, keep V5 width fixed, and bind any
coefficient to hardware and cost-trace evidence.

Scope caveat for V3: its two native-IFN cost consumers explicitly select the
gather/scatter category, but `record_stmt_cost` also remaps generic
`vector_load`/`vector_store` records to those categories whenever
`STMT_VINFO_GATHER_SCATTER_P` is set. The Saturn factor in the RISC-V category
price therefore reaches every such record, not only the native-IFN branches.
The tested fallback emits `vluxei64.v`/`vsuxei64.v`, which supports treating
that case as indexed memory, but the full set of category callers and lowering
forms still needs auditing. If any affected record represents a non-indexed or
software-emulated operation, split out a dedicated indexed category before
using V3 as an isolated hardware treatment.

The local QEMU check passed 18 cases and 126 repeats; its cycles are functional-only.
The first target run used seven repeats per case, and all 18 warmups and 126
timing cases passed. Median adjusted cycles per vector operation were:

| Pattern | Load VL1 / VL2 / VL4 | Store VL1 / VL2 / VL4 |
|---|---:|---:|
| Contiguous | 1.000 / 1.000 / 1.000 | 2.250 / 2.250 / 2.250 |
| Strided | 6.000 / 6.000 / 11.000 | 6.000 / 6.000 / 16.105 |
| Indexed | 6.000 / 11.000 / 16.000 | 6.000 / 11.000 / 16.102 |

These adjusted values subtract a matched loop control, but retain observation
and fence overhead. Raw cycles and full repeat ranges are in
[`hardware_review/characterization/memory-v1/README.md`](hardware_review/characterization/memory-v1/README.md)
and machine-readable `summary.json`. There are seven within-one-boot repeats,
not independent boots. The address footprint is small and repeatedly hot, and
each case uses one destination vector register. This is not a streaming
bandwidth, independent-load-throughput, or general latency result. The
expected request counts are structural estimates, not observed transactions.

## Saturn hardware hypothesis

Existing source review for the accepted target describes a 128-bit vector
memory/TL path with VLEN256. Unit-stride traffic can pack multiple elements
into each 16-byte request, whereas ordinary indexed or strided traffic
progresses one element per request. Under that model, e32 VL8 needs about two
contiguous request beats versus eight indexed element requests; e64 VL4 is
about two versus four. These are request-demand estimates, not latency or
cycle ratios. Alignment, cache behavior, translation, index generation,
outstanding requests and shared-path contention also matter. Do not equate
request counts to GCC relative cost units or target cycles.

The Saturn segmenter is a separate transpose path. Do not treat segment
operations as indexed memory or infer a generic vector-shuffle penalty from
their hardware implementation.

## Workload reach and limits

The private NAB vectorizer dump was recompiled with the native-memory candidate
and the existing V5 compiler. The shared gather-load category is reached at
two sites in `molutil.c` (lines 583 and 603), each with four lanes and cost 4.
The first is an indexed gather IFN; the second is a direct-strided
`MASK_LEN_STRIDED_LOAD` IFN. V5 records both as four scalar-load costs, also
totaling 4. No native scatter category is reached in this translation unit.
The loop decisions remain unchanged between these artifacts; the extracted
normalized decision records match (192 per dump). The assembly includes
`vluxei64.v` and `vlse32.v`, but the dump/assembly mapping is not sufficient to
claim a one-to-one site mapping. The generated assembly is byte-identical (SHA-256
`6854befa373754d1affbb9982b849f592e33aa46d181ae545c8fcf45275e6ad6`). This
confirms workload reach and no assembly delta in this source file, not dynamic
execution frequency or runtime significance.

Important comparison limit: the memory candidate uses width-only costing,
whereas the existing V5 compiler also has the FP execution-group charge. Their
whole-dump vector-statement cost totals therefore differ outside the two memory
records. This comparison does **not** prove full cost-total neutrality of the
memory remap against width-only. The exact width-only cost dump remains the
needed control before making that claim. Existing MCF role-2 traces show no
gather/scatter category. The fixed guest has no enabled RISC-V PMU or profiling
tools, so NAB/Cactu hotness remains unknown without a separate instrumentation
treatment.

The neutral candidate built with GCC 15.1.0 from the pinned revision. In
representative native gather-load and scatter-store loops, 143 cost records
matched against the same source with the Saturn hook disabled after normalizing
the category name; aggregate totals, vectorization decisions, and assembly
matched. Saturn traces use vector gather/scatter categories at count 8 and cost
8. A Rocket-tune control retained scalar-load costing. This validates the
neutral hook behavior, not its workload reach or a changed cost model.

The first non-neutral combined nonunit-memory sensitivity probe is
[`saturn-vlen256-nonunit-memory-v2`](candidates/saturn-vlen256-nonunit-memory-v2/README.md).
Relative to the V1 neutral candidate, it doubles the Saturn vector
gather/scatter category's price from 1 to 2 while preserving the lane count.
In the native IFN path this raises both indexed and direct-strided prices; the
same category can also be requested by other gather/scatter cost paths. It is
one extra abstract cost unit per lane, not a cycles-to-cost conversion. On the
actual NAB translation unit both records change from count 4 / cost 4 to count
4 / cost 8. The indexed site at source line 583 moves from inside cost 8 to 12,
runtime profitability threshold 4 to 8, and static threshold 11 to 20. The
direct-strided site at line 603 moves from 7 to 11, runtime threshold 4 to 16,
and static threshold 15 to 64. GCC's loop decisions remain unchanged, and the
generated assembly remains byte-identical to V1
(SHA-256 `6854befa373754d1affbb9982b849f592e33aa46d181ae545c8fcf45275e6ad6`).
Thus the coefficient affects modeled profitability in this file without
changing its code. This was an isolated local compile, not a full NAB build,
correctness run, or hardware measurement. A Rocket-tune negative control emits
no gather/scatter category, and its 15-instruction stream matches stock.

V2 is a controlled combined-cost coefficient ablation against V1, not against
the exact width-only full cost dump. The earlier V5-versus-V1 whole-dump
comparison still has unrelated FP cost differences; do not conflate these
controls. Because indexed and direct-strided target measurements differ, V2 is a
temporary shared-category experiment rather than the final model. It must not
split by inspecting `gs_info.ifn`: GCC chooses direct-strided
`MASK_LEN_STRIDED_LOAD/STORE` later, and skips that selection during costing.
V2 is not approved for hardware use and does not establish a workload speedup.


## Lowering-aligned indexed probe v3

The next candidate,
[`saturn-vlen256-indexed-memory-v3`](candidates/saturn-vlen256-indexed-memory-v3/README.md),
factors `direct_internal_fn_supported_p(IFN_MASK_LEN_STRIDED_*, vectype,
OPTIMIZE_FOR_SPEED)` into one helper used by both cost classification and the
later lowering decision. The cost path uses it only for non-explicit-gather
`VMAT_GATHER_SCATTER` statements. Supported direct-strided operations retain
the scalar-lane surrogate; explicit gathers and unsupported-stride fallbacks
use the doubled indexed category. This matches operation selection instead of
classifying by C source form or the earlier `gs_info.ifn`.

Built with the existing GCC 15.1.0 worktree and private SPEC NAB
`molutil.c`, using the role build's ISA/vector/optimization flags with the
Saturn tune selector active, V3 records the indexed gather at line 583 as four
`vector_gather_load` units at cost 8 (inside cost 12; runtime threshold 8;
static threshold 20). The direct-strided load at line 603 remains four
`scalar_load` units at cost 4 (inside cost 7; runtime threshold 4; static
threshold 15). V2 instead priced that line through the shared gather category
at 8 (inside cost 11; runtime threshold 16; static threshold 64). The V3 dump
shows `.MASK_LEN_STRIDED_LOAD`; assembly has `vluxei64.v` for the indexed path
and `vlse32.v` for the direct-strided path. The complete `molutil.s` SHA-256
is unchanged from V2 (`6854befa373754d1affbb9982b849f592e33aa46d181ae545c8fcf45275e6ad6`).
This translation unit therefore has no decision or code-generation change,
while its cost attribution is corrected. The exact result is a local
translation-unit diagnostic; full NAB correctness and code-generation evidence
is recorded below. No V3 hardware timing has been collected.

Additional local probes exercised indexed load/store fallbacks (`vluxei64.v`,
`vsuxei64.v`) and a struct member store lowered as `.MASK_LEN_STRIDED_STORE`
/`vsse32.v`. A Rocket-tune compile emitted the same indexed instruction
sequence as the stock control in the earlier negative-control check. These
probes establish representative path coverage but do not exhaust masked,
partial-vector, or every-mode combinations; those remain before accepting V3
for a full application build.

The target screen supports two distinct initial signals, but not a cost-unit
conversion: indexed load/store adjusted cycles rise roughly 6→11→16 from VL1 to
VL4, while contiguous load/store remain roughly 1.0/2.25 cycles per vector
operation despite the VL4 request estimate increasing to two. Strided VL1 and
VL2 are similar, with higher VL4 cost; the store VL4 distribution has more
spread. This makes a single gather/scatter coefficient for both vector-indexed
and scalar-strided offsets a poor next abstraction. GCC exposes `STMT_VINFO_STRIDED_P` and
`STMT_VINFO_GATHER_SCATTER_P` alongside IFN, offset type, offset vector type,
and scale in `gather_scatter_info`, but those do not alone identify final
lowering. A local constant-stride C probe (`src[2*i]`) generated
`vluxei64.v` with vector offsets, not `vlse64.v`. V3 instead shares the target
support predicate with lowering and verifies the actual NAB `vlse32.v` path. Treat the observed scaling as a hypothesis from a hot,
single-destination test and check it against the relevant RTL execution paths.

Next: retain V2 as the combined-category ablation and V3 as the
lowering-aligned indexed probe. Full NAB test-input correctness and codegen
validation are now complete. Before selecting V3 for hardware, complete
masked/partial-vector and grouped/interleaved path checks. For any
later indexed-memory treatment, replace the scalar-lane surrogate rather than
adding to it. For a native indexed operation, keep GCC's current lane count
`N = vect_nunits_for_cost(vectype)` and use `cost = N * c_indexed_request`; this
preserves GCC's V5 width estimate and changes only the per-request price. Keep a
separate `c_strided_request` and only apply it when the selected operation is
actually direct-strided. Do not infer that class from C source syntax: the
constant `2*i` probe lowered to `vluxei64.v`. Keep contiguous vector-load/store
prices and the segment-transpose path unchanged. Retain the current scalar
surrogate as the non-Saturn and emulated fallback. The target screen shows
indexed adjusted cycles/op rising 6/11/16 at VL1/2/4, versus 1/1/1 for
contiguous loads and 2.25/2.25/2.25 for contiguous stores. These are hot,
single-destination loop results with observation/fence overhead, not a direct
mapping to GCC units. Choose and justify a relative cost coefficient before a
new hardware comparison; do not claim it is calibrated by multiplying target
cycles into GCC cost units. Keep active-VL costing and segment costing separate.

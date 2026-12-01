# Saturn vector memory costing audit

Status: pinned-source audit, neutral GCC patch, first target memory screen, and
private NAB cost-dump reach check are complete. All target microbenchmark cases
passed. A non-neutral memory coefficient has not yet been calibrated.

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
and the existing V5 compiler. The new gather-load category is reached at two
sites in `molutil.c` (lines 583 and 603), each with four lanes and cost 4. V5
records the corresponding statements as four scalar-load costs, also totaling
4. No native scatter category is reached in this translation unit. The line
603 site is an indexed gather, not evidence of a direct strided IFN. One of the
two gather sites is emitted as an indexed gather; the other is rejected at the
same vector/scalar profitability comparison in both dumps. The rejected
alternatives report vector/scalar iteration costs of 18/3 at VF4 and 10/3 at
VF2; the normalized loop-decision records match (192 per dump). The assembly
contains an indexed `vluxei64.v`; a separate `vlse32.v` elsewhere in the object
is not tied by the diagnostic to either native gather-cost record. The
generated assembly is byte-identical (SHA-256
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

The target screen supports two distinct initial signals, but not a cost-unit
conversion: indexed load/store adjusted cycles rise roughly 6→11→16 from VL1 to
VL4, while contiguous load/store remain roughly 1.0/2.25 cycles per vector
operation despite the VL4 request estimate increasing to two. Strided VL1 and
VL2 are similar, with higher VL4 cost; the store VL4 distribution has more
spread. This makes a single gather/scatter coefficient for both vector-indexed
and scalar-strided offsets a poor next abstraction. GCC exposes `STMT_VINFO_STRIDED_P` and
`STMT_VINFO_GATHER_SCATTER_P` in addition to the IFN, offset type, offset
vector type, and scale in `gather_scatter_info`. A local constant-stride C
probe (`src[2*i]`) generated `vluxei64.v` with vector offsets, not `vlse64.v`.
So source-level regular stride or `STMT_VINFO_STRIDED_P` alone may not identify
the Saturn operation path. Validate the marker, selected IFN, and emitted
opcode against the real NAB dump, then split the model by actual indexed versus
direct-stride lowering while preserving contiguous and segment paths. Treat the observed scaling as a hypothesis from a hot,
single-destination test and check it against the relevant RTL execution paths.

Next: use the verified NAB pilot as initial workload feedback, then construct
an indexed-memory treatment that replaces the scalar-lane surrogate rather than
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

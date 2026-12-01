# Saturn vector memory costing audit

Status: pinned-source audit complete; local case-isolated memory screen passes
QEMU correctness; the first target screen is now being staged after the
width-only NAB pilot. A neutral Saturn-only cost-category patch builds successfully and passes a
controlled gather/scatter trace and assembly comparison. No non-neutral memory
coefficient has been calibrated.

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

The memory benchmark's local QEMU check passed 18 cases and 126 repeats with
VL1/2/4 readbacks. Its QEMU cycle fields are functional-only. The target screen
reports correctness and cycles per case for repeated aligned hot addresses;
it does not measure streaming bandwidth, independent memory-level parallelism,
or TLB misses.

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

The private NAB vectorizer dump records a native gather site at `molutil.c:583`
as four scalar-load cost units, a strided load at `:603`, and further gather
sites near `:810` and `:881`. Static disassembly has three indexed operations in
stock and 24 combined `vlse`/`vsse`/`vluxei` operations in width-only/V5. This
proves compiler reach and a code-generation change only; it does not establish
dynamic execution frequency or runtime significance. Existing MCF role-2 cost
traces show no gather/scatter category. The fixed guest has no enabled RISC-V
PMU or profiling tools, so NAB/Cactu hotness remains unknown without a separate
instrumentation treatment.

The neutral candidate built with GCC 15.1.0 from the pinned revision. In
representative native gather-load and scatter-store loops, 143 cost records
matched against the same source with the Saturn hook disabled after normalizing
the category name; aggregate totals, vectorization decisions, and assembly
matched. Saturn traces use vector gather/scatter categories at count 8 and cost
8. A Rocket-tune control retained scalar-load costing. This validates the
neutral hook behavior, not its workload reach or a changed cost model.

Next: finish the first target memory screen; compare the candidate's NAB
vectorizer trace and ELF against the same width-only baseline; verify that only
native indexed/strided records change category and that numeric totals and the
ELF remain unchanged. Then select a separate bounded Saturn request-cost
coefficient treatment from the measured per-case results. Keep active-VL costing
and segment costing separate.

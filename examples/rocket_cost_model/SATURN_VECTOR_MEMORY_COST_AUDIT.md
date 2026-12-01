# Saturn vector memory costing audit

Status: pinned-source audit complete; no memory-cost patch or hardware run has
been started. This is the next structural hypothesis after the current FP
characterization and NAB pilot.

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

Next: finish the FP benchmark/correctness diagnosis, collect one valid
width-only NAB pilot if it remains admitted, then build a bounded cost trace
for one actually exercised native indexed/strided region before proposing a
numeric rule. Keep active-VL costing and segment costing separate.

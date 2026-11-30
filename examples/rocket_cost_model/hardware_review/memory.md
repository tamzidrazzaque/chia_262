# Saturn/Rocket memory bottleneck audit

Initial hardware-review record. The subsequent [reviewed parameter conclusions](parameters/CONCLUSIONS.md) and [independent verification](parameters/README.md) qualify GCC reachability, counts, allocation effects, and numerical interpretations.

Read-only inspection of exact clean pinned Saturn dfe75de2 and Rocket 55bcad0 sources under `<chipyard-source>`. No simulation/build/worker actions. References prefixed S are relative to `generators/saturn/src/main/scala`; docs are in `generators/saturn/docs/tex`. This report establishes implementation mechanisms, not measured workload bottlenecks.

## Most important findings

1. **The default vector path bypasses scalar L1.** S/rocket/Integration.scala:27-28 creates TL path attached to atlNode; :84-89 initializes both load/store_use_tl_reg true, with no assignments elsewhere in this module. The routing at :100-116 therefore selects TL. The Hella/L1 adapter exists (:33,:40,:72), but capability is not active default routing. Thus scalar blocking L1 nMSHRs=0 is not a valid claim that all vector accesses are blocking. Scalar and vector locality costs may differ substantially: a scalar L1 hit can become a vector access through the outer coherent hierarchy.
2. **Generic scatter-gather port counts are misleading for this target.** S/rocket/Integration.scala:38 instantiates `new VectorMemUnit` with default `sgSize=None`; S/rocket/Frontend.scala:30 passes `None` to PipelinedFaultCheck. Thus this Rocket target has no specialized SGTCM path, despite generic VectorParams vsgPorts=8. Normal indexed instructions use ordinary address generation. Eight SG ports must not be supplied to the agent as available F2 gather bandwidth.
3. **Contiguous and indexed/strided memory have fundamentally different useful-byte rates.** S/mem/AddrGen.scala:42-72 has fast contiguous segmented/nonsegmented sequencing which advances several elements per request, limited to mLen=128 bits here. Non-unit accesses advance one element per ordinary nonsegmented request. S/mem/TLInterface.scala:39-51 always emits an aligned full-width Get for reads, even when one element is consumed. For SEW32 that is 4 useful bytes per 16-byte request versus up to16 for contiguous, before latency/backpressure. This is an ideal useful-payload comparison, not a measured DRAM traffic ratio: cache/coherence/interconnect transfers can differ. SEW64 gives8 useful bytes/request.
4. **Separate VLSU load/store pipes do not imply simultaneous16B/cycle downstream in each direction.** S/mem/TLInterface.scala:64-72 has reader/writer converge through TLXbar and one width widget. TileLink A requests share the outgoing path. Reads additionally require D responses; stores require acknowledgements. Peak FU width is insufficient to infer an achievable mixed load/store bandwidth.

## Mechanisms that bound performance

### Finite outstanding work, reorder pressure

REF parameter defaults/overrides resolve to four load and four store instruction entries, eight load-request inflight entries, sixteen store-request inflight entries, four load response buffer entries. S/mem/Mem.scala:123,130 instantiate these structures. Instruction capacity and request capacity are different quantities: a large LMUL instruction can consume many request tags.

S/mem/LoadOrderBuffer.scala:42-62 explicitly distinguishes eight request slots from four response buffers. :75-83 sets must_replay when responses arrive while buffers full; :95-106 emits load replay. :62 stops allocating fresh tags while any replay is pending. S/mem/Mem.scala:294-302 gives replay priority over new loads except suppresses replay while a store request is valid. These are ordinary load-response replays, separate from the scalar-pipeline replay correctness investigation. Capacity and out-of-order response behavior can limit memory-level parallelism even if arithmetic has spare bandwidth.

### TLB/checker work and page boundaries

S/rocket/Frontend.scala:30-56 instantiates both pipelined and iterative checkers and multiplexes them onto the scalar DCache TLB interface. A busy iterative checker deasserts execution readiness (:34,:43) and asserts block_all (:48). S/frontend/PipelinedFaultCheck.scala:118-125 selects iterative handling for non-unit accesses, fault-only-first, and relevant cross-page cases; single nonsegmented unit access spanning pages has a special replay-next-page path. :209-212 binds the dispatched operation to translated page and cracks next-page extent. Thus indexing/striding may add frontend checking overhead in addition to one-element memory sequencing. It is incorrect to model gather solely as ordinary vector-load latency plus a constant.

Exact TLB capacity/latency is not independently resolved here; no TLB miss counts were collected. Workload page footprint and page crossing frequency must be measured/derived before identifying TLB as the actual bottleneck.

### Ordering and alias conservatism

S/mem/Mem.scala:165-222 records load/store extents and older dependency masks and checks scalar conflicts; :273-280 blocks younger load address generation on older conflicting vector stores. S/mem/Mem.scala:11-29 defines bounds and overlap, including conservative `bound_all` cases. The memory manual docs/tex/memory.tex:95-109 documents single-page cracked operations and page-conservative indexed access bounds. This can serialize apparently independent accesses sharing a page. Compiler alias/dependence proofs can permit transformations, but cannot remove hardware conservatism by adjusting a generic load weight.

Scalar/vector frontend block_mem is asserted for relevant vector memory and conflicts at S/rocket/Frontend.scala:48-49. The agent must distinguish backend decoupling from unrestricted scalar/vector memory overlap.

### Alignment and segments

S/mem/AddrGen.scala:32-34,62-67 limits requests by address offset. Unit-stride misalignment generally adds edge beats, not necessarily a steady-state per-element penalty. docs/tex/memory.tex:192-206 describes merger compaction and bypass for continuous misaligned flow. SegmentBuffer.scala has specialized transposition buffers; doubleBufferSegments is true for REF. Unit segmented accesses satisfying AddrGen fast_segmented can use the wide port rather than one independent request per field. Strided/indexed segmented accesses follow field/element sequencing. Do not assume segmented load costs equal N independent gathers; compare actual instruction/access shape.

## Hierarchy and platform evidence limits

Config report config.md establishes scalar32KiB8-way I/D L1 and DCache nMSHRs0. The coherent inclusive L2 is selected by AbstractConfig but local inclusive-cache implementation source is missing, so exact L2 size/ways/banking/latency are not certified here. F2 platform declares FASED FRFCFS DDR3 with4MiB LLC; this simulated-memory LLC is distinct from synthesizable L2. Effective timing parameters must come from preserved runtime configuration, not assume host DDR timing or equate FPGA wall clock with target cycles. No new runtime/worker queries were performed.

## Compiler implications and efficient next evidence

- Establish instruction-specific memory categories: contiguous, misaligned contiguous, strided, indexed, segmented, masked; include element/index width and useful bytes/request.
- Describe active topology explicitly: vector TL bypass of scalar L1; no SGTCM; shared TL request egress; load/store tag and response capacities.
- Before claiming a workload memory bottleneck, extract hot-loop access patterns and trip-count/VL/LMUL distributions plus existing cache/TLB/memory-stall observations if available. Static RTL gives ceilings and hazards, not dynamic attribution.
- MCF pointer chasing can remain scalar-latency limited; vectorizing adjacent fields can sacrifice L1 locality without helping the serial pointer dependency. This is a hypothesis needing hot-loop/codegen evidence.
- NAB dense arithmetic/contiguous accesses may amortize setup; pointer scans may incur checker, sparse useful payload, and scalar-result dependencies. Classify individual loops rather than use one benchmark-wide load penalty.
- Candidate claims should predict both changed instructions and which resource pressure falls. Generic align_load/scatter costs are only approximate controls; accurate context-dependent models may require GCC hook changes beyond table tuning.

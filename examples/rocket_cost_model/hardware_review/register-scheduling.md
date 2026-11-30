# Saturn REFV256D128 register and scheduling audit

Initial hardware-review record. The subsequent [reviewed parameter conclusions](parameters/CONCLUSIONS.md) and [independent verification](parameters/README.md) qualify GCC reachability, counts, allocation effects, and numerical interpretations.

Scope: source inspection only; no runs, rebuilds, or worker changes. Sources below are relative to `examples/rocket_cost_model/.vector-validation/chipyard-f503763b/generators/saturn/`, pinned revision `dfe75de2a8868d51d42c20612821431a9fcf645e`. Configuration provenance is in `config.md`. Conclusions describe this configuration, not every Saturn generator variant. No measured bottleneck attribution is claimed.

## Confirmed organization

REF uses four banks, a Shared arithmetic issue path, two execution sequencers (integer and FP), and chaining enabled. `src/main/scala/common/Parameters.scala:23-36,195-210,344-355` defines these selections. Separate load/store/special issue queues feed their sequencers (`backend/Backend.scala:49-72`). The arithmetic shared queue holds three instructions in this REF profile.

Each bank has three independent data read port classes plus a separate mask read path, and one data write port. This is more precise than saying the whole VRF has three reads. `backend/RegisterAccess.scala:41-54,75-90` explicitly groups requests:

- data port 0: both execute-sequencer rs1 requests, plus special-sequencer source reads;
- data port 1: both execute-sequencer rs2 requests, plus frontend index reads;
- data port 2: both execute-sequencer accumulator/destination reads, plus store-data reads;
- mask port: both execute paths, load, store, special, and frontend masks.

Each port class has a per-bank crossbar/arbiter (`backend/RegisterFile.scala:26-48,134-150`). Requests to different banks in the same class may coexist. Requests to the same bank in that class contend even if a different data port is unused. Three-input FMA can read rs1/rs2/accumulator together; a masked FMA additionally uses the mask port. Consequently a blanket bytes-per-cycle figure would miss structural contention.

## Bank mapping and a concrete example

Element group ID is `(vreg * (VLEN/DLEN)) + group_offset` (`common/Parameters.scala:385-395`); bank is low `log2(banks)` bits (`RegisterFile.scala:37-47`, `common/Bundles.scala:126`). At VLEN256/DLEN128/four banks, each architectural register contains two groups: even-numbered registers occupy banks 0/1 and odd-numbered registers banks 2/3. Thus simultaneous rs1 reads of group 0 of v2 and v4 conflict on bank 0, whereas v2 and v3 select banks 0 and 2. This example concerns independent instructions on different sequencers, not two operands sharing a port within a single instruction. It proves an available structural conflict, not that current workloads experience it or that manual register reassignment would improve performance.

Masks are backed by a duplicated v0 mask array (`RegisterFile.scala:61-75,105-115`). Its port is separately arbitrated. Multiple masked paths still compete for the relevant mask bank; masks do not consume a fourth ordinary data-read port.

## Write ports, advance reservation, and long latency writes

Pipelined operations reserve future bank write slots using per-bank PipeSchedulers (`RegisterFile.scala:154-188`; `common/PipeScheduler.scala:16-32`). Oldest requests have scheduling priority. A sequencer also reserves its own pipeline output slot, avoiding collisions across functional units of differing depth (`backend/ExecuteSequencer.scala:235-268`). An operation can stall before issuing because its future write slot is unavailable despite ready operands and an available functional unit.

Loads and iterative results use arbitrated long-latency writes (`RegisterAccess.scala:59-73`, `RegisterFile.scala:190-200`). Pipelined writes take the physical bank write port first; REF's enabled hiccup buffer can absorb one pending long-latency write per bank (`RegisterFile.scala:58-103`). A buffered pending write also blocks same-group reads (`RegisterFile.scala:63-75`). Thus loads and iterative results are not guaranteed immediate VRF delivery just because the external response arrived.

## Dependencies and chaining

The backend combines age-filtered read/write intents from other issue queues and sequencers, plus in-flight pipeline/iterative writes (`backend/Backend.scala:181-227`). Queue intents are initially architectural-register/group conservative (`backend/IssueQueue.scala:25-42`); active sequencers maintain element-group intent masks. ExecuteSequencer explicitly tests RAW, WAW, and WAR (`ExecuteSequencer.scala:195-210`). These are architectural register hazards, not renamed physical-register dependencies.

With chaining enabled, active intent masks clear as element groups are consumed or produced (`ExecuteSequencer.scala:336-355`). In-flight write hazards remain until results complete, so clearing a sequencing mask does not permit reading an unfinished result. Ordinary register operands are read from the VRF response and connected to functional units (`Backend.scala:281-292`); no generic direct functional-unit-result bypass is present in this route. This agrees with `docs/tex/programming.tex:21-29`: chaining operates through the VRF at DLEN granularity, between distinct sequencers.

An execute sequencer holds one instruction and only accepts its successor when empty or issuing its current final operation (`ExecuteSequencer.scala:35-42,84-88`). Multiple dependent arithmetic instructions using the same sequencer cannot overlap their sequencing merely because chaining exists. They can still have older issued operations in the functional-unit pipeline, and residual RAW latency can stall the next instruction. The int and FP sequencers can overlap subject to port/dependency/queue conditions.

## Head-of-line blocking

IssueQueue is a FIFO, not an associative ready-instruction picker (`IssueQueue.scala:20-23`). Shared issue sends only its head to a matching ready sequencer (`Backend.scala:246-255`). If that head needs a busy integer sequencer, a younger FP instruction cannot bypass it even when FP is idle. Conversely, source-order interleaving may expose overlap. Integer multiply belongs to the FP sequencing group in Shared, so conceptual integer-vs-FP categories alone do not identify resource balance (`Parameters.scala:195-210`).

The VDQ is also ordered. Dispatch readiness requires all queues needed by its head to accept; fullness blocks later independent instructions (`Backend.scala:167-168,239-244`). Indexed/permute/reduction instructions can require multiple paths, magnifying coupling. Thus a three-entry arithmetic queue can ultimately backpressure unrelated younger vector instructions and the scalar frontend, rather than representing an isolated local stall.

## LMUL and compiler implications

For normal full-length DLEN-wide operations, base chime length is two groups at LMUL1 and grows with LMUL. Longer groups can amortize scalar launch overhead and hide FU latency, but larger LMUL consumes more architectural registers, expands hazard footprints, reduces independent live values, and can cause spills. The manual's preference for large LMUL is explicitly conditional on avoiding spilling (`programming.tex:10-17,62-69`). It is not a guarantee across short/tail VL, reductions, irregular accesses, or different instruction mixes.

Proposals should inspect actual SEW/LMUL/VL behavior, live vector groups, spill/reload instructions, masks, accumulator dependencies, and instruction order by sequencer. Hardware-informed changes can target LMUL choice, reduction strategy, register pressure, and scheduling. A handful of vector profitability weights cannot directly encode per-bank port conflicts or FIFO ordering; some hypotheses require compiler scheduling/target hooks beyond the currently allowed cost-table fields.

## Suggested falsifiable workload investigations

1. For a short FP dependency chain, check whether LMUL1 provides only two operations per instruction against four-stage FMA latency; compare independent accumulators or larger LMUL only after confirming the generated sequence and spills. Any throughput improvement remains a hypothesis pending timing.
2. For mixed arithmetic, annotate each emitted vector instruction with actual int/fp sequencing path and identify runs that could block the Shared FIFO. Do not assume int multiply uses the int path.
3. For load-FMA-store loops, derive per-bank read/write demands over element groups. Check conflicts among accumulator reads and store reads and among load/pipeline writes; avoid attributing all stalls to memory bandwidth.
4. For masked loops, inspect v0 producer/consumer dependencies and simultaneous mask demands across paths.
5. Fingerprint relevant function code: reject repeated hardware tests when a changed weight produces the same relevant code and workload/platform conditions are unchanged.

Measurements or a matching RTL trace are required to determine which of these mechanisms dominates MCF/NAB. Source structure alone cannot produce a reliable exact loop cycle count.

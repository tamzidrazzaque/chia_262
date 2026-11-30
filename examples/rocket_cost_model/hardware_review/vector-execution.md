# Exact-target Saturn vector execution audit

Initial hardware-review record. The subsequent [reviewed parameter conclusions](parameters/CONCLUSIONS.md) and [independent verification](parameters/README.md) qualify GCC reachability, counts, allocation effects, and numerical interpretations.

Reviewed 2026-11-29. Read-only source audit; no builds, hardware operations, or experiment changes.

Source root S = `<chipyard-source>/generators/saturn`.
`git rev-parse HEAD` verified `dfe75de2a8868d51d42c20612821431a9fcf645e`, matching the accepted F2 source manifest. References below are relative to S. This establishes the pinned source behavior, not independent recovery of the original FPGA builder's generated netlist.

## Configuration and execution resources

`chipyard/SaturnConfigs.scala:33-37` selects `WithRocketVectorUnit(256,128,VectorParams.refParams)`, 128-bit system bus and one Huge Rocket. `common/Parameters.scala:23-35` resolves ref parameters: shared execution issue structure, 3-entry execution issue queue, 4 VRF banks, segmented integer multiply, independent SIMD FP FMA (not scalar-shared), segmented FP FMA. Default `useIterativeIMul=false`, `useElementwiseFP64=false`, FMA and integer MAC depth both 4, chaining enabled (`Parameters.scala:333-348`).

Crucial resource mapping (`Parameters.scala:195-208`): Shared has ONE `fp_int` issue path/queue, feeding TWO execution sequencers: `int` and `fp`. Integer ALU/shift/bitwise/mask/bitmanip/divide/permute are on `int`; floating point FMA, add/multiply, comparison, conversion, divide/sqrt AND integer multiply/MAC are on `fp`. The names are misleading if represented only as 'integer' versus 'floating point'. Integer multiply and floating point therefore contend for the same sequencer even though their physical FUs differ.

The two sequencers may overlap, but a busy head instruction targeting either sequencer can block later instructions targeting the other because the queue is shared/in-order. Pinned documentation explicitly confirms this, `docs/tex/programming.tex:32-43`. Single sequencers are in-order and only chain between sequencers (`programming.tex:19-29`). This is not equivalent to a fully out-of-order arithmetic instruction scheduler or independent queues per FU.

## Pipeline classes and opcode maps

These are internal FU pipeline depths, NOT full scalar-dispatch-to-result instruction latencies. Throughput limits below assume issue operands and output resources are available.

| Class | Mapping / depth | Source |
|---|---|---|
| integer add/sub/min/max/compare, widening family | common/base variants 1; saturating variants 2 | `src/main/scala/exu/int/IntegerPipe.scala:176-210` |
| shifts/narrowing shift family | 2 | `exu/int/ShiftPipe.scala:192` |
| bitwise | 1 | `exu/int/BitwisePipe.scala:12-19` |
| vector bitmanip | 2 | `exu/int/BitmanipPipe.scala:12-17` |
| mask/special scalar transfers/count/first | 2 selected by integerALUs factory | `common/Parameters.scala:138-143`, `exu/MaskUnit.scala:14` |
| permute/slide/compress family | pipeline depth 1, but gather/source supply can serialize | `exu/PermuteUnit.scala:12-19`, `backend/ExecuteSequencer.scala:251-269` |
| integer MUL/MULH/MACC/widening multiply | 4, segmented SIMD implementation | `exu/int/SegmentedMultiplyPipe.scala:12-39`, `common/Parameters.scala:30,339` |
| FP add/sub/mul/FMA/widening arithmetic/reduction | all mapped through same FMA factory, 4 | `exu/fp/FPFMAPipe.scala:337-373`, `common/Parameters.scala:338` |
| FP min/max/compare family | 2 | `exu/fp/FPComp.scala:12-27` |
| FP conversions | 3; width conversion needs operation-specific analysis | `exu/fp/FPConv.scala:12-18,246-265` |
| vector int DIV/REM | elementwise iterative 64-bit MulDiv, variable operation latency | `exu/int/IntegerDivide.scala:30-47,75-85` |
| vector FP DIV/SQRT/reciprocal approximation/classify | elementwise iterative dispatch; divide/sqrt uses HardFloat small divsqrt | `exu/fp/FPDiv.scala:230-251,274-305,335-340` |

All FP add/mul/FMA share one FMA execution implementation: cannot assume separate add and multiply pipelines from their ISA mnemonics. Integer MUL is pipelined SIMD here; vector integer DIV is not. Similarly, vector FP DIV does not inherit FMA throughput just because both operate on vector registers. Its factory marks all covered opcodes elementwise, `FPDiv.scala:238`; `io.stall := valid` at line 339 prevents accepting a new operation while active. Exact cycle costs must trace/measure HardFloat and write arbitration; do not invent a single SIMD div latency.

## Width, VL, LMUL and reductions

Datapath dLen=128 means 16/8/4/2 active integer elements per element group for SEW8/16/32/64. FMA builds `dLenB/8=2` segmented 64-bit blocks (`FPFMAPipe.scala:386-398`); with elementwiseFP64=false both support FP64. Thus SIMD capability is 2 FP64, 4 FP32 (and supported FP16 forms) per 128-bit micro-op, subject to issue/memory dependencies. `io.stall=false` in SIMD FMA line 373 and integer multiply line 39 permit a new group each cycle internally. This is an upper-bound resource capability, not observed sustained workload throughput.

For ordinary same-width non-elementwise arithmetic, optimistic group count is `ceil(VL*SEW/128)`. At full LMUL1 with VLEN256, occupancy is two groups. Full LMUL2/4/8 gives 4/8/16 groups. This formula excludes widening/narrowing (increment based on largest EEW), elementwise operations, mask-only operation handling and reductions. `backend/ExecuteSequencer.scala:121-129,160` selects maximum operand/result EEW for progress, so widening can increase sequencing occupancy relative to a naive input-width count.

LMUL increases occupancy and amortizes scalar/frontend work, but does not widen hardware. Larger LMUL consumes register groups, may spill, and may harm short-trip loops/tails. Fractional LMUL or VL below one group can leave SIMD slots idle. Pinned programming guide recommends largest useful LMUL subject to spills (`programming.tex:10-17,62-69`), not universally LMUL8.

A two-group LMUL1 FMA followed by a dependent same-sequencer FMA cannot hide a 4-stage producer pipeline automatically. Independent arithmetic or longer useful occupancy can help. Chaining works at group granularity through the VRF, explicitly no direct FU bypass (`programming.tex:21-25`). Source source/destination group hazard masks clear as sequencing advances (`ExecuteSequencer.scala:336-355`); pipeline hazards remain tracked separately (`exu/ExecutionUnit.scala:148-152`). Both pieces must be understood before predicting exact chain latency.

Reductions are a distinct performance class: sequencing waits for `io.acc_valid` (`ExecuteSequencer.scala:269`), explicitly folds accumulator groups (`:67-86,363-365`); backend routes fold operands (`backend/Backend.scala:318-339`) and only one accumulator write is allowed (`:494-498`). Documentation acknowledges insufficient accumulator registers to maintain full utilization for elementwise reductions and recommends elementwise partial work followed by tail reduction (`programming.tex:80-84`). Such rewrites require floating point legality checks; cost tuning alone may not express them.

## Structural stalls and likely limiting factors

`ExecuteSequencer.scala:259-269` explicitly gates micro-op issue on RAW/WAW/WAR group hazards, operand/mask VRF read readiness, slide/gather data readiness, FU pipeline slot availability, VRF future write availability, and accumulator readiness. Thus 'FMA latency 4' is only one component of actual instruction cost.

`exu/ExecutionUnit.scala:74-79` selects exactly one FU per sequencer issue. Shared pipelined outputs require no simultaneous write collision (`:126-139`); iterative results lose arbitration whenever pipelined output writes (`:162-180`). Mixed pipeline depths can require bubbles to avoid output collision; the sequencer uses `PipeScheduler` (`ExecuteSequencer.scala:235-243`). Code order and resource assignment matter even where mathematical operations are independent.

Most useful hypotheses to check in actual generated hot loops:

1. Short-chime FMA chains or many scalar vector-configuration/bookkeeping instructions limit useful FP throughput; evaluate LMUL/independent accumulation with spill and trip-count evidence.
2. FP divide/sqrt or integer divide loops are serialized per element: generic 'fp_stmt/int_stmt' costs cannot distinguish this well.
3. Integer MUL-heavy code and FP-heavy code share the FP sequencer; a two-resource resource map must reflect that.
4. Shared issue queue head-of-line blocking prevents reaching otherwise idle sequencer resources; inspect mixed instruction scheduling.
5. Reduction accumulator recurrence and final folding dominate; count actual dynamic reductions rather than static RVV instruction totals.
6. Gather/slide, VRF or output scheduling stalls defeat nominal one-group-per-cycle capability.

None is established as the current NAB/MCF bottleneck without workload hot-region evidence, dynamic counts and/or controlled timing. High static RVV count alone establishes none of them.

## Implications for new agent representation

Represent execution resources as a graph with instruction-to-FU AND instruction-to-sequencer AND sequencer-to-queue mapping. Store FU pipeline depth separately from issue interval, architectural instruction occupancy, dependency availability and measured end-to-end cost. Include the VL/SEW/LMUL/EEW-dependent group-progress rules, scalar result synchronization, accumulator resources and write-port scheduling constraints. Agent proposals should name the changed compiler decision, which resource demand changes, expected affected hot region, and what assembly/timing observation falsifies the mechanism.

The bounded current GCC table cannot independently express all these opcode-specific costs or queue/schedule constraints. Hardware insight may identify necessary compiler-hook changes or schedule/LMUL choices outside the present 28-weight search; do not pretend a calibrated alignment cost represents divider latency.

## Unresolved

No dynamic bottleneck attribution, exact effective chain latency measurement, whole-system memory limit, sustained operations/cycle measurement, or full frontend startup timing was performed here. Other audits cover register allocation/banking, scalar frontend and memory in more detail. This audit gives implementation evidence and testable hypotheses rather than a calibrated performance simulator.

# Rocket scalar pipeline and Saturn integration audit

Initial hardware-review record. The subsequent [reviewed parameter conclusions](parameters/CONCLUSIONS.md) and [independent verification](parameters/README.md) qualify GCC reachability, counts, allocation effects, and numerical interpretations.

Read-only audit, 2026-11-29. No builds or worker actions.

## Source identity

Source root: `<chipyard-source>/generators/`.
Rocket checkout HEAD is `55bcad0f59436de98ea510334121de8546b9e9d7`, exactly the manifest pin. Rocket `git status --short` was empty. Saturn pin is `dfe75de2a8868d51d42c20612821431a9fcf645e` (other reviewer verifies cleanliness). Parent Chipyard checkout is the catalog publication revision; config reviewer checks parent/accepted wrapper equivalence. References below are relative to source root, with line numbers from these pinned files. These are source-derived mechanisms; they do not prove a given SPEC hot loop is bottlenecked by them.

## Confirmed target-derived scalar properties

1. **One decoded/retired instruction per cycle, shared scalar/vector feed.** `rocket-chip/src/main/scala/rocket/RocketCore.scala:65-70` defines compressed fetch parcels but `decodeWidth=1`, `retireWidth=1`; line 324 explicitly requires this. SIMD element throughput does not increase vector instruction frontend issue width. Short-vector workloads can be instruction/setup limited even when execution resources are free.
2. **The selected base is Huge Rocket with iterative, early-out scalar MulDiv.** `saturn/chipyard/SaturnConfigs.scala:33-37` selects WithNHugeCores. `rocket-chip/.../rocket/Configs.scala:23-33` sets mulUnroll=8, mulEarlyOut=true, divEarlyOut=true. `RocketCore.scala:222` enables pipelined multiply only when mulUnroll=xLen, so 8 != 64 means this target uses iterative MulDiv, NOT the optional 2-stage pipelined multiplier (`518-531`). Default divUnroll is 1 (`Multiplier.scala:32-37`). Multiplier FSM accepts only in ready and finishes before accepting next (`Multiplier.scala:161-183`). Latencies are operand/type dependent with early out and half-width behavior (`106-124,150-168`); do not encode one universal scalar MUL/DIV latency or assume one per cycle.
3. **Dependency chains stall decode.** `RocketCore.scala:1007-1040` checks scoreboard RAW/WAW plus EX/MEM/WB hazards. CSR/JALR/load/mul/div/fp/vector results cannot all use simple ALU bypass (`1018,1027`). Plain ALU bypass is at `454-468`. `fastLoadWord=true,fastLoadByte=false` defaults are at `49-50`; this makes byte/halfword load chains less bypass-friendly than word loads. Linked-list traversals still serialize through addresses regardless of vector datapath width. This is relevant to MCF as a hypothesis pending workload hot-loop evidence.
4. **Scalar L1 is configured blocking in Huge base.** `rocket-chip/.../rocket/Configs.scala:34-39` sets nMSHRs=0. Saturn default integration uses L1 (`saturn/.../rocket/Configs.scala:17,33,38,49`) and dLen-wide cache row; shared scalar memory contention needs memory review. This must be checked against top-level overrides before claiming final cache dimensions. Scalar decode explicitly stalls new memory instructions when DCache is blocked (`RocketCore.scala:1051-1069`), although independent nonmemory scalar work can continue.
5. **Control flow cost depends on prediction and dependencies.** Branch targets, actual next PC, and misprediction detection occur in MEM (`RocketCore.scala:620-635`), with predictor updates at `1101-1119`. Avoid claiming an exact fixed branch penalty from stage count: frontend alignment, target availability, cache state, and recovery affect it. Irregular control-heavy loops can limit vector benefits.

## Scalar-vector overlap is conditional, not lockstep

- Scalar may advance while vector backend is busy: `saturn/.../rocket/Integration.scala:59` supplies backend busy, but `RocketCore.scala:1066` uses id_vec_busy for vector CSR accesses, rather than stalling every scalar instruction. Vector launch can structurally replay if EX vector port not ready (`604-608`).
- Vector configuration dependency stalls: `RocketCore.scala:1032-1035,1063` stalls vector instructions behind EX/MEM/WB vconfig updates. Frequent vsetvli or SEW/LMUL changes therefore have frontend dependency cost even though `issueVConfig=false` in `saturn/.../rocket/Configs.scala:39` means vconfig instructions are not themselves issued as backend vector operations.
- Scalar/vector integer results compete for a shared long-latency scalar RF writeback path: `RocketCore.scala:785-815` uses priority Arbiter inputs div, rocc, vec, and gates its output against normal WB. DCache replay may take that path (`817-821`). Reductions and vector-to-scalar operations can pay backend + result arbitration + dependent scalar stall costs. This is more informative than a universal vec_to_scalar constant.
- Vector FP results separately arbitrate with scalar memory FP response (`810`); scalar FPU parameters can also be changed by Saturn when sharing FMA (`saturn/.../rocket/Configs.scala:42-47`). Vector execution reviewer should resolve refParams.useScalarFPFMA before drawing throughput conclusions.

## Fault checking creates substantial access-pattern-specific costs

`SaturnRocketFrontend` (`saturn/src/main/scala/rocket/Frontend.scala:30-81`) connects pipelined/iterative fault check:
- EX accept is blocked when iterative checker busy (`34,43`).
- `block_all = ifc.busy || internal_replay.valid` (`48`).
- `block_mem = active vector memory fault-check || scalar-memory-order conflict` (`49`). Scalar memory instructions therefore cannot always overlap vector memory, even when vector execution is decoupled.
- Vector issue backpressure, pending scalar stores for vector memory, and TLB misses cause WB replay (`frontend/PipelinedFaultCheck.scala:215-227`). Page-crossing unit-stride operations can issue partial work then replay at page boundary (`237-241`).
- Non-unit access, nontrivial page crossing, and fault-only-first operations select iterative path (`PipelinedFaultCheck.scala:114-125`); indexed/strided operations must not inherit unit-stride load cost.

This makes loop order, contiguous access, alignment/page placement, vector length, pending stores, and scalar/vector memory alternation relevant. Broad gather_load or align_load weights cannot describe all these interactions. Validate which path actual assembly/data uses.

## Existing replay/MulDiv defect: what source does and does not prove

Pinned `RocketCore.scala:702-709` computes vec_kill_mem and vec_kill_all and includes both in replay_mem. `div.io.kill` uses only killm_common and prior req.fire; killm_common omits those vector block causes. `ctrl_killm` includes vec_kill_mem but not vec_kill_all. This is an actual asymmetry supporting investigation; it does not alone prove a harmful surviving multiply for every replay. Exact instruction timing and request acceptance matter, and the proposed fix still needs target validation. Source matches mechanism suspected in exchange2 diagnosis; do not blame unrelated NAB boot failures or all performance variation on it. Treat correctness eligibility separately from speed tuning.

## Compiler-facing priorities and falsifiable hypotheses

1. On loops with few active elements, frontend/vsetvli/loop-control overhead may dominate: count vsetvl transitions and body instructions and vary vectorization profitability, compare codegen before F2.
2. On pointer/dependency-heavy regions, indirect loads and scalar critical paths dominate despite static RVV elsewhere: require hot-loop evidence before assigning cycle changes to vector throughput.
3. On reductions or scalar-vector alternation, dependency and result-transfer costs can dominate: inspect scalar consumption distance and writeback pressure; benchmark before setting weights.
4. Strided/indexed vector memory may incur iterative checking/backpressure beyond arithmetic savings: use access-pattern-specific characterization and source path rather than generic memory bandwidth assumptions.
5. Scalar MUL and DIV are expensive alternatives on this target, but operand dependent: GCC scalar-vs-vector comparisons need representative operands and dependency/throughput measurements.

## What the agent should be given

Resolved scalar params; MulDiv timing rule/early-out condition; bypass hazard categories; single instruction feed limit; vconfig hazards; scalar/vector memory ordering and fault-check transition rules; shared scalar result arbitration; source provenance. Each should include trigger conditions, evidence, unknown measurements, and GCC hooks able/unable to express it. A set of widths alone misses most mechanisms above.

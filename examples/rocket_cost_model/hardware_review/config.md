# Exact target configuration audit

Initial hardware-review record. The subsequent [reviewed parameter conclusions](parameters/CONCLUSIONS.md) and [independent verification](parameters/README.md) qualify GCC reachability, counts, allocation effects, and numerical interpretations.

Read-only source inspection; no build or worker operations. Source root `C=<chipyard-source>`.

## Provenance

- `C` HEAD is publication commit f503763b0c702ac3c423e58d8cc9d0975796a8c2. Accepted source manifest is Chipyard 19a07f6b8d4d1db81f5561d9aeceb2cdc43407fe, FireSim b7927ea504c501194eaec3e993c415f2270170f8, Saturn dfe75de2a8868d51d42c20612821431a9fcf645e, Rocket 55bcad0f59436de98ea510334121de8546b9e9d7.
- Local Saturn and Rocket HEADs exactly match these pinned revisions, and their `git status --short` output is empty.
- Outer checkout has many modified/uninitialized submodules; do not treat the whole checkout as a clean, buildable accepted image source. In particular inclusive-cache source is absent (only .git and target directories).
- `git diff 19a07f6 HEAD -- generators/firechip/chip/src/main/scala/TargetConfigs.scala generators/chipyard/src/main/scala/config/AbstractConfig.scala` is empty, so these inspected outer configuration files agree with accepted parent. This does not certify every transitive configuration dependency or original FPGA build artifact.
- Manifest: `<repo>/examples/rocket_cost_model/saturn-firesim-discovery.json`; original FPGA builder archive was not independently recovered, as hardware gate limitation records.

## Configuration composition and static parameters

References below are paths relative to C, with source line numbers.

- `generators/firechip/chip/src/main/scala/TargetConfigs.scala:262-265`: FireSimREFV256D128RocketConfig = default FireSim bridges + FireSim configuration tweaks + chipyard REFV256D128RocketConfig.
- `generators/saturn/chipyard/SaturnConfigs.scala:33-37`: WithRocketVectorUnit(256,128,VectorParams.refParams), 128-bit system bus, WithNHugeCores(1), AbstractConfig.
- `generators/saturn/src/main/scala/rocket/Configs.scala:12-49`: vector VLEN256, ELEN64, vfLen64, half precision enabled; mLen defaults to dLen=128; vMemDataBits128; DCache rowBits128. This config also enables zvbb and uses vector decode generated from supported execution-unit instructions. It does not select the M64 variant.
- `generators/rocket-chip/src/main/scala/rocket/Configs.scala:15-44`: one Huge Rocket, scalar MulDiv mulUnroll8 with multiply/divide early out, Zba/Zbb/Zbs; I/D caches each 64 sets x8 ways. DCache nMSHRs=0. Cache line default64 from subsystem/BankedCoherenceParams.scala:23 implies 32KiB I and32KiB D. Saturn changes DCache rowBits to128; row width is not cache-line size or guaranteed achieved bandwidth.
- `generators/chipyard/src/main/scala/config/AbstractConfig.scala:124-127`: inclusive coherent cache and coherent bus topology; exact inclusive-cache parameters cannot be fully resolved from missing local inclusive-cache sources in this audit. Do not confuse this synthesizable cache with FireSim FASED LLC model.
- `generators/firechip/chip/src/main/scala/TargetConfigs.scala:117-127`: all named system/control/periphery/memory/front buses configured to 1000MHz target frequencies. `:89` sets 16GiB external memory. These are target modeled frequencies, not FPGA wall execution frequency.
- `sims/firesim/sim/midas/src/main/scala/configs/FASEDTargetConfigs.scala:108-117`: selected platform declares FRFCFS DDR3 model with LLC4096KiB,8 ways and functional limits32 reads/32 writes. Exact effective runtime timing must come from preserved runtime configuration; FPGA recipe alone does not establish measured memory latency. FireSim source revision locally should be checked before reusing these lines for exact target assertions.

## REF vector parameters

`generators/saturn/src/main/scala/common/Parameters.scala:23-36` overrides defaults from `:305-359`:

| Property | Effective value |
|---|---:|
| in-order dispatch entries |4|
| load/store instruction queue entries |4/4|
| load/store inflight entries |8/16|
| vector load ROB entries |4|
| load/store/execute/permute issue entries |3/3/3/1|
| scatter-gather ports/inflight/buffers |8/4/3|
| vector age tag bits (`vatSz`) |5|
| VRF banking |4|
| FMA/IMA pipe depth parameter |4/4|
| segmented integer multiply |true|
| segmented FP FMA |true|
| scalar-shared vector FP FMA |false|
| double buffered segments |true|
| chaining,DAE,OOO,scalar/vector address disambiguation |true|
| issue structure |Shared|

These are parameter facts, not proven realized latency or global issue throughput.

`Parameters.scala:195-209` defines Shared as one `fp_int` issue path containing integer and FP sequencers. Integer multiply is included in the FP sequencer alongside FP units when iterative IMul is false (as in REF). Therefore vector integer multiply can interact with FP scheduling resources; compiler model should capture resource sharing rather than equate every integer operation with an ALU add. Detailed scheduler arbitration is other review scope.

## Potential limiting factors to investigate

1. VLEN256 versus DLEN128 means a full LMUL1 vector occupies two 128-bit slices; four64-bit or eight32-bit register elements do not imply all execute in one cycle. Per-op segmented units may further constrain throughput. Expect short-vector setup/dependency overhead to matter.
2. Small dispatch/issue/inflight resources can make instruction count and dependency length more important than peak SIMD arithmetic width. Increasing LMUL or unrolling can lengthen occupancy, not simply improve amortization.
3. Blocking scalar DCache (`nMSHRs=0`) and pointer chasing can dominate scalar-heavy workloads such as MCF; vectorization opportunity must be established from actual hot loops. Saturn also has alternative TL memory paths, so nMSHRs0 alone must not be asserted to serialize all vector traffic.
4. Shared vector issue path and integer multiply placement can constrain mixed operation sequences. Need sequencer/port arbitration and measured characterization before assigning a numeric penalty.
5. Four-bank VRF can be a structural resource limit; banking count alone does not establish per-cycle port throughput or conflicts.
6. Model memory hierarchy and runtime timing separately from core widths. DDR model LLC4MB is not proof all relevant loads hit L2 or that host DRAM is target DRAM.

## Comparison with old feasibility target

`SaturnConfigs.scala:12-15` MINV128D64RocketConfig uses VLEN128,DLEN64,minParams. Current F2 is REF256/128 using refParams: deeper issue queues,4 VRF banks instead of2, segmented integer multiply, separate vector SIMD FP support,Shared rather than Unified issue, and double-buffered segments. The old smoke-generated RTL cannot supply exact F2 resource counts.

## Recommended representation for trial

Resolve configuration into a generated parameter manifest, attach source expression + revision per fact, then build resource/dependency descriptions from implementation. Store widths/capacities separately from measured costs; each cost must include operation,SEW,VL,LMUL,access pattern,dependency regime and evidence. Mark missing inclusive-cache/runtime evidence explicitly. This audit is source reasoning, not a throughput measurement or a complete elaborated netlist extraction.

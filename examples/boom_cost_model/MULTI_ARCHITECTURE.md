# Two architecture-specific GCC/SPEC studies

The November 17 study tests whether architecture facts help an LLM choose GCC
costs, followed by feedback from that architecture's SPEC training inputs.
`architecture_loop.py` runs one registered target on one explicitly assigned FPGA.

| Target | Worker | Decode | ROB | Integer / memory / FP issue | LDQ / STQ | Data MSHRs |
| --- | --- | ---: | ---: | --- | --- | ---: |
| MegaBoomV3Config | chia-f2 | 4 | 128 | 4 / 2 / 2 | 32 / 32 | 8 |
| LargeBoomV3Config | chia-f2-2 | 3 | 96 | 3 / 1 / 1 | 24 / 24 | 4 |

Both use BOOM `5223e44cfeb26f41380057a2eb4d651197475f69`, Chipyard
`19a07f6b8d4d1db81f5561d9aeceb2cdc43407fe`, FireSim
`b7927ea504c501194eaec3e993c415f2270170f8`, and the same FRFCFS16GBQuadRank /
4MB LLC platform. Facts come from the [pinned BOOM configuration source](https://github.com/riscv-boom/riscv-boom/blob/5223e44cfeb26f41380057a2eb4d651197475f69/src/main/scala/v3/common/config-mixins.scala).
The [Chipyard hardware catalog](https://github.com/ucb-bar/chipyard/blob/main/sims/firesim-staging/sample_config_hwdb.yaml)
lists images for both configurations. A newly built matching LargeBOOM software
driver accompanies its existing image. Cloud image availability and provenance,
driver hashes, physical worker identity, idle state and existing network policy
are checked before measurement. No new FPGA bitstream or cloud instance is needed.

## Fixed comparisons

Each study starts with the unchanged installed GCC 13.2 compiler. It evaluates
five profiles: a deterministic source-derived control, one architecture-only LLM
proposal, and three proposals using that target's training results. The first LLM
request is saved before new hardware training results exist. It receives the
architecture descriptor and fixed benchmark names, with no old campaign scores.
Later requests receive only this study's training evidence. Each model request,
response, rationale, expected code change and falsifier is saved.

LLM proposals change only eight cost fields, whose integer values range from 1 to 64.
Operation costs retain their original two-value precision or width pairs.
The source-derived control is labeled separately. The architecture-specific
pooled scheduling description and issue width remain fixed across these profiles.
Generic policies, optimization flags, ISA/ABI, libraries, source revision and
hardware remain fixed. Pooled execution ports and uncalibrated load/divide costs
are compiler approximations; source capacities are not measured occupancy.

The initial qualified subset is SPEC CPU2017 speed GCC (`602.gcc_s`), Leela
(`641.leela_s`) and Exchange2 (`648.exchange2_s`). The objective is the geometric
mean of per-benchmark speedup against this architecture's original compiler.
This subset produces a research estimate, not a full-suite or reportable SPEC score.

Before hardware timing, every compiler passes rebuild checks, QEMU test inputs
and the native SPEC output comparisons. Prepared images and application
executables are fingerprinted. Exact executable duplicates are recorded and
skipped. Timings are kept separately for each physical FPGA and architecture.
For each future run the exact loaded image is verified after setup and before
benchmark execution, and its slot status travels with the result. The controller
checks its shell against the hardware manifest. FireSim can clear the FPGA after
successful execution; a cleared post-run slot is accepted only alongside the
verified pre-run target. A different loaded image or missing identity evidence
still rejects the sample.

Screens use one sample per benchmark. A candidate at least 1% faster on the
geometric mean qualifies for a three-key confirmation against the original.
Repeat zero can reuse its identical validated screening measurement; repeats one
and two require distinct measurement keys. No reused sample is counted as a new
independent measurement. Selection uses the confirmation medians. Reference
inputs are evaluated only after selection and never enter model feedback.
The unchanged compiler is retained if confirmation fails.

The original-baseline comparison includes the fixed source-derived scheduling
model as well as scalar cost changes. Compare the LLM proposals with the
source-derived control to assess their additional benefit; an original-baseline
gain alone cannot attribute that gain to the LLM. Two measured targets do not
establish generalization to an unseen architecture.

## Running and recovering

The private deployment is `/private/workspace/run/dual-boom-20261117`.
Each target directory contains `config.json`, `START.sh`, preparation and campaign
logs, a supervisor state, and the immutable `run/config.json` and architecture
snapshot. `run/progress.json` contains the phase and completed proposal history;
`run/result.json` records selection, confirmation and any reference results.

The supervisor waits for CPU preparation and valid AWS authentication, repeats
preflight and launches one controller. A per-instance filesystem lease prevents
two study controllers from owning the same FPGA. Shared compiler and SPEC build
locks serialize their mutable build directories while the two FPGA studies run
independently. The historical Exchange2 autopilot stays at its existing review
boundary and supplies no labels to these new studies.

Create `dual-boom-20261117/STOP` to stop both studies, or a target's `run/STOP`
to stop one. The current hardware job drains and saves evidence; queued hardware
jobs are not submitted. Preparation already in progress can finish before exit.
Supervisors preserve failures for inspection and do not automatically retry a
failed controller. Inspect the live driver and failure record before resuming.
Compiler source, experiment configuration or architecture changes require a new
run directory. Controller repairs retain separate source/version and test evidence.

For new submissions the controller records exact job archive, driver and runtime
identities before dispatch. The worker writes a private `chia-result.json` next
to completed output files before returning the result through Ray. This records
the physical worker and pre-run image evidence, along with every output hash.
Each registered-architecture submission also has a unique execution ID, so identical inputs in separate
repeat measurements cannot share a recovered result.
The checkpoint reader rejects changed bytes or identities; native SPEC output
validation is still required after recovery. A worker disconnect still stops the
controller for inspection. Completed results can be recovered without executing
the benchmark again when a matching checkpoint is available.

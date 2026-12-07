# Targeted tuning followed by broad SPEC evaluation

The November 17 study produced about 2.5% reference speedup on each BOOM over
GCC, Leela and Exchange2. Most of that gain came from Leela. The next study uses
new application families to test transfer and refine the same eight scalar GCC
cost fields. Its training score is a subset score, even if it exceeds 8%.

## Current targeted batch

The private deployment is `/private/workspace/run/spec-expansion-20261128`.
MegaBOOM and LargeBOOM each own their existing FPGA and use the existing shared
physical-worker leases. The finished November 17 directories stay immutable.

| Training workload | Reason for inclusion | Hypothesis to investigate |
| --- | --- | --- |
| 625.x264_s | Video encoding adds a different application family. | Scalar arithmetic, strength reduction and register pressure may respond to integer and memory costs. Verify changed executed code before claiming a mechanism. |
| 631.deepsjeng_s | Alpha-beta search with bitboards adds a second implementation of search. | Branch and integer-cost choices may transfer beyond Leela, with different sensitivity to the two cores' capacities. |
| 641.leela_s | Retains the workload responsible for most previous gains. | A refinement should preserve its benefit while helping the new applications. |

Each core starts with its previous **train-selected** cost table as a fixed
control. `seed_control` pins the architecture, compiler ID and complete scalar
proposal; preparation must reproduce that exact compiler ID. Old timing labels
and reference results are not imported. The first new model proposal sees
architecture facts and starting costs; subsequent proposals see only this
batch's same-target training evidence. This restart is not a zero-shot study.

There are four profiles per target: the pinned control, one architecture-informed
proposal and two training-feedback proposals. The unchanged GCC remains the
comparator. Every compiler passes test-input QEMU and native output comparisons
before FPGA training. QEMU gets 12 GiB for Deep Sjeng. The model cannot edit
benchmark code, flags, ISA, libraries, hardware or generic compiler policies.
Unchanged executable bytes are deduplicated. Screening uses one measurement
key; a finalist must pass three-key confirmation and the existing 1% threshold.

Reference evaluation is disabled in this discovery batch. Its result freezes a
candidate for the next coverage gate; it does not automatically claim a broad
gain or launch repeated reference searches. Stop if the bounded search has no
useful distinct candidate. MCF remains a broad validation workload because its
reference run is expensive and irregular memory may limit these cost edits.

## Route to the full-suite result

1. Finish targeted training on both cores and freeze one compiler per core.
2. Test both the unchanged compiler and frozen candidate across all ten integer
   workloads, retaining all canonical command cases and native comparisons.
   First resolve OMNeT++'s recorded `SPEC_HYPOT` startup/overload problem. A
   portability correction, such as the diagnosed C++ standard choice, requires
   a new explicit build recipe applied equally to both comparators and a fresh
   correctness check. Do not rewrite the historical baseline or silently drop it.
3. Measure broad integer train transfer, including GCC, Exchange2, MCF,
   Perlbench, Xalancbmk, OMNeT++ and XZ. Report every regression. This gate may
   reject a frozen candidate; it does not expose reference results to proposals.
4. Add the floating-point speed build/runner path. The current parser and
   collateral expose integer suites only, although pinned Speckle contains the
   FP commands. Begin functional qualification with NAB and LBM, then cover all
   ten FP workloads. Check C/Fortran/OpenMP runtime compatibility, output
   tolerances, stack requirements, actual peak memory and storage. The existing
   hardware has 16 GiB target DRAM: nominal SPECspeed requirements fit this, but
   actual workloads must be checked. Preserve canonical reference problem sizes.
5. If FP training drives additional cost changes, use a new finite discovery
   batch and repeat the broad integer gate. Freeze compilers again **before**
   opening the final reference campaign.
6. Run unchanged GCC and the frozen compiler on all 20 speed reference workloads
   on each core. Pair each comparison on its same physical FPGA and fixed
   source/flags/runtime. Start with a complete paired pass to measure cost;
   confirm the final claim with three independent repeat keys per benchmark.
   Reference results remain outside model feedback. A further tuning batch
   after viewing them is a new development study, not untouched validation.

The prior three-workload reference results have already been observed. A frozen
full-suite comparison expands coverage; it does not make those cases newly
unseen or establish generalization to an unseen architecture.

The scope here is CPU2017's ten integer and ten floating-point **speed**
workloads, with one target core/thread. Rate suites are a separate throughput
experiment. Keep integer and FP geometric means separate; also report an
explicitly labeled equal-weight 20-workload research aggregate. Never average
the two architectures into a purported architecture-specific result.

For each benchmark, use the median complete guest time across independent
repeat keys. Aggregate speedup is
`exp(mean(log(original_median / selected_median)))`. Each benchmark gets one
vote, regardless of its number of commands or wall time. Report speedup percent
as `100 * (ratio - 1)` and runtime reduction separately. The 8% target means
ratio 1.08 on the preregistered complete set, not an 8% gain on one chosen case.
Missing, incorrect, unsupported or timed-out workloads make coverage incomplete;
do not remove them and call the remainder a full-suite score. These FPGA
experiments are research comparisons, not official reportable SPEC scores.

## Whole-benchmark XZ accounting

`spec_sw_build_loop --whole-benchmarks` (or optimizer config
`"whole_benchmarks": true`) makes one SPEC2017 intspeed job per benchmark.
XZ runs its complete pinned `run.sh`, with all input commands in order, under
one timer. The complete native comparison file and output checks remain intact.
The existing split-case behavior is preserved by default; the new layout changes
job names and therefore workload/cache identity. This avoids incomplete per-case
comparisons and prevents XZ cases from receiving extra geometric-mean weight.
New candidate and reference correctness qualification is still required.

## Evidence and sources

- [SPEC suite contents and requirements](https://www.spec.org/cpu2017/Docs/system-requirements.html)
- [MCF](https://www.spec.org/cpu2017/Docs/benchmarks/605.mcf_s.html),
  [X264](https://www.spec.org/cpu2017/Docs/benchmarks/625.x264_s.html),
  [Deep Sjeng](https://www.spec.org/cpu2017/Docs/benchmarks/631.deepsjeng_s.html)
- [NAB](https://www.spec.org/cpu2017/Docs/benchmarks/644.nab_s.html),
  [LBM](https://www.spec.org/cpu2017/Docs/benchmarks/619.lbm_s.html)
- Historical local correctness evidence:
  `.setup/artifacts/spec2017/install/functional-summary.json` and
  `omnetpp-diagnosis.json`. Historical nine-benchmark QEMU success is not new
  candidate qualification or FPGA reference performance.

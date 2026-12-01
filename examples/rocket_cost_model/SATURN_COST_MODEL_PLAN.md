# Hardware-aware GCC cost-model plan for the fixed Saturn target

Status: drafted November 29, 2026; plan update December 1, 2026.
The matched compiler controls and a second workload's local structural screen
are complete. CactuBSSN has matched scalar, generic RVV, Saturn-tune-only, and
v4 structural artifacts, all passing official SPEC test validation under QEMU.
The schema-v2 bundles passed manager-side intake and the six planned 2-GiB
guests were constructed and verified. A Cactu role-2 F2 baseline remains live
under its existing 18,000-second watchdog. At the December 1, 05:47 UTC manager
recheck, FireSim still reported it running, but the result directory exposed no
fresh guest-output or cycle-progress artifacts; forward progress and a valid
result are therefore unconfirmed. Do not interrupt that task, and do not make
it a prerequisite for local V5 development. Separate NAB role-2 and V4 runs both completed
correctly on the same worker, input, invocation, and platform, at 33.52 and
33.53 guest seconds respectively. Their FireSim whole-boot totals were
37,599,367,577 and 37,621,419,992 cycles (V4 +0.058651% relative to stock).
The totals include boot and shutdown, so this is exploratory hardware feedback,
not a workload-cycle or speedup result; other NAB attempts failed. Neither
result replaces the planned Cactu role-2/V4 comparison. See
[SATURN_IMPLEMENTATION_STATUS.md](SATURN_IMPLEMENTATION_STATUS.md) for the
artifact-bound evidence and next gate. This is the current implementation plan;
historical procedures and experiment records remain evidence, not instructions
to restart old campaigns.

## Objective and first milestone

Develop and evaluate an agent-assisted, microarchitecture-informed GCC cost
model for the **existing accepted FireSimREFV256D128RocketConfig image**.
The first milestone is one complete, explainable experiment:

> Trace a real compiler decision, implement one reviewed hardware-grounded
> costing change, verify its predicted generated-code effect, validate program
> correctness, and evaluate repeatable performance on the unchanged Saturn image.

The model can change its representation as well as numerical weights. The
initial experiment addresses one mechanism. Expanding compiler policies and
building a general optimization framework are later milestones.

## Fixed target and scope

| Property | Fixed value or authority |
|---|---|
| Hardware | One Rocket core with Saturn, VLEN256, DLEN128 |
| FireSim configuration | `FireSimREFV256D128RocketConfig` |
| Accepted image | AGFI `agfi-012e92467d7d2149a` |
| Driver and guest platform | Accepted matching driver, boot binary and platform configuration in the hardware/lane manifests |
| Compiler source | GCC `1b306039ac49f8ad91ca71d3de3150a3c9fa792a` |
| Initial application treatment | Unchanged licensed SPEC source and matched official input |
| Performance backend | The accepted Saturn target on F2; QEMU checks correctness |

Use the [hardware gate](saturn-hardware-gate.json),
[source manifest](saturn-firesim-discovery.json), and existing private platform
lock as identities. Keep image, driver, Linux/boot environment, modeled memory
settings, and workload invocation fixed within a comparison. A different worker
requires the same target and recorded provenance, with its own paired controls.

Hardware configuration exploration, RTL fixes, new FPGA images, handwritten
SPEC source optimization (roles 4–5), and arbitrary compiler-pass generation
are outside this milestone. Guest payload construction still uses the existing
admitted workload lane. This plan does not require rebuilding the platform.

## Evidence we will use

The [28-parameter analyses and three independent reviews](hardware_review/parameters/README.md)
and [reviewed conclusions](hardware_review/parameters/CONCLUSIONS.md) establish
specific mechanisms and GCC consumers. They do not establish calibrated costs
or the dynamic bottleneck of an application.

Historical MCF/NAB records are useful for artifacts and code-generation leads.
Their screened percentages are not hardware calibration or confirmed winners.
The earlier MCF nominal best did not reproduce in a later recorded pair;
identical cycle counts do not establish identical code. Do not treat an old
pair count, a timeout without artifact binding, or static RVV count as proof.
Any BOOM result used in a paper needs its exact branch, commit, workload/input,
metric, and confirmation evidence. Reuse its methodology after inspecting the
implementation; do not transfer its numerical costs or claimed speedups.

## Phase 0: establish a usable controlled comparison

Reuse existing infrastructure and receipts. Inventory the accepted platform,
stock compiler, binutils/sysroot, source/input hashes, invocation, correctness
oracle and representative private artifacts. Inspect actual live process/task
handles before changing a worker or controller. Record capacity and execution
ownership; use available storage rather than modifying frozen artifacts.
Use official SPEC validation, including benchmark tolerances where required.
Exact hashes are suitable only for outputs with an established bitwise oracle;
matching token structure or a zero exit status alone is insufficient.

Build a no-op stock compiler through the same environment that will build the
structural candidate. Compare its generated application code with the frozen
stock compiler. Save raw ELF hashes, executable-section/layout evidence and
normalized function differences. Normalization may omit declared metadata; it
must not conceal instruction, alignment, address/layout or relocation changes.
An unexplained difference blocks attribution to a later structural patch.
If a matched rebuilt-stock control is necessary, declare a new baseline epoch
and report the relationship to the old baseline.

Check the existing correctness, timing, clean-exit, worker-locking and collection
path using admitted stock artifacts. Start with two fresh stock/control pairs
to expose obvious variation and timing-resolution issues; this is a readiness
check, not a precision estimate. Recover stale state through existing receipts
and recovery tools. Keep infrastructure failures separate from compiler results.

**Deliverable:** a baseline/platform record and an executable path for fresh
paired comparisons. Do not require an exhaustive historical-results audit or
an entirely new manager framework before proceeding.

## Phase 1: make one real compiler decision observable

Select a small number of existing stock/candidate artifacts, rather than every
historical pair. Capture vectorizer remarks and detailed cost records, relevant
assembly, and function fingerprints. First check whether diagnostic collection
changes the executable; if it does, keep diagnostic and measured builds
separate and establish their correspondence.

Identify at least one real region that reaches a proposed mechanism. Record
its operation/access class, effective widths, LMUL, copies, expected VL and
tail behavior, cost category/count/region, GCC decision and selected lowering.
Measure or establish runtime importance where possible; otherwise label it
unknown. A static code change alone is not evidence of performance importance.

MCF and NAB are available starting points, not assumptions about the mechanism.
If neither exercises it, inspect another compatible SPEC workload and admit
its scalar/vector correctness and baseline using the existing process. Do not
choose a program merely because it contains many static RVV instructions.
Exchange2 remains correctness-restricted and is excluded from current
performance claims. Any other previously screened workload needs its own
artifact and hardware validation.

Each experiment record must bind:

```text
target/platform identity; compiler source/build and patch hashes
model structure/version and calibration parameters
source/input/invocation and baseline/candidate ELF hashes
region identity and runtime-importance evidence or uncertainty
hardware mechanism and original-source citations
GCC consumer, cost kind/count/location, and relevant width estimates
predicted compiler decision and expected code change
observed decision, code/layout fingerprints and predicted-change verdict
correctness, paired run identities, timing scope and failures
performance result, uncertainty, alternative explanations and next hypothesis
```

Exact duplicate ELFs need no redundant hardware run under unchanged conditions,
apart from predeclared control, repeatability and confirmation measurements.
A changed ELF with an unchanged predicted region fails that hypothesis check;
inspect other changes before classifying it as a whole-program duplicate or
dispatching it under a revised, recorded hypothesis.

**Deliverable:** one artifact-bound compiler-to-hardware hypothesis and reusable
diagnostic records. Relevant source and raw assembly remain private.

## Phase 2: support reviewed structural compiler patches

Extend the compiler build path beyond the current `BASE_COSTS` integer edits.
Reuse its pinning and immutable snapshots. Accept versioned, reviewed multi-file
patches with an explicit model identity and allowlisted source files.

Each build uses verified pristine sources in an isolated tree or equivalently
protected immutable copy. Parallel candidates must not mutate shared sources.
Record patch content/hash, affected-file before/after hashes, build environment,
recipe, flags, toolchain/sysroot and frontend identities. A failed build must
not contaminate its successor. Reusing an existing artifact requires matching
the complete treatment identity, not only a candidate label.

Prefer RISC-V backend hooks. A Saturn-specific selector must keep ordinary
Rocket tuning unchanged. Preserve ISA legality and known correctness gates.
Changes to the generic vectorizer require a separately reviewed justification
and checks that unrelated targets retain their behavior.

**Deliverable:** reproducible no-op and structural builds, focused tests of
patch isolation/model accounting, and evidence that only the declared target
path activates the model. Implement this using existing CHIA preparation and
artifact machinery rather than a second build/dispatch framework.

## Phase 3: choose and implement one structural model

Choose from the following source-grounded hypotheses after Phase 1 establishes
a real exercised path. Width/group normalization is a prerequisite whenever
another rule depends on expected vector width; do not change one side alone.

| Model | Implementation and evidence requirements |
|---|---|
| Consistent expected width and group demand | A Saturn-specific LIKELY VLEN256 estimate, paired with appropriate DLEN128 operation demand. Preserve ISA minimum, scalable legal modes and semantic MIN/MAX. Trace broader estimate-hook consumers and scalar/vector VF consistency. |
| Dedicated indexed/strided memory | Distinguish actual scalar memory from native RVV IFN lane surrogates, including strided IFNs. Preserve scalar-cost context, copies and counts; replace the surrogate rather than adding a full vector charge per counted lane. Model vector TL routing separately from scalar L1. |
| Operation-class costing | Distinguish relevant opcode/lowering families and assigned resources. Group-streaming arithmetic differs from elementwise division, gather/compress and reduction recurrence. Pipeline depth is not initiation interval or statement cost. |
| Segments, materialization and reductions | Later extensions unless selected by clear evidence: a shared NF/EEW/VL/load-store rule, actual SLP/conventional counts, real versus absorbed broadcasts, and extraction versus whole ordered reductions. |

For ordinary positive-length, same-width group-streaming operations, a starting
resource-demand bound is `ceil(VL * EEW_bits / 128)`. Widening, masks,
elementwise operations, reductions and tails need their actual progress rules.
For a legal contiguous positive byte span, a first request bound is
`ceil((offset_in_16_byte_beat + bytes) / 16)`; zero bytes mean zero requests.
Ordinary unmasked nonsegmented indexed operations request one element at a
time. These bounds are not total instruction latency or DRAM transaction counts.

Use a common cost scale. Account for shared-resource demand and critical paths;
do not sum all independently overlapping latencies. Segment startup/drain and
finite buffering cannot be inferred from asymptotic stage bounds. Keep
uncertain coefficients and assumptions explicit. Defaults retained as controls
are not calibrated hardware conclusions.

Review the patch and cost arithmetic before application measurement. Match cost
traces to generated code and check that the predicted decision actually changes.
If it does not, record the failed prediction and revise the model; do not spend
F2 time to validate a mechanism that the compiler did not exercise.

**Deliverable:** one compilable model with a falsifiable, observed code-generation
effect and passed local correctness. A second independent model and their
combination are subsequent ablations, not required simultaneously for the pilot.

## Parallel track 1: four-way compiler accounting comparison

Keep the compiler experiment isolated from the hardware characterization. Build
and compare stock, frozen V4, width-only, and combined V5 from the same pinned
GCC baseline and build environment. Preserve V4 as the earlier experiment;
width-only isolates the estimated-width change, and V5 combines that width
change with FP execution-group costing.

| Variant | Estimated vector width used for vectorizer costing | FP execution-group costing |
|---|---:|---|
| Stock | 128 bits | No |
| V4 | 128 bits | Yes, group factor based on 256 bits |
| Width-only | 256 bits | No |
| V5 | 256 bits | Yes, group factor based on 256 bits |

The width-only and combined V5 hooks are broader than statement accounting:
the likely-width estimate also reaches data-reference peeling, spill/LMUL,
VLS unrolling, runtime profitability/guards, prologue/epilogue probabilities,
and main/epilogue loop-selection heuristics. Report these variants as
**estimated-width vectorizer policy changes** and explicitly state which of
those paths changed in the workload. The local NAB comparison is
recorded in [SATURN_V5_LOCAL_COMPARISON.md](SATURN_V5_LOCAL_COMPARISON.md).
V5 currently changes cost thresholds but is ELF-identical to width-only on
NAB, so do not schedule a redundant V5 hardware run.
The pinned-source audit of the next indexed/strided memory hypothesis is in
[SATURN_VECTOR_MEMORY_COST_AUDIT.md](SATURN_VECTOR_MEMORY_COST_AUDIT.md). It
identifies a real native-IFN cost path, but static reach does not establish
dynamic workload importance; do not assign a numeric cost until this path is
traced and then evaluated against measured cycles.

For each variant, trace the affected NAB loops through actual mode and
polynomial coefficients, estimated VF and lane count, operation counts,
statement costs, profitability thresholds, vectorization decision, and emitted
assembly. Compare scalar/vector instructions, `vsetvli` SEW/LMUL/VL, loop
structure, unrolling, spills, reductions, and correctness.

Use the already-validated Saturn-tune-only build as an attribution control in
addition to the four named variants. Its private receipt records that its NAB
ELF is byte-identical to stock role 2, while its tune selector matches V4,
width-only, and V5. Therefore compare tune-only-to-V4 to isolate the original
FP group rule, tune-only-to-width-only to isolate the width estimate,
and width-only-to-V5 to isolate the added FP group rule. Keep stock role 2 as
the user-facing baseline and verify the tune-only identity again for this
experiment's source/build artifacts. Do not select a hardware candidate based
on a cost trace alone: establish the predicted code change and pass correctness
first.

## Parallel track 2: targeted FP characterization

The first structural experiment does not wait for a comprehensive
characterization suite. In parallel with the local compiler comparison, use a
small hand-written scalar/RVV FP suite to test assumptions behind the V4/V5
arithmetic rule. It characterizes this fixed hardware; it does not replace SPEC
correctness/performance evaluation and its results are not automatically GCC
cost units.

Start with scalar FP64 and RVV FP64 add, multiply, and FMA. Sweep vector active
VL 1–4 at LMUL1. For each operation, separate a dependency chain (latency)
from four independent destinations (throughput), with comparable scalar
references. Inspect disassembly to confirm the intended instructions and
`vsetvli` SEW/LMUL/VL configurations. Use one guest invocation, warmup, seven
repeated measurements, and a same-boot empty-loop control for every case. Make
result stores depend on all accumulators and fence before the ending `rdcycle`,
so the measurement boundary includes completion rather than stopping after an
issued operation. Record raw cycles, control cycles, control-subtracted values,
trip counts, output checks, and within-boot variability. Validate counter
access and harness overhead before interpreting any rate. QEMU can establish
functional correctness for this suite, but its `rdcycle` output is not target
timing. Preserve raw target output privately and summarize the measurement
scope and variability.

The summarized result should report, for each operation, SEW, vector VL (or
scalar reference), and dependence class: predicted DLEN128 groups, median
control-adjusted dependent cycles per operation (latency estimate), median
control-adjusted cycles per operation for four independent chains (throughput
estimate), repeat variability, and the raw-cycle range. Keep all per-repeat
rows and raw guest output privately. The expected ordinary FP group bound is a
prediction, not a measurement; actual results may show overlap, startup, or
other effects that make the bound inadequate. State these limits when using
the measurements to calibrate a GCC decision.

Develop and locally validate this suite while the current Cactu task keeps its
existing budget. Do not dispatch it to the leased worker or interrupt Cactu.
Run the batch on the accepted Saturn image only after an idle matching worker
passes fresh preflight; if no worker becomes available, leave the hardware
characterization queued without blocking V5.

Treat active-VL costing as a distinct later hypothesis. V5 first compares
consistent VLEN256 capacity-based estimates against V4 and a width-only control;
it must not add an active-VL multiplier. If the assembly/cost trace shows that
the full-capacity assumption is material, use the microbench data to design a
separate active-VL ablation rather than folding it into V5.

For application importance, investigate lightweight profiling of NAB and
Cactu using existing supported counters/tools. Keep profile builds separate
from measured builds if instrumentation changes code. If function-level target
cycles cannot be collected without altering the workload or platform, report
hotness as unknown; static assembly counts and whole-workload cycles are not a
function profile.

Where useful, characterize dependent and independent work separately, warm up
appropriately, validate outputs, and amortize timing overhead. Batch small
admitted tests in one guest when the existing lane supports it. Preserve the
image, driver and Linux environment. Characterization explains hardware; it does
not rank SPEC candidates or replace full-program correctness/performance.

Use target cycles when available and validated. A guest-clock fallback requires
evidence of simulated target-time semantics and sufficient resolution. QEMU time
and host setup/emulation time are not target performance measurements.

## Phase 4: perform the first controlled target experiment

All compiler variants use unchanged source/input and the same accepted target:

| Variant | Purpose |
|---|---|
| Stock scalar, role 1 | Application-level context; freeze its build identity. |
| Stock RVV, role 2 | Primary compiler control; freeze build identity but collect fresh paired timing controls. |
| Matched no-op rebuild | Detect build-path/environment confounding; not an optimization result. |
| One structural model, role 3 | Test the selected mechanism. |
| Isolated model ablations | Attribute effects when multiple model components are introduced. |

For the first hardware feedback, one successful stock role-2 run and one
successful model role-3 run with the same workload, inputs, invocation, target,
and cycle-measurement wrapper are sufficient. Sample IDs are bookkeeping and
need not match; preserve failed attempts separately and exclude them from the
comparison. This is an exploratory result, not statistical confirmation or a
final improvement claim. If that result is worth pursuing, predeclare the
additional run count, order, exclusions, practical-effect criterion, and
uncertainty method before collecting more measurements. Do not spend repeated
F2 runs to confirm an effect smaller than the measurement noise.

Use the existing user-mode `rdcycle` counter around the unchanged workload
invocation as the primary metric, with an identical wrapper and output
validation for both variants. Record guest elapsed seconds as a secondary
sanity field and whole-boot cycles as infrastructure evidence. The counter
wrapper's scope includes process launch/wait and small OS overhead; report that
scope explicitly. If only whole-boot cycles are available, label them as such
and do not describe them as application-cycle changes.

Reuse the existing worker lease, fresh preflight, image admission, health,
retry and collection mechanisms. Pre-workload infrastructure failures can use
the existing bounded retry policy with fresh attempt identities. Preserve every
attempt. Program crashes, wrong outputs and timeouts are not samples to rerun
until one passes; investigate or reject the candidate. Never use a retry to
overwrite a failed result or silently change a frozen component.

**Deliverable:** predicted-versus-observed code evidence, correctness and repeated
paired target results for one mechanism. Improvement, no effect and regression
are reportable outcomes; only supported improvements are claimed as wins.

## Phase 5: connect the agent loop to the validated representation

Use two iteration rates:

- **Structural iteration:** agents inspect the reusable hardware/GCC knowledge
  base and relevant workload evidence, propose one modeling hypothesis, and
  implement a reviewed versioned patch. Independent review checks semantics,
  counts, units, legality, predicted changes and regression scope.
- **Calibration iteration:** within a fixed validated model, a bounded proposer
  chooses its declared numeric coefficients. Existing CHIA tasks build, inspect,
  validate, deduplicate and measure; structured feedback drives the next proposal.

Do not repeat the 28-agent investigation for every candidate. Reuse citations
and fetch deeper source context when needed. The bounded measurement-side
proposer does not publish arbitrary GCC patches. Record exact model/provider
identity, request, response, rationale, supplied evidence and selection history;
keep protected workload content out of external prompts.

The first autonomous campaign starts only after one end-to-end controlled
experiment proves the path. At that point preparation can overlap a sequential
leased hardware measurement. Confirmed incumbents, correctness failures,
unchanged code, absent predictions and uncertain results all return as distinct
feedback, not just a scalar score.

## Later evaluation and optional extensions

After the first mechanism is understood, evaluate a second compatible workload
and a held-out input. Use test input for inexpensive screening, training input
for optimization where feasible, and reserve reference input for final checks.
Freeze model selection before held-out evaluation. If resource/correctness
limits prevent this, narrow the reported scope rather than claim generality.

The eventual comparison can include stock scalar, stock RVV, the old numerical
table search, structural model, calibrated structural model, and separately
declared compiler-policy variants. Admit old numerical profiles only with fresh
correctness and comparable measurements; no historical nominal best is assumed.

Use a deterministic calibration search with the same space, evidence access,
build/measurement budget and confirmation protocol to test agent search value.
A better structural model alone does not prove an agent advantage. Claims about
agent model construction additionally need recorded interventions/provenance and
an appropriate development baseline; describe supervised work as supervised.

Broader LMUL, unrolling, scheduling or vectorization-policy changes require
inspection of existing GCC support and separate controls. They follow the
cost-model experiment. RTL modification, new hardware configurations and a
complete cycle-accurate compiler simulator remain outside this plan.

## Immediate work packages and exit criteria

For the first compiler result, do the matched local V5 accounting comparison
first. Develop the initial FP assembly characterization batch in parallel, but
run it only on an idle, freshly admitted matching worker. Use profiling evidence
to rank future mechanisms where available; otherwise keep workload hotness
explicitly unknown. Test active-VL costing as a later, separate ablation.

| Package | Work after execution is resumed | Exit evidence |
|---|---|---|
| Four-way compiler accounting comparison | Compare stock, frozen V4, width-only, and V5 locally, using the existing Saturn-tune-only control for attribution; trace VF, operation counts, statement costs, thresholds, decisions, and assembly. | Exact compiler/source/patch identities, tune-only identity check, causal contrasts, correctness, and explained code effects. |
| FP64 scalar/RVV characterization | Measure dependent latency and independent throughput for add/mul/FMA at vector VL1–4, with completion stores/fence and matched empty-loop controls. | Verified disassembly/configuration, checked results, raw/repeated same-boot cycles, counter and overhead validation, variability, and explicit cycle scope. |
| Diagnostics and mechanism selection | Inspect a bounded set of private artifacts, add cost/code records, select a real exercised mechanism. | Stock-to-candidate compiler-decision trace with explicit uncertainty. |
| Build support | Add isolated, versioned multi-file patch construction and no-op comparison. | Reproducible artifacts, focused tests and complete source/patch identities. |
| Structural prototype | Implement consistent width/group behavior and/or the selected native memory rule in reviewed increments. | Target-specific activation, correct accounting and observed predicted code change. |
| Workload importance | Check whether existing profiling can identify NAB/Cactu hot regions without contaminating measured binaries. | Function-level target evidence or an explicit “unknown” limitation. |
| Measurement readiness | Revalidate the existing frozen lane and timing; characterize only decisive unknowns. | Correct fresh controls, validated timing scope and executable pilot path. |
| First experiment | Run pilot, screening and independent confirmation under the declared protocol. | Correct outputs, raw private receipts, paired measurements and a bounded conclusion. |

Software diagnostics and build support can proceed in parallel when resources
permit. The hardware lane is leased; parallel preparation does not imply
concurrent ownership of one worker. Do not wait for a comprehensive framework
or characterization suite to demonstrate the first mechanism.

Publish model code/patches, tests, source references, sanitized decision summaries,
protocols and result manifests. Keep licensed sources/inputs/outputs, raw assembly,
binaries, manager logs and credentials private. A phase completes only when its
listed evidence exists; this draft does not mark those implementations complete.

# Hardware-aware GCC cost-model plan for the fixed Saturn target

Status: updated December 1, 2026. Historical procedures and experiment records
remain evidence, not instructions to restart old campaigns.

The matched compiler controls and local Stock/V4/width-only/V5 NAB comparison
are complete. All variants pass the official NAB test under QEMU. V5 and
width-only produce the same NAB ELF; V5 changes thresholds but adds no distinct
code to measure. The existing verified stock/V4 NAB invocation samples are
33,525,364,716 and 33,538,114,334 target cycles (+0.03803% unpaired,
exploratory). See [SATURN_V5_LOCAL_COMPARISON.md](SATURN_V5_LOCAL_COMPARISON.md).

The single width-only/V5-equivalent NAB hardware pilot has now been collected
after resolving the manager's schema-2 verifier compatibility. Stock role 2
sample 6 recorded 33,525,364,716 workload-invocation cycles; the width-only/V5
role 3 sample 1 recorded 33,983,325,276 (+1.3660%, one run per role). Both
used the same test input, `rdcycle` wrapper, AGFI, driver, and platform. The
candidate passed the existing 1% numerical output validator, but its output is
not byte-identical: one numeric value differs slightly. This is preliminary
feedback, not a confirmed regression or improvement. Whole-boot counts were
37,599,367,577 and 38,062,468,292 respectively and are not the primary metric.
The worker is idle after the pilot; its available space is below the 5-GiB
guest-construction threshold. Do not dispatch a duplicate V5 run or touch the
active Cactu task on worker 2. Pilot provenance and limitations are recorded in
[SATURN_IMPLEMENTATION_STATUS.md](SATURN_IMPLEMENTATION_STATUS.md).

The existing Cactu task remains assigned to worker 2; leave it untouched and
check its live task handle before any worker operation. Worker 1 is the separate
characterization/NAB worker and must be freshly preflighted and exclusively
leased for each task. The bounded VL1 readback has now completed: repeats 0–6
matched the QEMU reference and repeat 7 returned 200002 instead of 200001; the
guest then logged a sync Oops and stopped producing output. That failed
diagnostic is preserved privately, is not a timing result, and received no
further retry. The task was stopped and worker 1 passed idle postflight. The
case-isolated FP suite v6 passes all QEMU functional checks and completed on
the target with clean guest power-down. It produced the expected 481 CSV rows:
84 scalar repeats passed; of 301 attempted vector repeats, 180 failed value
checks and 35 were skipped after five vector warmup failures. All vector rows
reported the requested VL. Add and FMA account for the reported value failures;
vector multiply had none. Only the 205 correctness-passing eligible repeats
contribute to per-case summaries; do not pool failed configurations. In
correct vector multiply runs, four-chain adjusted median cycles/vector-op were
0.965 at VL1/2 and 1.458 at VL3/4, qualitatively tracking the predicted one
versus two DLEN128 groups. This is one-run preliminary evidence, not a GCC cost
unit conversion. The 4,542,797,492 target cycles are whole-run cycles, not
application or microbenchmark timing. The accepted image/driver/kernel remain
unchanged. See
[hardware_review/characterization/fp-v6/README.md](hardware_review/characterization/fp-v6/README.md)
for the sanitized per-case record. See
[SATURN_IMPLEMENTATION_STATUS.md](SATURN_IMPLEMENTATION_STATUS.md) and
[SATURN_V5_LOCAL_COMPARISON.md](SATURN_V5_LOCAL_COMPARISON.md) for evidence.

## Objective and current stage

Develop and evaluate an agent-assisted, microarchitecture-informed GCC cost
model for the **existing accepted FireSimREFV256D128RocketConfig image**. V4
completed the first structural-model hardware experiment. The current V5 stage
is using that experiment's methodology and infrastructure to expand toward a
systematic model of multiple Saturn mechanisms, rather than spending all
compiler-development effort on one FP rule.

Continue from the completed Stock/V4/width-only/V5 local comparison, targeted
FP characterization, the single stock-versus-width-only/V5-equivalent NAB
pilot, the memory screen and the existing Cactu task without restarting
completed work. The latest local result is documented in
[SATURN_V5_LOCAL_COMPARISON.md](SATURN_V5_LOCAL_COMPARISON.md): V5 and
width-only produce the same NAB ELF, so do not dispatch another run for that
executable. The first FP suite attempt failed an output check; its partial data
is excluded and preserved. The bounded readback found a target-only wrong
result followed by a kernel Oops, but no performance sample. The revised suite
completed and preserved its per-case failures; analyze only correct
timing-eligible repeats and do not spend more hardware runs debugging add/FMA
failures. The one NAB pilot was exploratory and had one small output difference
within the existing tolerance. Do not let repeated platform debugging displace
cost-model development.

The model can change its representation as well as numerical weights. The
model should combine independently understood components only after their
costing path, correctness, code-generation effect, and hardware basis have been
recorded. A lack of speedup from one isolated component is a useful result and
does not block investigating another mechanism.

Sanitized per-suite target measurements are cataloged by
[`hardware_review/characterization/index.json`](hardware_review/characterization/index.json);
individual suite summaries remain the source of truth and state their own
failure and interpretation limits.

## Parallel development workstreams

Run these workstreams in parallel when people and compute are available. Only
the designated hardware owner may dispatch FireSim jobs or modify worker state;
one worker still executes one leased task at a time. Keep local builds and
patches isolated, independently reviewable, and bound to exact source/model
hashes.

1. **Arithmetic:** finish FP64 add/multiply/FMA characterization and interpret
   it against the capacity-based V5 rule. Keep active-VL a separate ablation.
   Extend the source and hardware analysis to integer ALU, multiply, divide,
   and other arithmetic/resource classes.
2. **Vector memory:** prioritize the next structural component. Analyze
   contiguous, strided, indexed, and segmented Saturn paths and GCC's distinct
   representations/cost consumers. Develop request-demand hypotheses and
   targeted memory microbenchmarks. See
   [SATURN_VECTOR_MEMORY_COST_AUDIT.md](SATURN_VECTOR_MEMORY_COST_AUDIT.md).
3. **Data movement:** inspect permutations, slides, gathers, scalar/vector
   transfers, and reductions; distinguish hardware execution mechanisms that
   GCC currently prices alike. Prepare narrow structural proposals and
   microbenchmarks. The current lowering distinction and characterization
   matrix are recorded in
   [SATURN_DATA_MOVEMENT_COST_AUDIT.md](SATURN_DATA_MOVEMENT_COST_AUDIT.md).
4. **Characterization infrastructure:** reuse the accepted image, worker lane,
   `rdcycle`, correctness checks, and run controls. Batch independent cases in
   one boot. Emit one result/status per case and continue past an isolated
   correctness failure when remaining cases are safe. Preserve failure rate;
   only correctness-passing cases contribute to preliminary timing summaries.
   Keep a machine-readable, provenance-bound characterization record for
   future agents.
5. **Agentic optimization:** design a controlled structural-proposal and
   numerical-calibration workflow around existing CHIA build/validation and
   artifact machinery. Provide agents hardware evidence, RTL/GCC source
   references, model formulas and tunable coefficients, prior results, and
   failed hypotheses. Do not launch unrestricted patch generation before
   isolated build, review, correctness, and measurement gates are established.
   The initial lifecycle/evidence contract is
   [saturn_structural_proposal.schema.json](saturn_structural_proposal.schema.json);
   it records proposals and review state but does not grant agents build,
   shell, or manager access.

For each new mechanism use the sequence: hardware analysis; GCC consumer and
representation analysis; targeted characterization; falsifiable structural
proposal; isolated implementation; correctness and assembly validation; then
application performance evaluation. Record negative results and uncertainty.
Do not require a performance improvement from every isolated change before
starting the next mechanism.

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

Check correctness, timing, clean exit, worker locking, and collection using the
existing admitted stock receipts first. Reuse completed valid work; do not rerun
it just to satisfy an old checklist. Add a fresh control only when a concrete
unverified timing/collection condition requires one. Recover stale state
through existing receipts and recovery tools. Keep infrastructure failures
separate from compiler results.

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

Current investigation order (hypotheses, not numerical conclusions):

1. Native indexed/strided vector IFNs: replace their lane-scaled scalar
   `scalar_load`/`scalar_store` surrogates with a distinct target category;
   do not add a second charge. This has the clearest GCC representation gap and
   compile-time NAB reach. Dynamic importance remains unknown.
2. Segmented memory: separate the dedicated Saturn segmenter from ordinary
   indexed memory and generic `vec_perm`; investigate NF, EEW, VL, load/store
   direction, and startup/drain.
3. Data movement: distinguish group slides from elementwise vector-index
   gather/compress, plus setup/selector work and scalar/vector transfers.
4. Arithmetic resources: distinguish ALU/shift, integer MUL/MAC, FP add/mul/FMA,
   and iterative divide by assigned sequencer, initiation demand, and
   dependencies; do not interpret pipeline depth as latency or GCC units.
5. Reductions and transfers: separate ordered recurrence/accumulator use from
   final extraction, and absorbed `.vx`/`.vf` operands from materialized
   broadcasts.
6. Active VL and mask density remain separate later policies. V5's LIKELY
   polynomial estimate is a target capacity point; it does not observe runtime
   VL, active mask population, or trip distribution. The exact-trip feasibility
   limits and falsifiable ablation are in
   [SATURN_ACTIVE_VL_COST_AUDIT.md](SATURN_ACTIVE_VL_COST_AUDIT.md).

The [vector-memory audit](SATURN_VECTOR_MEMORY_COST_AUDIT.md) and existing
[`hardware_review`](hardware_review/parameters/CONCLUSIONS.md) reports give
the source anchors and limits. RTL-derived request/group bounds are neither
elapsed cycles nor GCC cost units; calibrate any numeric rule separately.

For ordinary positive-length, same-width group-streaming operations, a starting
resource-demand bound is `ceil(VL * EEW_bits / 128)`. Widening, masks,
elementwise operations, reductions and tails need their actual progress rules.
For a legal contiguous positive byte span, a first request bound is
`ceil((offset_in_16_byte_beat + bytes) / 16)`; zero bytes mean zero requests.
Ordinary unmasked nonsegmented indexed operations request one element at a
time. These bounds are not total instruction latency or DRAM transaction counts.

The direct-assembly memory screen under [microbench/memory_rvv](microbench/memory_rvv/README.md)
has completed on the accepted Saturn image. The vector-only run and the later
matched-scalar extension are separate boots and must not be pooled. The
scalar-control extension covered e64,m1 unit-stride, byte-strided, and indexed
loads/stores at VL1/2/4: 36/36 warmups and 252/252 repeats passed, with correct
VL readback and clean worker postflight. Its sanitized distributions are in
[memory-scalar-v1](hardware_review/characterization/memory-scalar-v1/README.md).
This is a hot fixed-address, one-result-path screen with control/fence overhead;
it is neither streaming bandwidth nor independent-issue throughput, and its
cycle values must not be converted directly into GCC cost units.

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
from 2, 4, and 8 independent destinations (throughput), with comparable scalar
references. Eight chains are a saturation check, not a guaranteed saturation
point. Inspect disassembly to confirm the intended instructions and `vsetvli`
SEW/LMUL/VL configurations. Use one guest invocation, warmup, seven repeated
measurements, and a same-boot empty-loop control for every case. Alternate
control/treatment order. Make result stores depend on all accumulators and
fence before the ending `rdcycle`, so the boundary includes completion rather
than stopping after issue. Record raw/control/adjusted cycles, trip counts,
correctness, and within-boot variability. QEMU establishes functional checks,
not target timing.

Each operation/VL/dependence case must produce its own pass/fail status and
failure reason. A failed correctness case is preserved and excluded from timing
summaries; continue to other independent cases if execution state is still
known-safe. Stop the guest only when the failure could corrupt subsequent
cases, the target becomes unhealthy, or collection cannot distinguish valid
from invalid rows. Never silently drop a case or reject correct independent
cases because another failed. Report the number attempted, passed, failed, and
timed, including failure rates. Keep original failed attempts and raw outputs
private; never overwrite them with a diagnostic or retry.

The summarized result should report, for each operation, SEW, vector VL (or
scalar reference), and dependence class: predicted DLEN128 groups, median
control-adjusted dependent cycles per operation (latency estimate), median
control-adjusted cycles per operation at each independent-chain count
(throughput estimate), repeat variability, and the raw-cycle range. Keep all
per-repeat rows and raw guest output privately. The expected ordinary FP group
bound is a prediction, not a measurement; actual results may show overlap,
startup, or other effects that make the bound inadequate. State these limits
when using the measurements to calibrate a GCC decision.

Develop and locally validate this suite while the existing Cactu task keeps its
current budget on its worker. Do not dispatch on or interrupt the Cactu worker.
Run on a separate idle matching worker only after fresh preflight; keep exclusive
worker ownership and preserve all receipts. If the separate worker is
unavailable, continue local/compiler and hardware-analysis work without
restarting Cactu or rebuilding the platform.

Treat active-VL costing as a distinct later hypothesis. V5 first compares
consistent VLEN256 capacity-based estimates against V4 and a width-only control;
it must not add an active-VL multiplier. If the assembly/cost trace shows that
the full-capacity assumption is material, use the microbench data to design a
separate active-VL ablation rather than folding it into V5.

For application importance, investigate existing counters/tools without
changing the accepted image. The frozen kernel has `CONFIG_RISCV_PMU` disabled
and the minimal guest has no `perf`; user `rdinstret` was readable in a probe,
but an invocation-wide count is not a function profile. Keep profile builds
separate from measured builds if instrumentation changes code. If function-
level target cycles cannot be collected on this image, report hotness as
unknown; static counts and whole-workload cycles are not a function profile.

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
| Stock RVV, role 2 | Primary compiler control; reuse the verified workload-cycle sample unless a fresh run is needed for an identified comparison. |
| Matched no-op rebuild | Detect build-path/environment confounding; not an optimization result. |
| Width-only, role 3 | Next distinct NAB treatment; use the already-built, QEMU-validated ELF. |
| V5, role 3 | Cost-accounting ablation; its NAB ELF equals width-only, so do not run it separately. |
| Isolated model ablations | Attribute effects when multiple model components are introduced. |

For the first hardware feedback, one successful stock role-2 run and one
successful model role-3 run with the same workload, inputs, invocation, target,
and cycle-measurement wrapper are sufficient. Sample IDs are bookkeeping and
need not match; preserve failed attempts separately and exclude them from the
comparison. This is an exploratory result, not statistical confirmation or a
final improvement claim. If that result is worth pursuing, predeclare the
additional run count, order, exclusions, practical-effect criterion, and
uncertainty method before collecting more measurements. Do not spend repeated
F2 runs to confirm an effect smaller than the measurement noise. The bounded
readback and revised v6 FP suite are complete. The published FP target CSV,
manager summary, and UART hashes bind to the F2 attempt; the local QEMU files
are separate and are not used for timing. Multiply is the only complete vector
FP family. Continue analyzing its per-chain data, but do not spend more
hardware runs debugging add/FMA failures. A guarded width-only NAB role-3
guest has passed image verification and completed on worker 1. Its
workload-invocation count is 33,983,325,276 cycles versus the existing stock
sample's 33,525,364,716 cycles (+1.366%, unpaired and exploratory). The
official output validator passed within tolerance; this is not an exact-output
hash match. Worker 1 then completed the one-boot memory screen with 18/18
warmups and 126/126 repeats passing, and passed idle postflight. A prior
configuration transfer was rejected before worker contact because an SSH
startup banner contaminated YAML; that attempt is preserved and contributes no
timing data. The Cactu task remains on its separate worker and was not
restarted or interrupted.

Use the existing user-mode `rdcycle` counter around the unchanged workload
invocation as the primary metric, with an identical wrapper and output
validation for both variants. Record guest elapsed seconds as a secondary
sanity field and whole-boot cycles as infrastructure evidence. The wrapper's
scope includes process launch/wait and small OS overhead; report it explicitly.
If only whole-boot cycles are available, label them as such and do not describe
them as application-cycle changes. Existing verified NAB samples are valid
unpaired exploratory context: stock role 2 is 33,525,364,716 invocation cycles
and V4 role 3 is 33,538,114,334, or +0.03803%; do not dispatch another stock
run unless needed for the width-only comparison.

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

Design the reusable proposal/evidence records now around existing CHIA tasks.
Do not start unrestricted patch generation. The bounded autonomous campaign
starts after the controlled build, correctness, artifact, and measurement path
has passed end to end. Then preparation can overlap a sequential leased
hardware measurement. Confirmed incumbents, correctness failures, unchanged
code, absent predictions, per-case benchmark failures, and uncertain results
all return as distinct feedback, not just a scalar score.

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

Continue the current work without restarting completed comparisons or tasks.
The v6 target FP characterization is complete; report multiply by VL and
independent-chain count, retain raw and adjusted cycles, and leave add/FMA
failures documented without further debugging. The width-only NAB role-3
pilot completed, passed the official output tolerance, and reported 33.983B
workload invocation cycles versus the existing 33.525B stock sample
(+1.366%, unpaired exploratory). Worker 1 completed the one-boot memory
screen with 18/18 warmups and 126/126 repeats passing, then passed idle
postflight. A distinct scalar-control extension then passed all 36 warmups and
252 repeats in one accepted-image run, with clean guest shutdown and idle
postflight; its 4,035,591,947 cycles are whole-boot cycles. The sanitized
per-case report is linked below. The first config-transfer stage was rejected before contacting the
worker because an SSH startup banner contaminated YAML; it is preserved
separately and contributed no timing data. V5 and width-only NAB ELFs are
identical, so do not schedule a second V5 run. Keep Cactu running on its existing worker.
Develop and test the isolated memory costing path while target tasks run
sequentially.

| Package | Current work | Exit evidence |
|---|---|---|
| Compiler comparison | Complete locally with stock/tune-only/V4/width-only/V5 traces; V5 and width-only are code-identical. Stage only the distinct width-only ELF for hardware. | Exact build/patch/ELF identities, correctness, costs/thresholds, generated code and documented non-cost hook reach. |
| FP characterization | Complete for the current v6 suite. Correct multiply data suggests a one-group throughput plateau by four independent chains; two-group eight-chain adjusted regressions are subtraction-sensitive because raw 4/8-chain distributions overlap. Do not debug add/FMA further without a specific experiment. | Preserve raw and adjusted per-case rates, within-boot variability, failure counts, and the limit that these data do not calibrate GCC cost units. |
| NAB performance | Width-only role-3 pilot complete; no duplicate V5 run because its ELF is identical. | 33,983,325,276 candidate invocation cycles vs 33,525,364,716 existing stock sample (+1.366%, unpaired); SPEC output tolerance passed; report as exploratory. |
| Vector-memory model | Target memory screen is complete (e64,m1; contiguous/strided/indexed load/store; VL1/2/4; 18/18 warmups and 126/126 repeats). The distinct scalar-control extension has also completed one target run: 36/36 warmups, 252/252 repeats, no failures/skips, and correct VL readback. See the sanitized [scalar-control characterization](hardware_review/characterization/memory-scalar-v1/README.md) and [machine-readable summary](hardware_review/characterization/memory-scalar-v1/summary.json), which contain raw and adjusted per-case distributions for matched scalar and RVV paths. Do not pool it with the prior vector-only boot or convert cycles into GCC units. V3 shares the direct-strided support predicate with lowering; its full NAB test build passed QEMU/specdiff against width-only, with 19/20 objects identical and one inlined indexed-load guard changing from 6 to 12. The `saturn-indexed-memory-split-v1` patch decomposes native indexed cost into setup plus estimated full-width lane requests, replacing the scalar lane surrogate only on Saturn's indexed path. Coefficient 0 exactly matches V3; coefficient 1 is an uncalibrated sensitivity (+1 generic gather/scatter unit per indexed operation). The synthetic VLEN256 screen passed QEMU and Rocket controls: coefficient 1 changed indexed-load/store thresholds but no instructions or ELF bytes. Matched NAB diagnostics show setup=1 raises `molutil.c` indexed gather body cost 12→13 and static threshold 20→24 without a codegen change; in `regcomp.c` it raises the main gather body cost 22→23 and runtime threshold 14→15, changing only the `p_bracket` trip-count immediate 12→13. All 20 C objects were compiled under matched role flags; instruction disassembly differs only in `regcomp.o`. V3 and setup=1 test executables passed the same official test-size QEMU input and specdiff reference. This is test-size correctness only, not full-reference workload validation or FireSim timing. An independent review approved the setup=1 delta for exploratory local use; it does not calibrate its abstract setup unit. The exact setup=1 ELF now passes official SPEC CPU2017 `runcpu --action validate --size test` for NAB under QEMU, with byte-identical reference output; the sanitized receipt is `candidates/saturn-indexed-memory-split-v1/spec-harness-validation.json`. Manager admission remains blocked only on a complete compiler/build/runtime provenance bundle; do not bypass the verifier. Keep the full-reference workload and repeated confirmation out of the first pilot unless exploratory results warrant them. Do not treat estimated full-width lanes as active VL or measured requests, or convert memory cycles into GCC units. Keep segments separate. The follow-on direct-strided request split is independently source-reviewed in simplified neutral form atop setup=1. It adds no setup term: NAB `molutil.c:603` exposes `.MASK_LEN_STRIDED_LOAD`, and the neutral dump replaces four scalar-load lane surrogates with four separately named direct-strided load requests at total cost 4. The isolated GCC build succeeded; the focused Saturn object is byte-identical to the setup=1 parent, and the ordinary Rocket control emits no new request category and matches its parent. GCC segment `VMAT_LOAD_STORE_LANES` costing is outside this path. A separate x4 multiplier sensitivity changed direct-strided vectorization decisions in four translation units; both x1 and x4 NAB test ELFs passed local QEMU/specdiff. The detailed `molutil.c:603` trace says its x4 vectorization is not profitable; several other changed loops lack detailed cost traces. Treat x4 as an aggressive uncalibrated sensitivity, not a candidate cost value; its layered ELF is not manager-admissible. The earlier coefficient-one split itself has no codegen or performance effect. A matched x2 direct-strided sensitivity now compiles all 20 NAB objects and changes only `select_atoms.o`; detailed GCC traces at `select_atoms.c:409` show vector body cost 10→18 while scalar cost stays 3, crossing the VF4 profitability boundary (`18/3 >= 4`) and selecting scalar code. At `select_atoms.c:484`, body cost 12→20 with scalar cost 5 similarly rejects the VF4 vector version. The x2 test ELF, linked from the x1 object set with only this object replaced, passes the official test input under QEMU and exact `specdiff`; no official `runcpu` receipt or target timing exists. Disassembly confirms the affected strided vector operations disappear from `select_atoms` and `clear_attr`, while `set_attr_if` remains vectorized. Treat x2 as an adverse causal sensitivity, not a recommended cost or manager candidate; the workload's target cycles and these hot-address memory data do not calibrate its coefficient. |
| Arithmetic/data movement | Ordinary unsigned DIV/REM are reachable: pinned GCC vectorizes them to `vdivu.vv`/`vremu.vv`, currently charged as generic vector statements at cost 1. The direct-assembly `int-divrem-v1` suite now has one accepted-target Saturn run: 54/54 configurations passed; all rows retain raw and no-op-adjusted `rdcycle`, CPI and CPE. In e64 four-chain cases, adjusted vector DIV/REM CPE is about 67–68 cycles/element versus about 64 adjusted cycles per scalar DIV/REM. This is consistent with serialized element service through one iterative MulDiv, but each case has one sample and the e32 `vremu.vv` VL4/four-chain row is a correctness-passing high outlier (90.36 CPE). Do not use these data to calibrate GCC cost units or infer signed/width-specific costs. Next, inspect DIV/REM reach in existing workloads and test a single shared unsigned per-estimated-lane cost only if the exact compiler path is exercised. The separate slide/gather suite remains QEMU/opcode-validated only; do not infer hotness from assembly. Keep transfers/reductions separate to avoid absorbed broadcasts and double-counted recurrence costs. | Accepted-image/driver provenance, per-case raw/control/adjusted cycles, operation codes and target costs, source/dump reach, correctness and falsifiable cost/codegen prediction. |
| CHIA agent workflow | Two proposal-only Codex calls completed using the existing Python 3.10/Ray/CHIA runtime, `gpt-6-sol`, and SHA-256-bound memory characterization evidence. Its indexed setup/request hypothesis is preserved with reviewer notes under `hardware_review/characterization/memory-scalar-v1/`; the review limits “active elements” to compiler-estimated lane counts and requires a separate direct-strided ablation. The first call did not build, queue, or dispatch. A second proposal-only call then used the hash-bound e32/stride-176 target result; its generated proposal and review are recorded under `hardware_review/characterization/nab-stride176-v1/`. Review corrected runtime-VL wording to compile-time estimated lanes (`cnunits`) and identified the proposed setup record as per vector-body iteration, not one-time loop setup. No patch, queue change, or hardware dispatch came from either proposal. | Evidence hashes/source locators, proposal/feedback history, schema validation, and existing build/QEMU/codegen admission; two reviewed proposals based on explicit current evidence. |
| Cactu and measurement lane | The Cactu stage watchdog expired with returncode 1; a leftover simulator process still blocks that worker. Leave it untouched. Use the separate worker sequentially with fresh preflight and exclusive lease. | Cactu has no accepted workload result. The separate NAB memory screen completed with clean correctness/collection/postflight. |

The new e32, 176-byte-stride screen passed on the accepted target: 12 cases,
12/12 warmups and 84/84 repeats, with raw target cycles retained separately
from matched-control subtraction. Raw median cycles per 100,000 loop iterations
for vector loads at VL1/2/4 were 9.000/9.001/14.001; scalar load batches were
3.000/4.000/6.000. Vector stores were 9.000/9.001/20.000; scalar stores were
3.000/4.000/6.000. The approximately two-cycle control makes adjusted scalar
values especially subtraction-sensitive. This is a fixed hot-address,
single-destination screen with distinct scalar/vector routes; it does not
calibrate GCC cost units, establish NAB application performance, or choose a
strided coefficient. See the
[machine-readable result](hardware_review/characterization/nab-stride176-v1/summary.json)
and [interpretation](hardware_review/characterization/nab-stride176-v1/README.md).
Before changing the direct-strided model, trace whether the relevant RTL/GCC
path is better represented by estimated lane requests or DLEN execution
groups, then compare a narrowly scoped candidate against neutral x1, stock,
and Rocket controls. A reviewed proposal-only CHIA call can use this
hash-bound hardware record; no patch or queue action is authorized by that
proposal.

Software diagnostics, workload-code analysis, and guest preparation can proceed
in parallel when resources permit. FireSim execution remains sequential per
worker and only the designated hardware owner may dispatch. Do not wait for a
comprehensive framework or for one mechanism to improve performance before
testing the next independently understood mechanism.

Publish model code/patches, tests, source references, sanitized decision summaries,
protocols and result manifests. Keep licensed sources/inputs/outputs, raw assembly,
binaries, manager logs and credentials private. A phase completes only when its
listed evidence exists; this draft does not mark those implementations complete.

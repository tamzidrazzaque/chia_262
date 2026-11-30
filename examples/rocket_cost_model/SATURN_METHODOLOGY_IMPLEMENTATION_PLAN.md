# Saturn cost-model methodology implementation plan

**Superseded implementation roadmap:** use the [new fixed-target plan](SATURN_COST_MODEL_PLAN.md)
for current sequencing and completion criteria. This document preserves earlier
audit findings and proposed procedures. The new plan keeps execution paused,
starts with one exercised mechanism, and distinguishes model structure from
later calibration and compiler-policy work.

## Purpose and fixed target

Develop and evaluate a microarchitecture-informed GCC cost model for the existing
accepted **FireSimREFV256D128RocketConfig** image: one Rocket core, VLEN256,
DLEN128. Use AGFI `agfi-012e92467d7d2149a`, its accepted matching driver and
frozen hardware/platform configuration throughout. The [current goal](VECTOR_PLAN.md)
and [reviewed source-based priorities](hardware_review/parameters/CONCLUSIONS.md)
are authoritative for this work.

Compiler costing is the optimization space. Hardware reconfiguration, RTL fixes
and FPGA image rebuilds are outside the current goal. Use pinned implementation
facts and verified GCC consumers to propose changes, then establish generated-code
changes, correctness and fresh paired target-cycle performance. Existing MCF/NAB
results are screening evidence, not a hardware calibration or a basis for choosing
another hardware configuration.

The current loop is useful for empirical screening: it holds the role-2
stock-GCC vector build as a control, changes role-3 cost values, validates the
binary, and collects fresh paired FPGA cycles. It is not yet sufficient to
explain *why* a candidate improved, nor to make a general SPEC performance
claim. Keep those claims separate.

## Historical operating checkpoint: November 28, 2026

As of November 28, 2026, both local adaptive controllers are inactive and both
manager campaigns are blocked. Their manager records retain stale active
role-2 requests, but the Ray clusters have no pending work and the F2 workers
were observed idle. This is a historical snapshot, not a current service-status
claim. Preserve failed/incomplete records. Cost-table source attribution was
subsequently checked as described below; the code-generation evidence path
remains a requirement for new explanatory experiments.

All SPEC payloads, executables, compiler reports containing licensed program
details, raw assembly, UART, and manager logs stay in the private experiment
area. Publish only sanitized summaries and hashes.

## Corrected audit finding: source edits are isolated; effects need evidence

The pinned pristine GCC source and effective Rocket fallback were checked.
Rocket's vector-cost pointer is `NULL`; `get_vector_costs()` falls back to
`generic_vector_cost`, and the wrapper's `BASE_COSTS` match that effective table.
The `NULL`-to-generic-pointer assignment does not activate a different full model.
The earlier wholesale-table-activation claim was incorrect.

A sparse source diff still does not prove which compiler decisions change.
The [28-parameter audit and independent verification](hardware_review/parameters/README.md)
identify active consumers, category/count coupling and model limitations. Common
fields affect VLS and VLA tables; actual reachability must be checked. Native
indexed/strided IFNs use scalar-memory surrogates, segment counts depend on the
vectorizer path, and transfers/reductions require distinct treatment. Preserve
compiler/ELF identity, verify the predicted code change, and compare fresh paired
measurements on the fixed accepted target.

## Phase 1: make each proposal a falsifiable compiler hypothesis

Before building a candidate, require its proposal record to include:

- the cost fields and values being changed;
- the intended compiler decision, expressed as a loop/region identifier and
  expected vectorization or scalarization outcome;
- the GCC cost-model reason for expecting that outcome;
- the expected performance direction and a result that would falsify it;
- whether the change isolates one field or tests a previously motivated
  interaction.

Keep the proposal agent tool-free. Its rationale is a prediction, not evidence.
Its input should include a sanitized workload context and a compact history of
measured costs, code-generation outcomes, and paired cycle results. Do not send
licensed source, raw assembly, or SPEC output to the model.

**Gate:** reject malformed or unbounded edits as today. Mark a proposal as
exploratory if it cannot name a testable compiler decision; do not describe its
rationale later as a verified explanation.

## Phase 2: record what GCC actually generated

For role 2 and every role 3 candidate, save a private code-generation record
bound to the compiler build hash and ELF hash. Capture, where supported:

- GCC vectorization remarks for loops and SLP decisions;
- the relevant function-level disassembly and a normalized diff;
- scalar/vector operation, conversion, load/store, and code-size summaries;
- whether each predicted change occurred;
- a fingerprint of the relevant generated functions, so different cost
  profiles that produce the same relevant code can be grouped.

Prefer compiler diagnostic/report output that does not affect code generation.
First verify that enabling report collection leaves the executable hash
unchanged for a fixed compiler, source, flags, and input. Keep raw artifacts
private; feed only sanitized summaries into the proposer.

Static RVV instruction counts alone are not sufficient: they do not identify
hot loops or dynamic execution. A new RVV instruction is not automatically a
performance improvement.

**Gate:** every scored candidate has a hash-bound code-generation record, and
the record says whether the predicted decision happened. If the relevant code
fingerprint is unchanged, skip the expensive F2 run as a duplicate for this
hypothesis. If other code changed, it may be measured as exploratory, but do
not claim the original hypothesis was tested successfully.

## Phase 3: structure the cost search so effects are interpretable

1. Keep workload source, input, GCC revision, non-cost compiler flags, ISA,
   target image/driver, and measurement protocol fixed within each comparison.
2. Around the best measured profile, test one cost field at a time first.
   Change only the fields needed to test a stated hypothesis.
3. Test multi-field interactions only after the individual changes have
   evidence of relevant code-generation effects. Use a small planned factorial
   or pairwise design and label it as an interaction experiment.
4. Stop sweeping a cost range when both the relevant code fingerprint and
   measured cycles remain on a plateau. Exact ELF-hash deduplication remains a
   separate safeguard.
5. Preserve rejected, duplicate, correctness-failed, and performance-regressed
   candidates in the private history; none becomes a successful sample.

The goal is not to maximize the number of RVV instructions or vectorized
loops. A valid hypothesis can be to keep an unprofitable loop scalar while
retaining profitable vectorization elsewhere.

## Phase 4: calibrate the paired measurement and decision rule

Keep fresh role-2/role-3 pairs, identity checks, correctness gates, and
order-balanced execution. Before raising performance claims:

- collect and report repeated role-2 controls on each worker/platform to
  estimate whole-boot repeatability;
- retain the 2% threshold as a minimum practical effect only if justified
  against measured variability; document its basis;
- use the same confirmation policy for MCF and NAB (the active configs differ:
  MCF requests three confirmation pairs and NAB one);
- add a predeclared near-threshold path so promising results just below 2%
  receive bounded repeats instead of being discarded without estimating their
  variability;
- report each paired reduction, median, spread, number of valid pairs, and
  failed boot attempts. Do not report only the best observation.

The decision rule must be fixed before evaluating the next result. A candidate
is not a winner merely because one pilot pair is positive. Keep correctness,
boot reliability, and performance as separate outcomes.

### Metric scope

The current primary counter is whole-boot target cycles. Continue reporting it
for continuity, but label it as whole-boot performance. Investigate a
workload-only target-cycle interval using the existing runner and counters;
do not modify SPEC source or rebuild RTL merely to obtain it. If no safe
workload interval is available, keep whole-boot cycles as a proxy and do not
claim they are SPEC execution cycles.

## Phase 5: separate screening from generalization

The active policy uses the official SPEC `test` input and disables final
reference validation. That is suitable for screening, but it is not evidence
of generalization. After freezing one or more finalists:

1. select an untouched, authorized validation input/scope in advance;
2. run the same role-2 and finalist role-3 binaries with matching inputs and
   invocation;
3. require official correctness and fresh order-balanced pairs;
4. report test-screening and held-out results separately;
5. make claims only about tested workloads, inputs, compiler, and target.

Do not tune on the holdout or reuse screening measurements as confirmation.

## Phase 6: bound boot-retry history across restarts

Keep the current narrow retry classification: only identity-verified early
kernel panics before the workload marker may be retried, and failed boots are
never scored. Add a workload/platform-wide retry ledger in addition to each
campaign's retry limit. A new controller run must not silently reset the total
retry count; record the reason and evidence for any authorized retry cycle.
Report successful measurements and boot failures together.

## Phase 7: synchronize the reproducibility documents

After the implementation is agreed and the active runs have been recorded,
reconcile `SATURN_SEARCH_LOOP.md`, `SATURN_AUTONOMOUS_LOOP.md`,
`SATURN_PARALLEL_WORKLOADS.md`, and the result checkpoint with the current
controller IDs, model, confirmation counts, metrics, and code-generation
evidence. Mark old deployment instructions as historical rather than leaving
them beside current instructions without a date or status.

## Implementation order and completion criteria

1. **After current attempts finish:** preserve their results and record any
   timeout, retry, or incomplete pair; do not overwrite the old run state.
2. **Before another broad search:** implement and validate the code-generation
   record and proposal-hypothesis schema on a fixed baseline/candidate build.
3. **Before scoring new candidates:** use one-factor proposals, the unified
   confirmation/near-threshold policy, and the cross-restart retry ledger.
4. **Before general performance claims:** run a held-out input/scope and
   report paired uncertainty and code-generation evidence.
5. **Before claiming the LLM search itself is better:** compare it with a
   simple deterministic one-factor or small design-of-experiments search at a
   comparable build and F2 measurement budget.

The method is ready for explanatory claims only when it can trace
`cost edit -> observed GCC decision/code change -> paired target result`.
Until then, describe the existing loop as empirical test-input screening of
uncalibrated cost-value perturbations. The current goal uses the existing
accepted Saturn image and matching driver; no RTL image rebuild is part of it.

# Independent review of the fixed-Saturn compiler plan

Reviewed plan: [SATURN_COST_MODEL_PLAN.md at 48e6728](https://github.com/tamzidrazzaque/chia_262/blob/48e672860a1f02a2a204b5cda9abb5ce2c36c49c/examples/rocket_cost_model/SATURN_COST_MODEL_PLAN.md).
Review completed November 30, 2026. Three independent source reviews checked GCC/hardware feasibility, measurement validity/cost, and CHIA reuse/agent provenance. The primary agent inspected the findings and corresponding implementation paths. No builds, tests, hardware runs, SSH, live-worker verification, or implementation changes were performed. This commit publishes review results; it does not revise the reviewed plan or authorize execution.

## Verdict

No blocking plan defects were found within these scopes. Proceed with the focused plan after its implementation gates are satisfied. Missing functionality explicitly described as future work is not a false completion claim or a reason to redesign the project.

| Review | Verdict | Main findings |
|---|---|---|
| [Compiler/hardware](compiler.md) | Approve with optional clarifications | Native aggregate memory costs need count-aware accounting; explicitly plumb target selection through candidate flags and wrappers. |
| [Measurement](measurement.md) | No blocking plan defect | Predeclare total resource budget and incomplete-pair policy; extend existing sampling, metric selection and native-output validation before execution. |
| [Agentic workflow/CHIA](agentic.md) | No must-fix plan defect | Capture provenance from first structural authoring action; carry model identity across existing schema boundaries. |

## Small clarifications recommended before implementation

1. **Record initial agent work.** Preserve exact private system/user requests, supplied evidence snapshots, raw responses including rejected attempts, model/provider/settings, and human edits/review/selection. Bind records to patches and experiments from the first structural authoring action, rather than waiting for the autonomous loop. Existing log snippets and a rationale are insufficient to reconstruct this history.
2. **Carry a versioned treatment manifest.** Extend current preparation/compiler/bundle/measurement adapters to retain structural model identity and effective activation flags. Existing adapters reduce proposals to numeric changes/rationale; novelty within a model must remain distinct from model-structure identity.
3. **Use a count-aware cost hook.** Native indexed/strided paths arrive as lane-count scalar-memory records. A whole-group startup term may not divide into the integer per-record weight. Replace aggregate cost at an appropriate hook, preserve scalar context/copies, and declare rounding rather than silently losing startup or multiplying the full cost per lane.
4. **Budget all phases.** The default positive-result path has two readiness pairs, one pilot, four screening and six confirmation pairs: 13 pairs / 26 successful boots. Fourteen successful boots reach the end of screening. These counts exclude ancillary controls, characterization, ablations, new-workload admission and failed attempts. Predeclare successful executions, total attempts/time cap, phase-budget inclusions, stopping rules and handling of a failure between pair members. Default two boot retries can make the simple per-slot bound 78 attempts for the 26 successful slots; this is not expected cost. No reliable hours/dollars estimate was established.

## Existing implementation gates before dispatch

- `saturn_paired_campaign.py` currently dispatches one screening pair, gates confirmation on a threshold defaulting to2%, and accepts at most five confirmation repeats. Reuse and extend it to implement the chosen frozen protocol; six confirmations are not currently a valid setting. A documented lower-cost protocol can be selected in advance; report uncertainty rather than implying the default counts guarantee statistical power.
- Ranking currently uses whole-boot simulator cycles. Bind the controller and feedback to the declared validated metric. Merely changing a report label to workload time is insufficient; establish target-clock semantics, boundaries and resolution.
- Native-output collection currently uses exact hashes or a pinned NAB custom numeric comparator. QEMU/SPEC validation does not automatically establish official validation of Saturn-produced output. Use the appropriate official comparator on collected native output, or establish a sufficient officially validated bitwise oracle where applicable. Preserve existing checks rather than replacing them with exit status or token-shape checks.

Retain fresh paired controls, immutable artifacts, failure records, bounded infrastructure retries and independent confirmation. Program failures are not samples to retry until success. The plan appropriately leaves hardware fixed and keeps broader compiler policies and full characterization suites outside the first milestone.

## Source interpretation

Reports refer to the reviewed commit, not uncommitted local changes or live service state. Source aliases follow [the pinned source guide](../hardware_review/SOURCES.md). These reviews establish plan-level feasibility and implementation requirements, not a calibrated model, correctness result, speedup or demonstrated agent advantage.

# Independent measurement and feasibility review

Reviewed commit `48e672860a1f02a2a204b5cda9abb5ce2c36c49c`, read-only. No SSH, hardware, process/service changes, builds or tests. Paths below are relative to the reviewed repository.

## Verdict

No blocking plan defect found. The plan explicitly treats readiness as future work, distinguishes screening from confirmation, permits an advance screening-budget adjustment, and does not require a new framework. Existing implementation limitations below are acceptance gates before execution, not evidence that this draft claims completed work.

## Budget clarification — low severity, plan wording

`examples/rocket_cost_model/SATURN_COST_MODEL_PLAN.md:80` and `:224` prescribe two readiness pairs, one pilot pair, four screening pairs and six additional confirmation pairs: **13 pairs / 26 successful boots** for one workload and one candidate reaching confirmation. Stopping after screening costs 14 successful boots. These exclude extra scalar controls, no-op timings, characterization, ablations, new-workload admission and failed attempts. A second model and its combination are subsequent work (`:191`); those ablations are not necessary for the first pilot.

Minimal clarification at `:225`: state whether the predeclared run budget includes readiness, pilot, no-op/scalar measurements and retries; record a total attempt or time cap and stop/recovery rule. The draft already requires a run budget, so this is operational specificity, not a methodological blocker. No evidence inspected supports converting 26 boots into a reliable wall-clock or dollar estimate. A smaller screening count is expressly permitted before results (`:227`); inability to achieve precision is reportable (`:231`).

## Existing implementation gates — medium severity if reused unchanged; not plan defects

1. **Controller protocol differs.** `saturn_paired_campaign.py:41` defaults to three confirmations and a 2% threshold; `:49` rejects six confirmations. `:213` dispatches one search pair per candidate, `:215` gates on that single result, and `:216` immediately confirms. This cannot supply four screening pairs, six independent confirmations and an uncertainty method. `saturn_adaptive_measure.py:108` invokes `saturn_paired_run`, which calls that campaign (`saturn_paired_run.py:133`). Extend this controller with a frozen phase/count/order/selection protocol and paired-ratio reporting; no second dispatcher is needed. This belongs in the Phase 4 executable-path gate.

2. **Ranking uses whole-boot cycles.** `saturn_paired_campaign.py:70` extracts `whole_boot_simulation_cycles`; `:189` computes its ratio. `saturn_spec/results.py:94` also records guest process elapsed seconds, but `:96` explicitly says cycles include boot. The runner uses BusyBox POSIX time (`saturn_spec/staging.py:76`). Positive elapsed values and simulator completion counts do not validate application timing resolution or clock semantics. Plan `:208` and `:239` correctly require validation and resolvability before application-performance claims. Minimal clarification: require controller ranking and feedback to use the declared validated metric, not merely label the report. Identical whole-boot counts alone do not establish application precision.

3. **Fresh official validation of measured outputs is not generally implemented.** `saturn_spec/results.py:79` calls `output_validation.py`, which accepts exact hashes (`:54`) or one pinned NAB test reference with a strict numeric comparison (`:56`). Its documentation says that comparator is not specdiff (`:19`). The QEMU screen uses SPEC success evidence (`spec_vector_baseline.py:158`) and bundle admission binds it (`saturn_spec/bundle.py:230`), but that is not a fresh official check of Saturn-produced output. Plan `:67` correctly requires official validation and established bitwise oracles. For tolerance-dependent workloads, run the official comparator on collected native output with recorded input/options/result; alternatively document why exact comparison to an already official-validated oracle is sufficient. This is a targeted output-validation extension.

## Retry and censoring assessment

Plan `:245` is appropriate: separate pre-workload infrastructure failures, preserve attempts, and never rerun crashes/wrong outputs/timeouts until success. `saturn_paired_campaign.py:134` bounds retries with fresh identities; `:155` accepts only the named early-kernel-panic classification with bound identity and UART digest. Unknown/program failures fail receipt validation instead of entering accepted samples. Automatic task retries are disabled (`saturn_chia_tasks.py:6`).

Default `boot_retries=2` (`saturn_paired_campaign.py:46`) permits three attempts per accepted sample. For 26 successful slots, a simple per-slot bound is 78 attempts if every slot succeeds only on its last permitted attempt. This is not expected cost; an exhausted slot terminates the campaign. Preserve retry counts by variant and incomplete-pair records. Predeclare whether an infrastructure failure between the two boots retains the first member or invalidates/repeats the pair: repeating spends another boot; retaining weakens temporal adjacency. Never silently discard an unfavorable completed program run when repairing a pair.

## Minimal clarification

One short Phase 4 paragraph can require that the resource declaration counts planned successful boots and retries, define incomplete-pair handling, and make the existing controller's selected metric, oracle and phase/count/order policy match the frozen protocol before dispatch. Preserve the one-mechanism pilot and deferred later ablations. The counts are a budget, not statistical power; the plan already states this accurately.

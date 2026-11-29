# Rocket + Saturn cost-model screening results

**Measurements through:** November 28, 2026, 10:12 p.m. PST
**Status checked:** November 28, 2026, 11:35 p.m. PST
**Purpose:** concise project update; screening results, not final performance claims.

## Headline

NAB has the clearest positive signal so far: 33 of 35 valid candidate pairs used fewer cycles than their paired stock-GCC control. Its best result is a **1.874% reduction**, below the loop's 2% confirmation trigger. MCF is mixed: 10 of 18 pairs improved, 7 regressed, and 1 tied. Its best single-pair reduction is **1.093%**. Neither workload has a confirmed cost-model winner.

![One-pair screening results against the 2% confirmation trigger](saturn_adaptive_screening_2026-11-28.svg)

## Best measured pairs

| Workload | Valid pairs | Below / tied / above control | Best measured profile | Role-2 cycles | Role-3 cycles | Reduction | Confirmation |
| --- | ---: | ---: | --- | ---: | ---: | ---: | --- |
| `605.mcf_s` | 18 | 10 / 1 / 7 | `scalar_to_vec=4, scalar_store=4` | 102,918,620,807 | 101,793,947,642 | **1.093%** | Not triggered |
| `644.nab_s` | 35 | 33 / 0 / 2 | `align_load=16, align_store=2, int_stmt=2, scalar_store=2` | 37,665,524,822 | 36,959,847,542 | **1.874%** | Not triggered |

Reduction is `(role-2 cycles − role-3 cycles) / role-2 cycles`. Each candidate profile has one accepted fresh pair. The chart and [CSV](saturn_adaptive_screening_2026-11-28.csv) include every valid pair in this snapshot.

## What the search has shown

- **NAB:** the best cycle count, 36,959,847,542, appeared in nine pairs. With `align_store=2`, `int_stmt=2`, and `scalar_store=2`, several `align_load` settings reached that same count. Raising `int_stmt` from 2 to 3 at `align_load=16` increased candidate cycles from 36,959,847,542 to 37,312,686,182, cutting the paired reduction from 1.874% to 0.937%.
- **MCF:** the strongest measured profile is the simple `scalar_to_vec=4, scalar_store=4` change. Adding `int_stmt=2` to that profile regressed in its screening pair. The explored profiles do not show a monotonic cost-to-cycle relationship.
- The best NAB pair falls **0.126 percentage points** short of the 2% trigger, a difference of 47,633,217 cycles. The best MCF pair falls 0.907 points short. The current policy therefore confirms neither result.

## Current state (checked at 11:35 p.m. PST)

Both local controller services are inactive, and both manager campaigns are
blocked. The manager Ray clusters report zero task-resource usage and no
pending demands. Their campaign records still show a stale active role-2
request in `preparing hardware task`; worker-side inspection found no active
FireSim, QEMU, FireMarshal, or workload process. Do not treat those records as
new measurements.

- **MCF candidate `3.3099`:** blocked after a manager-side measurement failure;
  no sample was collected. Its latest role-2 request did not produce an
  accepted measurement.
- **NAB candidate `3.5616`:** one correct role-3 sample was collected
  (36,981,899,957 cycles), but its role-2 partner did not complete. A prior
  role-2 boot attempt was rejected after an early kernel panic. This candidate
  remains unpaired and is not included in the result table.

The two F2 workers were running but idle at this check. They had 3.3 GiB and
4.9 GiB free, respectively. Cleanup is limited to receipt-verified duplicate
worker rootfs copies; manager images, result receipts, and raw manager evidence
are retained.

The earlier NAB `3.5614` attempt produced a correct role-3 sample but did not produce a valid role-2 control. It remains unpaired and is excluded from all counts and comparisons; `3.5615` is a fresh pair. MCF `3.3097` did not reach F2 infrasetup and has no measurement; its profile is being retried as `3.3098`.

## Measurement limits

- Each comparison is a correctness-passed role-3 Saturn-aware build against a role-2 stock-GCC generic auto-vectorized control on the same workload and accepted Saturn platform.
- The recorded counter is the **whole-boot simulation cycle count**, including boot and guest startup. It is not a workload-only SPEC score.
- The workload size is SPEC `test`; the results are research screening data. One pair per profile gives no confidence interval and does not establish repeatability.
- The report contains only sanitized cost profiles and measurements. SPEC files, executables, expected outputs, UART logs, and manager evidence stay in the private run directories.

## Cost-model attribution and generated-code evidence

A source audit after this measurement snapshot found that the candidate builder
does not make isolated sparse changes relative to stock GCC. In
`vector_cost_model.py`, `render_costs()` starts from the hand-set `BASE_COSTS`,
rewrites the VLS, VLA, register-move, and generic CPU vector-cost initializers,
and changes Rocket's vector-cost pointer from `NULL` to the generic table. So
a profile recorded as one or two changed fields still activates a full custom
table. The current cycle results are exploratory comparisons of that table
substitution; they do not establish the effect of any named field alone.

The search feedback also contains parameter profiles and cycle results, not
GCC vectorization remarks or a hash-bound hot-loop assembly diff. No sanitized,
verified generated-code delta is available to publish from these runs. Raw
SPEC ELFs and assembly remain private. Before another cost search, preserve the
effective role-2 table, change only a motivated field, and record compiler
remarks plus a relevant-code fingerprint/diff for role 2 and each role 3
candidate. This limitation is detailed in
[`SATURN_METHODOLOGY_IMPLEMENTATION_PLAN.md`](SATURN_METHODOLOGY_IMPLEMENTATION_PLAN.md).

## Follow-up: worker storage cleanup (November 29, 2026, 12:10 a.m. PST)

Both campaigns remain blocked and both Ray managers report no pending work.
The worker filesystems had filled largely with per-stage guest rootfs images:
FireMarshal keeps a worker copy in `sim_slot_0` and a transfer copy in
`sim_slot_0/rsyncdir`. We removed only the two stage-derived worker paths for
108 completed, correctness-passed stages (35 MCF and 73 NAB), using the
receipt-bound cleanup adapter and worker lock. Incomplete stages were excluded.

The cleanup report records **42,258,681,856 allocated bytes reclaimed**. The
manager-side images, correctness receipts, raw manager run evidence, and
screening data were preserved. After cleanup, the workers reported 22 GiB and
26 GiB free. This is storage maintenance only; it adds no performance samples
and changes none of the cycle results above.

For the experiment design and role definitions, see [the autonomous loop methodology](SATURN_AUTONOMOUS_LOOP.md). The prior [November 25 checkpoint](ADAPTIVE_RUN_RESULTS_2026-11-24.md) remains a historical snapshot; this document supersedes it for the current measured-data summary and loop status.

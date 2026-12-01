# Review of the CHIA stride-176 proposal

The original tool-generated record is preserved unchanged in
[`structural-proposal.json`](structural-proposal.json). CHIA's `CodexLLM` used
`gpt-6-sol` with high reasoning effort, Python 3.10.19, Ray 2.54.0, and Codex
CLI 0.160.0. The call consumed the SHA-bound target summary. The record remains
at lifecycle stage `proposed`; build, correctness, codegen, and hardware gates
are all `not-run`. It did not change a compiler queue or dispatch a task.

The proposal record SHA-256 is
`330822a4d33e44937e9dfc932449043bcd7bdd7dca32f2efa92b28fa5c3cd414`; it binds
the evidence manifest and target-summary hashes in its reasoning history.

## What the evidence supports

The target screen supports a narrow exploratory hypothesis that direct-strided
RVV and scalar memory instructions have different costs on this Saturn target.
For the exact fixed hot-address loop, vector load/store medians exceeded the
matched scalar batches at VL1/2/4. Raw values remain primary; adjusted values
subtract a roughly two-cycle control and can make the small scalar residuals
look disproportionately large. The scalar and vector cases also use different
hardware memory routes. This evidence does not supply GCC cost units or prove
that scalarizing NAB improves application performance.

## Corrections to the generated proposal

1. The benchmark's VL1/2/4 are **runtime actual VL values**. GCC's pinned
   direct-strided cost path uses `cnunits = vect_nunits_for_cost(vectype)`,
   which is a compile-time estimated lane count. With the Saturn VLEN256 width
   estimate, e32,m1 uses eight estimated lanes; actual VL and mask population
   are not inputs to this cost record. Replace “active-element demand” and
   “known small active VL” with **estimated-lane/request demand** and
   **compile-time trip-count/profitability cases**. The cost hook cannot
   dynamically select scalar code based on runtime VL1/2/4.

2. A count-one record added beside the existing `cnunits` record at the
   `vect_body` cost site is charged per modeled vector-body iteration. It is
   not a one-time loop setup or preheader cost. If tested, describe it as an
   exploratory per-vector-operation issue term. The target microbenchmark
   excludes `vsetvli` and operand setup from its timed interval, so it does not
   establish a separate one-time setup mechanism.

3. The target screen supports a route-cost question, not the generated
   prediction that scalar code will be selected at each tested runtime VL.
   Describe that as an outcome to test from GCC's compile-time mode, estimated
   lanes, trip count, and profitability thresholds.

## Next falsifiable experiment

Keep the neutral direct-strided x1 cost path as the immediate parent. If a
local ablation proceeds, add one separately named count-one per-operation term
at the same Saturn-only supported direct-strided body-cost site while keeping
the request term proportional to GCC's estimated `cnunits`. Treat any GCC-unit
values as exploratory sensitivities, not conversions of the measured cycles.
Trace mode/SEW, VF and `cnunits`, `ncopies`, body/prologue/epilogue costs,
thresholds, and generated code at every changed NAB site. Compare the immediate
parent, stock GCC, and ordinary Rocket tune; verify indexed, contiguous,
unsupported direct-strided, and non-Saturn paths remain unchanged. Run exact
test-input correctness and `specdiff`; measure hardware only for a distinct
ELF. If no real NAB loop crosses a documented compile-time profitability
boundary, keep the candidate as a negative result and do not dispatch it.

Independent reviewers agreed that this is a useful structural question but
that the original runtime-VL wording and setup interpretation needed these
corrections. No compiler patch has been created from the proposal.

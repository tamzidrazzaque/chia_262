# Round25 source follow-up: main loop versus vector epilogue costing

This follow-up traces the exact pinned GCC mode-selection path after the
round25 review. It is source analysis only; it makes no cost-model change and
does not claim that the s112 target run is valid.

## Ordering of the decisions

In GCC `1b306039ac49f8ad91ca71d3de3150a3c9fa792a`:

1. `vect_analyze_loop_1` analyzes a main-loop mode. Its
   `vect_analyze_loop_2` path reaches `vect_analyze_loop_costing` and
   `vect_estimate_min_profitable_iters`; the latter computes the mode's
   profitability threshold using the main vector body and the scalar peeled
   tail estimate.
2. `vect_analyze_loop` chooses the main-loop `loop_vec_info` first. Only after
   that succeeds does it consider vector epilogues, and only under the
   `vect_epilogues` eligibility conditions (`param_vect_epilogues_nomask`,
   main-loop peeling for NITERS, innermost loop, no early break/SIMD UID, and a
   non-very-cheap cost model).
3. Each epilogue candidate is a separate `loop_vec_info`. For epilogue-vs-
   epilogue comparisons, `better_epilogue_loop_than_p` computes the known
   residual as `main_niters % main_vf`, estimates how many epilogue vectors are
   needed (rounding up for partial-vector candidates), and compares
   `epilogue_body_cost * expected_epilogue_iterations + epilogue_outside_cost`.
   The main-loop cost is common to those comparisons and is not included in
   that local comparison.

The key structural boundary is therefore confirmed: epilogue analysis cannot
rescue a main-loop mode that was rejected by its earlier main profitability
check. The main check charges scalar tail work because no vector epilogue has
yet been selected. Afterward GCC can select a cheaper vector epilogue among
eligible candidates, but the current flow does not revisit the main-loop
profitability decision with a combined main-vector + chosen-vector-epilogue +
remaining-scalar-tail estimate.

This is a plausible conservatism in the decision flow, not proof that the
current estimate is wrong. Scalar fallback code remains required for cases
the chosen vector epilogue does not cover, and branch/setup costs remain real.
For s112, the current main e32,m1 candidate has body cost 7, scalar iteration
cost 4, and scalar residual estimate 28. The loop trip count is 31,999, far
above either stock or Saturn threshold, so this case alone does not show a
changed main vectorization decision or performance opportunity. The generated
vector epilogue is evidence that a joint-strategy trace is possible, not that
28 should be replaced by its cost.

## Falsifiable next step

Before implementing a structural change, add a diagnostic-only trace for each
eligible main/epilogue pair with: main VF and vector body/prologue costs;
residual count; selected epilogue VF, body cost, estimated iterations and
outside cost; remaining scalar iterations and cost; and the current versus
combined strategy totals. Screen a small held-out set containing (a) no
vector epilogue, (b) a residual fully covered by a vector epilogue, and (c) a
residual with a scalar cleanup. A later candidate is justified only if the
combined estimate changes a decision, preserves scalar fallback charges, and
improves compiler decisions on multiple kernels. Keep `s112` a trace-only
case until correctness is re-established on target.

## Evidence identities

- GCC base revision: `1b306039ac49f8ad91ca71d3de3150a3c9fa792a`.
- `tree-vect-loop.cc` source snapshot SHA-256:
  `20f4108944b13b0d010ddb50834660fe4b83905103517d1f177a192015f7a276`.
- `tree-vectorizer.h` source snapshot SHA-256:
  `cf5a53a2da905604addceb8eebd848c2d32745d4a3928b9f8cd071a8df2dda16`.
- `tree-vectorizer.cc` source SHA-256:
  `5e30450fa7cff023c049b346571bddbd78bf1b184e2a8ab702e071d49cf81264`.
- Existing s112 cost trace audit:
  [`portable-tsvc-s112-cost-trace-audit-20261206.json`](portable-tsvc-s112-cost-trace-audit-20261206.json).

No compiler build, hardware worker, accepted platform artifact, or workload
result changed in this follow-up.

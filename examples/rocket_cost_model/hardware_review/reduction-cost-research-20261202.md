# Saturn reduction costing: source-grounded research note

**Scope.** Local analysis only, pinned to canonical repository `9f3e114831f1559e4aa7ea542c99a610cea0932f` and GCC `1b306039ac49f8ad91ca71d3de3150a3c9fa792a`. No compiler patch, build, hardware dispatch, or target timing was performed. The canonical checkout was left unchanged.

## Findings from existing evidence

1. **The reduction records have different meanings depending on algorithm and phase.** GCC's `vect_model_reduction_cost` can record fold-left work as `vec_to_scalar` in the vector body, where that record can represent a reduction-like operation for each vector. Ordinary horizontal reduction instead records vector work and extraction in the epilogue. The current `vec_to_scalar` unit cost is overloaded across these meanings; changing its global weight can either misprice a complete fold-left recurrence or double-count an ordinary reduction whose vector work is already represented. See `hardware_review/characterization/chia-followup-20261202/reduction-cost-context.json` and `hardware_review/parameters/vec_to_scalar.md`.

2. **The proposed reduction body record is not reached by the current exact reproducers.** For the separate `reduce_sum`, N=64 compiler trace, the scalable VF2 candidate has body cost 3, scalar iteration cost 2, prologue 4, epilogue 4, and no fold-left body record. That initial candidate passes; GCC later chooses a fixed-width V16QI SLP/VLS loop. It does not reproduce the historical 4/2/VF2 rejection, and the raw historical trace/compiler identity is unavailable. The historical discrepancy must remain unexplained. See `hardware_review/characterization/reduction-cost-repro-current-profile.json`.

3. **TSVC s31111 is a different decision and currently a codegen-null comparison.** Its helper loop trip count is 4 over 32 FP32 inputs. The loop vectorizer rejects the initial scalable VF4 candidate below a minimum profitable trip count of 6, and the next VF2 candidate at threshold 8. Later inlining/basic-block SLP nevertheless emits a reduction: stock and Saturn use identical normalized helper instructions (`e32,mf2`, VL2, two vector loads, `vfadd.vv`, `vfredusum.vs`, `vfmv.f.s`). The outer s31111 loop itself is not loop-vectorized; its inlined body processes 32 inputs through eight vector loads, seven vector adds, and one vector reduction each iteration. This is compile-only evidence, not timing. All roles have a QEMU functional oracle, but QEMU cycles are not performance data. See `hardware_review/characterization/s31111-current-profile-cost-trace-20261202.json` and `.../chia-followup-20261202/s31111-qemu-oracle.json`.

4. **The bypass is a useful codegen contrast, not evidence that bypass is faster.** For the helper, profitability-bypass emits `e32,m1` VL4 with extra setup/copy operations before the reduction, versus normal stock/Saturn `e32,mf2` VL2. The explicit intrinsic selector aliases the Saturn ELF. Since Saturn and stock compiler helper streams are identical, this kernel currently does not expose a Saturn cost-model treatment to compare, and the bypass's larger shape may pay more setup.

5. **The hardware rationale supports separating ordered recurrence, horizontal reduction, and scalar extraction.** Existing Saturn audit notes that ordered FP reduction carries an accumulator dependency through its sequenced work, while `vfmv.f.s`/`vmv.x.s` extraction follows the mask-unit scalar-result path and is not simply another FP arithmetic operation. Extraction work is forced to one selected element; it should not be scaled as if it processed all active lanes. These source observations establish distinct mechanisms, not GCC cost units or measured cycle counts. See `SATURN_DATA_MOVEMENT_COST_AUDIT.md` and `hardware_review/parameters/vec_to_scalar.md`.

6. **There are no Saturn target cycles for the available reduction probes.** The generic C reduction contract records a target pilot as pending and says hardware cycle semantics are unverified. The TSVC s31111 contract likewise has target execution pending. The latest s31111 image path was blocked before workload dispatch. Therefore there is no basis to calibrate reduction coefficients from the existing stride-176 scalar/vector result or to claim a reduction speedup.

## Model to test (hypothesis, not a calibrated cost equation)

Keep scalar and vector predictions on GCC's common abstract cost scale, but express different reduction structures separately. For an N-element reduction with element width E and selected active vector length V:

```text
unordered horizontal reduction:
  C_vec = C_seed(E, algorithm)
        + ceil(N / V) * C_accumulate(V, E, algorithm)
        + C_horizontal(V, E, algorithm)
        + C_extract(E)

ordered fold-left:
  C_vec = C_seed(E, algorithm)
        + ceil(N / V) * C_ordered_fold(V, E, algorithm)
        + C_return(E)

scalar reference:
  C_scalar = C_scalar_seed(E) + N * C_scalar_op(E, algorithm)
```

These terms are categories to expose and attribute, not assumed additive hardware-cycle formulas. In particular, `C_ordered_fold` must encode recurrence/dependency work and cannot be replaced with a horizontal-tree charge. `C_extract` is charged only when the selected lowering actually extracts a scalar result. GCC's actual cost regions and emitted lowering must decide which categories are already included; never append these terms to existing records blindly.

The short-vector profitability boundary follows from the fixed setup/finalization terms: vectorization is predicted only when `C_scalar - C_vec < 0` (equivalently, the vector per-element advantage amortizes seed, final reduction, and extraction). As N decreases, the fixed components dominate. V, E, algorithm, mask/predicate form, and final lowering are explicit inputs. V is the compiler's estimated candidate lane count where that is all GCC exposes; it must not be mislabeled runtime active VL.

## Narrow implementation proposal

Do **not** tune the global `vec_to_scalar` coefficient or implement the prior 4-to-3 proposal yet. The current traces do not establish that the intended body record participates in either motivating decision.

First make a single diagnostic trace on the separate mixed-reduction probe source-exact and record every reduction-related cost entry with: origin/algorithm (fold-left, horizontal, conditional, extract-last), region (body/prologue/epilogue), count, vector type/estimated lanes, and whether the target adjustment adds a typed transfer. This is a focused instrumentation change at the existing `vect_model_reduction_cost` to `add_stmt_cost` boundary. If the current GCC cost-record type cannot retain origin, a narrow metadata field or distinct statement-cost kind is required; avoid a broad vectorizer redesign.

Only if that trace shows an identifiable reduction-body record in the 4-unit candidate body should the next code change split the existing charge into replaceable seed/recurrence/return categories. Preserve aggregate cost at neutral defaults. Then use a one-GCC-unit perturbation on that eligible category to test the recorded profitability boundary. Keep ordinary epilogue horizontal-reduction and extraction entries unchanged. Re-run the cost trace and compare the actual final assembly; the initial loop gate changing is not sufficient if later SLP/fallback produces the same ELF.

## Falsifiable predictions and stop conditions

- **Reachability:** Instrumented trace either identifies the reduction record(s) among the mixed probe's four vector-inside units, or confirms that the earlier 4/2 gate cannot be attributed to this consumer. If no eligible body record is present, stop this proposal and do not perturb the cost.
- **Decision sensitivity:** With all else fixed, a one-unit reduction-only decrease moves the initial mixed-probe VF2 comparison from body/scalar `4/2` to `3/2` only if the reduction record is one of those four units. If the reported body cost does not move exactly as predicted, the cost plumbing hypothesis is falsified.
- **Final codegen:** If the initial gate changes but final vectorizer/SLP choice, normalized assembly, and ELF remain identical, the perturbation did not create a useful compiler treatment for that probe; do not schedule hardware based on the early gate alone.
- **Short-N behavior:** Across N values around the measured compiler threshold, a phase-aware model should change decisions only when the fixed seed/finalization terms cease to dominate. If the selected lowering has the same shape and decision boundary as the baseline across the grid, this formulation has not demonstrated decision value.
- **Hardware:** No performance-direction prediction is made until correctness-passing, byte-distinct reduction ELFs can be measured with the existing invocation-cycle collector. If normal stock and Saturn remain byte-identical, the Saturn model has no treatment to evaluate on that case.

## Minimal next experiment matrix

Use the existing compiler-kernel reduction probe first, varying only trip count around its traced profitability boundary (include short and amortized sizes), and retain the exact current FP mode/flags. Add an ordered reduction case only if its loop/IFN path reaches the intended body-cost hook. Capture scalar, normal stock, Saturn, and profitability-bypass roles, with actual vectorizer dumps, per-record phase/count attribution, disassembly, correctness, and ELF hashes. Reserve at least one larger N and one different reduction kernel as held-out checks. This is a local compiler experiment; target evaluation is justified only after it creates distinct, correctness-valid generated code.

## Evidence limitations

- Current cost traces are compiler diagnostics; the historical mismatch remains unresolved.
- s31111 correctness is QEMU-only and its stock/Saturn helper codegen is identical.
- No target reduction timing or reduction-specific cycle semantics are established.
- Saturn's sequencer and issue structure support a structural distinction between recurrence, horizontal work, and scalar return, but RTL pipeline/source facts do not directly specify GCC abstract costs.
- No claim is made that the current reduction model is globally wrong; only the shared `vec_to_scalar` abstraction is shown to conflate semantically different cost records.

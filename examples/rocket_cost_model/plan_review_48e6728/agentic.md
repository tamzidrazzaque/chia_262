# Independent review: agentic workflow and CHIA reuse

Reviewed `examples/rocket_cost_model/SATURN_COST_MODEL_PLAN.md` at commit `48e672860a1f02a2a204b5cda9abb5ce2c36c49c` in `<reviewed-repo>`.

Scope: existing infrastructure reuse, structural versus calibration iteration, provenance, and feasibility/dependencies for the first milestone. Read-only source/document inspection; no SSH, builds, tests, services, workers, or experiments were run. No repository files were changed.

## Verdict

No must-fix plan defect found in this scope. The plan is suitable for the proposed first controlled experiment. Missing implementation is explicitly declared at lines 3–5 and 321–322 and is not treated as a review finding.

The plan correctly avoids rebuilding CHIA: lines 80–88 reuse recovery and comparison paths, lines 136–157 extend compiler preparation and immutable artifacts, and lines 245–250 reuse the admitted hardware lane and bounded retry semantics. Existing `saturn_chia_tasks.py:59–101` already provides resource-scheduled preparation, transferable bundles, reconstruction, and measurement; `saturn_prepare_hook.py:27–80` connects the compiler build to validation and admitted workload packaging. These are credible extension points rather than a new scheduler requirement. CHIA's documented `ChiaFunction` asynchronous dispatch (`docs/concepts/overview.rst:22–37`) supports parallel preparation; retaining the physical-worker lease remains necessary.

The two rates at plan lines 258–278 are appropriate: reviewed structural patches belong in a slower author/review loop, while numeric proposals stay within a fixed representation. The current proposer really is a bounded numeric proposer (`saturn_feedback_proposer.py:121–140`); it should not become an arbitrary patch publisher. The plan explicitly preserves that boundary and requires one controlled experiment before autonomy. Independent model-development comparisons are deferred and supervised construction must be described as supervised (lines 293–297), so the plan does not confuse improved compiler modeling with an agent-search advantage.

The first milestone is feasible as a dependency chain: usable baseline and matched no-op build; one observed mechanism and diagnostic-to-measured-build correspondence; isolated reviewed structural build; predicted code effect and local correctness; timing readiness; pilot then predeclared screening/confirmation. Neither a second model nor comprehensive characterization is mandatory. Diagnostics and build support can overlap as stated at lines 314–317, while model selection still depends on actual mechanism evidence. A null or regression result counts as an experiment outcome.

## Optional clarifications

### P3: Start authoring provenance before Phase 5

**Location:** `examples/rocket_cost_model/SATURN_COST_MODEL_PLAN.md:268–272`, with the related claim gate at lines 293–297.

The plan already requires exact model/provider, request, response, rationale, supplied evidence, and selection history. However, that requirement appears under Phase 5, after the first structural patch and experiment; the intervention requirement appears only in later evaluation. If early structural development is eventually included in an agent-construction claim, records cannot be reconstructed reliably after the fact.

**Evidence:** `saturn_feedback_proposer.py:128–140` uses an ephemeral call and returns only validated proposal JSON; `saturn_adaptive_loop.py:280–302` records an evidence hash and admitted proposal, not a full call transcript. CHIA's optional Codex log is also not an exact-prompt archive: `chia/models/codex.py:624–625` truncates the user message to 500 characters, and `_format_prompt` at lines 454–457 includes separate system instructions. Existing logging alone should not be assumed to satisfy the new requirement.

**Minimal change:** Add a sentence near the Phase 1 experiment-record contract: “From the first agent-assisted structural authoring action, preserve private exact system/user requests and supplied evidence snapshots, raw responses including rejected attempts, provider/model/settings, and human edits/reviews/selection interventions, bound to patch and experiment identities; publish only sanitized summaries.” This strengthens future attribution without adding an autonomous framework prerequisite. It is optional for the deliberately bounded supervised compiler experiment, but necessary before claiming measured agent-construction value from those early actions.

### P3: Name the existing schema boundary in build support

**Location:** `examples/rocket_cost_model/SATURN_COST_MODEL_PLAN.md:136–157` and package table at line 309.

The plan correctly requests complete structural treatment identity and CHIA reuse. Naming the small set of adapters that currently assumes numeric edits would make this package easier to implement and review, especially when moving from one patched file to a reviewed multi-file model.

**Evidence:** `saturn_chia_tasks.py:62–65` validates only `changes` and `rationale`; `saturn_prepare_hook.py:29–30` explicitly reduces its proposal to those fields. `vector_cost_model.py:303–323` keys builds on a numeric proposal and changes a single shared `riscv.cc` under a build lock. `saturn_feedback_proposer.py:45–46` computes novelty from `BASE_COSTS`. These are current implementation constraints, not defects in a plan that explicitly says to extend them.

**Minimal change:** Add one build-support sentence naming a versioned treatment manifest carried through preparation, compiler snapshot, bundle, and measurement, and distinguish structural model identity from within-model numeric novelty. Extend existing task/build/artifact functions while retaining bounded legacy numeric validation. This would prevent a future implementation from silently dropping the very model identity that lines 145–147 already require.

No additional framework, tool server, cluster configuration, dependencies, or broad historical audit is needed to address either clarification.

# Saturn research charter

> Historical research charter. The active campaign closed at frozen iteration
> 009. This document preserves the original design intent; the closeout scope,
> final results, and reproducibility status are indexed in the repository-root
> `SATURN_RESEARCH_ARCHIVE.md`.

## 1. Research objective

Develop and evaluate a generalizable, agent-assisted, microarchitecture-informed GCC cost model for the existing Rocket + Saturn target. Improve real workload performance by making better compiler profitability and cost-driven code-generation decisions, and explain why those improvements occur. Establish what CHIA contributes to model discovery and calibration, not merely whether a hardware-aware model beats stock GCC.

The accepted hardware configuration is fixed for this campaign: FireSimREFV256D128RocketConfig, VLEN256, DLEN128, accepted AGFI and matching driver/platform. Compiler legality, correctness, protected artifacts and controlled comparisons are non-negotiable. The cost model itself is not fixed.

## 2. Document responsibilities

- This charter states durable research and engineering principles. Read it when starting or resuming a campaign, including after context compaction.
- SATURN_COST_MODEL_PLAN.md defines the technical roadmap, phases, hypotheses and evidence requirements. Keep it current without erasing historical results or restarting completed phases.
- SATURN_COORDINATION.md records live task ownership, worker state, blockers and next actions. Prefer verified current evidence over historical status text. Update it at meaningful transitions; do not make routine bookkeeping a research workstream.
- The user's latest explicit direction takes precedence over stale execution instructions. Never interpret a historical experiment as a standing instruction to repeat it.

## 3. Open cost-model design space

Treat existing patches, equations, parameters and interpretations as experimental hypotheses, not permanent constraints. Agents may add, remove, combine, replace or redefine cost categories and equations, with isolated versioned patches, review and correctness checks. Preserve reproducible baselines. The original 28 parameters and the newer memory coefficients are useful controls and efficient calibration interfaces, not limits on structural discovery.

Investigate the relevant mechanisms across arithmetic, contiguous/indexed/strided/segmented memory, reductions, permutations, scalar/vector transfers, width and execution-group demand, active VL and mixed-operation resource interactions. Memory is a priority, not an exclusive research scope. Choose the next mechanism by evidence, compiler reach and expected information gain. Do not wait for success in one mechanism before starting independent work on another.

Distinguish compile-time estimated lanes from runtime active VL, hardware service demand from elapsed latency, throughput from pipeline depth, and measured cycles from abstract GCC cost units. Account for dependencies, overlap, shared resources and startup/drain where supported. Prefer simple explanatory models; introduce complexity when evidence justifies it. Preserve ordinary Rocket and unrelated target behavior; separately review changes in generic vectorizer code and broader compiler policy.

## 4. Reuse the knowledge base

Start from the existing RTL and GCC source audits, 28-parameter reviews, characterization index, custom C microbenchmarks, compiler traces, model patches and experimental records. Reuse evidence with its original scope and limitations. Do not convert hot microbenchmark cycles directly into GCC cost coefficients or infer application hotness from static assembly. Prior measurements are evidence; their interpretations remain revisable.

Do not repeat completed characterization unless testing a concrete reproducibility concern, resolving an uncertainty or distinguishing competing hypotheses. Use additional microbenchmarks when they answer a specific question, and keep results reusable for subsequent agents. Do not require a comprehensive characterization suite before testing an independently justified model component.

## 5. Research iteration

For each promising mechanism:

1. Identify a real GCC cost consumer and a compiler decision or code-generation limitation worth investigating.
2. Inspect relevant hardware evidence, compiler cost traces, source and emitted code; identify missing information and alternative explanations.
3. Generate a falsifiable hypothesis with a predicted cost, decision/code change, performance direction and limitations. Use CHIA to discover and challenge hypotheses, not only to tune parameters.
4. Implement a narrow, isolated, reviewed structural patch or a parameter profile. Reuse a working compiler for coefficient-only changes. Screen locally and retain meaningful assembly differences, including VF, LMUL, SLP, reduction strategy, guards and instruction selection.
5. Establish correctness with appropriate independent references or established tolerances. Measure distinct, correctness-ready implementations on the accepted target under matched conditions.
6. Compare predicted and observed outcomes. Feed success, regression, unchanged code, correctness failure and uncertainty back into subsequent CHIA proposals. Never manufacture a cycle result for a failed experiment.
7. Retain useful results, revise the model, or move to a higher-information hypothesis.

Structural iteration changes the representation; calibration iteration tunes values within that representation. Both remain active. A real proposal-to-reviewed-implementation-to-target-evaluation-to-follow-up iteration is a near-term milestone. A proposal-only call or a numerical profile applied to a pre-existing patch is not proof of autonomous structural model construction. Record model identity, evidence, proposals, interventions and reviewer contributions accurately.

## 6. Workload and evaluation strategy

Use custom C kernels to isolate hardware mechanisms and compiler decision boundaries. Use TSVC-RVV as a primary calibration workload once target execution and measurement are validated, with complementary custom kernels for short trip counts, FP64, integer and other poorly represented mechanisms. If the full harness repeatedly fails, consider extracting selected kernels into the established generic C lane under a separately documented source/measurement contract; do not call such results full-suite measurements.

Compare scalar, stock RVV, Saturn-aware variants, profitability-bypass controls and audited explicit RVV alternatives as relevant. Bypass is a capability/decision control, not proof of profitability. Intrinsic implementations may change algorithm or loop organization and are not an optimality oracle. Examine assembly, not just vectorization report counts. Vary trip count, access pattern and data type to expose boundaries. Avoid overfitting to one kernel or one input.

Reserve calibration and held-out kernels/inputs before tuning; freeze model selection before held-out evaluation. Keep NAB and other applications for independent validation after kernel-level progress. Preserve prior SPEC evidence; do not restart MCF or Cactu campaigns without a new research justification. NAB may be revisited with a fresh matched epoch if useful and readily admissible.

Use comparable experimental budgets and measurement protocols for stock GCC, the original numerical-only search, manually designed hardware-informed models, agent-driven structural development and calibrated models. Include a deterministic calibration baseline where appropriate. Separate benefits of model representation from benefits of agent search. Report regressions, uncertainty and limited scope, not just best observed speedups.

## 7. Engineering principles: rigor proportional to the experiment

- Protect the accepted platform, hardware artifacts, credentials, licensed inputs and unrelated work. Never bypass correctness, worker exclusivity or platform integrity checks.
- Prefer the shortest safe path from hypothesis to evidence. Infrastructure supports research; it is not the research objective. Reuse existing working execution and compiler paths rather than inventing parallel frameworks.
- Record source, patch, compiler/build, profile, executable, input, workload, platform and timing identities appropriate to the comparison. Avoid duplicating checks that already establish the same property.
- Missing historical binaries need not block new research. Build all comparison variants under matched conditions using a working compiler, give them a new epoch and validate them. Do not mislabel them as historical reproductions.
- Deduplicate genuinely equivalent measured implementations when the full treatment permits it; do not assume matching source-level decisions imply identical code. Batch independent cases when safe. Retain per-case status and avoid discarding valid independent cases solely because another fails, unless measurement integrity is compromised.
- Use target cycles with a verified measurement boundary; QEMU is functional validation only. Whole-boot cycles, manager log growth and host CPU activity are not workload performance or guest progress.
- An initial controlled pilot is sufficient to motivate follow-up, not to claim statistical confirmation. Repeat promising or genuinely inconclusive comparisons with declared controls and uncertainty. Do not retry incorrect outputs until a lucky pass appears.
- Preserve negative results. Distinguish infrastructure failure, compiler build failure, no code change, functional failure and valid performance regression.
- When blocked, identify the smallest actionable cause, bound recovery effort, and pursue independent research. If a guest has conclusively panicked before launch, use the authorized coordinator and reviewed exact-task cleanup procedure to preserve evidence and reclaim the worker; do not wait merely because the simulator process remains alive. Do not modify frozen hardware artifacts to rescue an experiment.

## 8. Agent and resource management

Use focused subagents actively when independent research benefits from parallelism: RTL/microarchitecture investigation, GCC consumer analysis, experiment design, result interpretation, alternate hypotheses, implementation, correctness review and critical independent review. Ask agents to challenge assumptions, not merely confirm a proposed conclusion. Give each a defined task, relevant prior evidence and an actionable deliverable. Avoid redundant investigations and unnecessary context duplication, not meaningful agent creation.

Use both compatible FireSim workers for independent admitted experiments when available. Only the designated hardware coordinator may dispatch or change worker state; maintain one exclusive task per worker, with fresh preflight and postflight. Local compiler work and model research should continue while hardware jobs run. Do not launch experiments merely to occupy workers.

Monitor storage periodically, place bulky experimental artifacts in suitable scratch storage, preserve research records and avoid unapproved deletion. Reuse existing CHIA/Codex environments when practical; separate reasoning and hardware operations logically even when their runtimes share a host.

## 9. Definition of meaningful progress

Prioritize new target measurements, independently validated compiler decisions, falsifiable structural models, resolved scientific uncertainty and actual CHIA feedback iterations. A good milestone changes what we know, what the compiler can model, or how well the workload performs. A failed hypothesis is meaningful progress when it is well tested. Bookkeeping, receipt plumbing and successful compilation alone are not performance evidence.

Publish concise milestones with evidence, limitations, next decisions and reproducible artifacts on the canonical branch. Preserve the current roadmap and coordination state without turning each progress update into a new audit. Continue autonomously on independent tasks; ask the user only for decisions that genuinely require their authorization or change the research scope.

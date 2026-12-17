# Agentic optimization methodology

This summarizes the workflow represented by the committed artifacts. It distinguishes deterministic automation from human-assisted interpretation.

## Research loop

1. **Baseline:** record stock GCC, flags, workload inputs, compiler diagnostics, assembly and correctness oracle. Keep GCC cost units separate from cycles.
2. **Hardware evidence:** inspect Rocket/Saturn RTL and platform parameters; document service paths, widths and uncertainties.
3. **Compiler reachability:** locate the GCC cost consumer and identify available metadata and already-accounted terms.
4. **Characterization:** use ordinary C for auto-vectorization decisions; use assembly probes only for architecture characterization. Preserve sources, flags, disassembly, wrappers and scope.
5. **Proposal:** provide CHIA versioned context, prior positive and negative evidence, schemas, current model and novelty registry.
6. **Candidate screen:** reject invalid or duplicate proposals; render an immutable profile, compile, inspect cost traces/vectorization reports/normalized instructions, and run the relevant full correctness oracle.
7. **Target evaluation:** measure only admitted, correctness-passing, distinct variants. Record target/image/compiler/profile hashes, role order, cycles, known-work gates, progress and cleanup status.
8. **Feedback:** classify improvements, neutrality, regressions, invalidity and uncertainty; feed the evidence to CHIA. Identical code is not optimization progress.
9. **Freeze:** freeze one integrated model and compare all selected cases to the same external stock compiler. Report neutral and regressed cases.

## Automated versus assisted

Scripts implement profile rendering, build and role packaging, manifest hashing, correctness checks, admission gates, target measurement, watchdog monitoring, result parsing, code-difference analysis and final CSV/chart generation. Entry points include `saturn_structural_proposal.py`, `saturn_search_loop.py`, `saturn_adaptive_loop.py`, `saturn_paired_campaign.py`, `saturn_manager_contract.py`, and `integrated-rocket-saturn-campaign-20261208/scripts/`.

Researchers/agents select evidence scope, inspect RTL/compiler source, critique hypotheses, review proposals and interpret code/performance differences. CHIA does not establish correctness or measurement validity. Proposal schemas and representative prompts, reviews and feedback packets are preserved in campaign iteration and characterization records.

## Reusing the recipe on another processor

Replace target RTL/platform and compiler backend, but keep the evidence discipline. Establish an unchanged baseline, trace a cost consumer to a hardware mechanism, version formulas and coefficients, make a falsifiable codegen prediction, reject duplicate binaries, and use independent correctness and hardware gates. Balance workload families to avoid correlated microbenchmarks dominating. Keep negative findings as first-class feedback.

See [optimization history](SATURN_OPTIMIZATION_HISTORY.md), the immutable [campaign iterations](../../integrated-rocket-saturn-campaign-20261208/iterations/), the [preserved raw CHIA outputs](research_archive/raw-chia-outputs/README.md), and the [scratch-branch patch archive](research_archive/scratch-branch-history/README.md).

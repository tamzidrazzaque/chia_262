# Rocket + Saturn cost-model project overview

## Question

Can GCC's RISC-V auto-vectorization profitability model better reflect the Rocket scalar core and Saturn vector unit closely enough to improve real ordinary-C workload performance without sacrificing correctness?

The research combined hardware RTL inspection, compiler-cost analysis, controlled microbenchmarks, CHIA-generated structural proposals, cost-profile experiments, compiler code-generation review, correctness screening and FireSim evaluation. Explicit-assembly probes informed architecture understanding but were not counted as auto-vectorization wins.

## Final finding

Frozen i009 improved the family-balanced geometric mean by 1.332x over external stock GCC across six workload families. The case-weighted geometric mean was 1.454x across 21 valid rows, with ten improved, ten neutral within ±1%, and one regressed. TSVC s122 was excluded because stock GCC failed the fixed correctness oracle. These are single-pair observations, not repeated-sample confidence estimates. The improvement was concentrated in integer DIV/REM, strided memory and some portable TSVC cases. Floating-point and reduction workloads were effectively neutral. The detailed per-case CSV and scope are authoritative.

## Components

- GCC implementation, candidate profiles and source provenance: [candidate README](candidates/saturn-comprehensive-v2/README.md)
- Setup and frozen profile: [reproduction guide](SATURN_REPRODUCTION_GUIDE.md)
- Scientific findings and formulas: [architectural findings](SATURN_ARCHITECTURAL_FINDINGS.md)
- CHIA and human-assisted workflow: [agentic methodology](SATURN_AGENTIC_METHODOLOGY.md)
- History and rejected candidates: [optimization history](SATURN_OPTIMIZATION_HISTORY.md)
- Final evaluation: [i009 evaluation report](../../integrated-rocket-saturn-campaign-20261208/final-i009-evaluation-status.md)

## Reproduction entry points

For a fresh clone start with [SATURN_REPRODUCTION_GUIDE.md](SATURN_REPRODUCTION_GUIDE.md). It distinguishes Git-reproducible local steps from steps requiring authorized FireSim access and external platform artifacts. Fixed benchmark configurations and role manifests are under `../../integrated-rocket-saturn-campaign-20261208/` and `microbench/generic_c_lane_v1/`.

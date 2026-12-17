# Rocket + Saturn research archive

This is the durable entry point for the Rocket + Saturn GCC auto-vectorization cost-model project. The campaign is closed at frozen iteration 009. The repository contains source changes, profiles, benchmark contracts, correctness records, admitted FireSim measurements, and the final stock-versus-i009 evaluation. No further optimization or benchmarking is part of this archive closeout.

## Start here

- [Project overview](examples/rocket_cost_model/SATURN_RESEARCH_OVERVIEW.md)
- [Quick start](examples/rocket_cost_model/SATURN_REPRODUCTION_GUIDE.md#quick-start)
- [Environment and setup](examples/rocket_cost_model/SATURN_REPRODUCTION_GUIDE.md)
- [Agentic optimization methodology](examples/rocket_cost_model/SATURN_AGENTIC_METHODOLOGY.md)
- [Architectural findings](examples/rocket_cost_model/SATURN_ARCHITECTURAL_FINDINGS.md)
- [Compiler implementation and frozen patch](examples/rocket_cost_model/candidates/saturn-comprehensive-v2/README.md)
- [Preserved portable TSVC_2 source and license](examples/rocket_cost_model/third_party/TSVC_2/README.md)
- [Benchmark suite and evaluation protocol](integrated-rocket-saturn-campaign-20261208/README.md)
- [Optimization history](examples/rocket_cost_model/SATURN_OPTIMIZATION_HISTORY.md)
- [Final results](integrated-rocket-saturn-campaign-20261208/final-i009-evaluation-status.md)
- [CSV results](integrated-rocket-saturn-campaign-20261208/performance-results.csv)
- [Known limitations and future work](examples/rocket_cost_model/SATURN_KNOWN_LIMITATIONS.md)
- [Preservation and external-artifact manifest](examples/rocket_cost_model/SATURN_PRESERVATION_MANIFEST.md)
- [Archive validation record](examples/rocket_cost_model/SATURN_ARCHIVE_VALIDATION.md)

The original live-research charter is preserved at [SATURN_RESEARCH_CHARTER.md](examples/rocket_cost_model/SATURN_RESEARCH_CHARTER.md) as a historical document. Its open-ended optimization instructions are superseded for this completed campaign by the frozen i009 evaluation and this archive's closeout scope.

## Frozen evaluation identity

The final candidate is GCC 15.1.0 at parent revision `1b306039ac49f8ad91ca71d3de3150a3c9fa792a`. The final profile is `rocket-saturn-integrated-memory-joint-entry16-load2-store0-v1` (SHA-256 `89fbe0839ca8722ea41abe1524209bfc777440f19428534879d8f4c7342da6b2`). The accepted target was FireSim Saturn, VLEN 256, DLEN 128, AGFI `agfi-012e92467d7d2149a`. The fixed suite has 22 configurations: 21 valid matched stock/i009 observations and s122 excluded after stock correctness failure. Each valid case has one paired target sample; see the report for measurement coverage and geometric means.

## Archival boundary

Portable source, scripts, profiles, sanitized JSON evidence, CSV and figure are in Git. Credentials, private manager/worker configuration, licensed SPEC inputs, bulky generated compilers, guest disk images and private raw transport logs are excluded. Recovery steps and known gaps are documented. SPEC work is preparation-only and has no FireSim cycle results in this archive.

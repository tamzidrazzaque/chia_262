# Optimization history

The durable chronological record is the immutable campaign material, not a retrospective reconstruction. This index summarizes decisions and points to the actual records.

## From stock behavior to integrated V2

The work began with GCC RISC-V/RVV cost behavior and a 28-parameter review. RTL analysis separated Rocket scalar execution from Saturn vector service, including sequential vector DIV/REM and the VLEN/DLEN distinction. FP operation classes, memory service, indexed/segmented access, loop control and startup hypotheses were progressively represented in GCC hooks and profiles. Microbenchmarks established reachability; ordinary-C kernels exercised compiler decisions.

Campaign iterations 001–009 document the progression to i009. Iterations 011, 012 and 014 are retained as later experimental screens, not the selected profile; their results are not mixed into i009.

## Selection of i009

i009 retained `int_div_element=4` and combined selected direct-strided settings: entry 8→16, load request 1→2, store request 1→0. The exact profile is hash-pinned in the evaluation report. The fixed 22-case suite was evaluated against one external stock GCC configuration.

## Negative results and cautions

- Disabling DIV element cost restored stock-like vector division in probes and was not selected.
- Several FP changes altered estimated costs without changing decisions or assembly.
- The FMA probe contracted and did not establish that its independent cost parameter affected profitability.
- Scalar-IV/backedge corrections regressed trip-count boundaries; i009 leaves them disabled.
- Contiguous store beat cost changed some compiler screens but did not establish a general performance claim.
- Segmented NF2 residual accounting reached a cost consumer but left tested assembly unchanged.
- Duplicate, invalid, uncompiled, compiler-only and correctness-only attempts are not completed hardware optimization iterations.

Exact proposals, reviews, profiles and evidence remain under `integrated-rocket-saturn-campaign-20261208/iterations/`, `candidates/`, `proposals/` and `hardware_review/characterization/`. Registry v54/v55 and round23/24 receipts are part of this closeout. Do not infer performance where a record only establishes codegen or local correctness.

## SPEC follow-on

MCF, NAB and LBM were prepared and locally validated for supplementary application coverage, but this archive contains no paired FireSim SPEC cycles. The SPEC lane was closed before target measurements. No SPEC speedup is claimed; licensed inputs and proprietary assets are not archived.

# Review of the CHIA memory proposal

Proposal: `structural-proposal.json` (`saturn-struct-20261201t155636z-03a1b084`), generated through the existing proposal-only CHIA/Codex path on 2026-12-01. The supplemental evidence manifest and each artifact were SHA-256 checked before the model call. This output is a proposal, not an accepted compiler change.

## What is sound

- It keeps setup and per-element demand separate and does not turn measured cycles into GCC cost units.
- It correctly treats the x4 direct-strided setting as an uncalibrated sensitivity rather than a coefficient recommendation.
- It proposes a falsifiable scalar/vector crossover experiment and keeps build, correctness, codegen, and hardware gates unset.
- It retains the pinned target and scalable RVV semantics.

## Required correction before implementation

The phrase “active indexed elements” must mean only an explicitly computed *compiler estimate* at the cost site. GCC's native IFN cost arms currently use `cnunits = vect_nunits_for_cost(vectype)`, an estimated full-width lane count; final active VL and mask population are not available there. The model must not imply that GCC can price runtime active VL or actual mask density. For the first ablation, retain `cnunits` and test a per-operation setup term plus a separately named per-estimated-lane request term. Any short-trip crossover must be tied to the actual vectorizer runtime/static profitability thresholds, not an assumed dynamic VL.

The new scalar-controlled target results support distinguishing contiguous, direct-strided, indexed, scalar, and segmented mechanisms. They do not establish that direct-strided and indexed paths have equal service cost, or that the scalar path is a valid cycle-for-cycle replacement: the suite is hot-address, single-result, one boot, and the scalar and vector paths use different hardware routes. Therefore do not fold direct-strided into this indexed proposal. Keep the existing Saturn-only direct-strided category prototype as a separate local ablation; its multiplier 1 is neutral, and x4 is only an aggressive sensitivity. Compare cost records, decisions, generated code, and correctness before selecting either mechanism for application timing.

## Decision

Retain this CHIA output as an agent-generated hypothesis with these review constraints. It is not ready to patch GCC or enter the FireSim workload lane. The immediate compiler task is an isolated local cost/codegen comparison that separately evaluates the indexed setup/request split and the direct-strided request category, with `cnunits` preserved and no cycle-to-cost conversion.

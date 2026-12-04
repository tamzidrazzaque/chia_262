# CHIA follow-up review — direct-strided request cost

## Proposal identity

- Proposal: chia-proposal-20261204t014448z-4bbc93ad.json
- SHA-256: df654761a26f97c27131ee1eedaebcd9c071453013ed94b4fe884700298cb84f
- Model: gpt-6-sol, high reasoning effort, using the existing CHIA proposer runtime.
- Prior-evaluation input: SHA-256 50cf79065ebc9263f71f245d3a2edbecfb60b9241e6a8685c872a0ffd32b94dc.
- No compiler or hardware state changed as part of proposal generation.

## Review

CHIA assessed its previous direct-strided request-cost prediction as confirmed
for the narrow stride-176 N=8/16/32 probe. The two correctness-passing target
boots show lower raw cycles for the scalar request=2 ELF than the request=1
vector parent at those cases. The proposal correctly retains the unverified
rdcycle semantics and hot-cache scope, and does not convert cycles into GCC
cost units.

The proposed intervention is still the previously explored numeric selection
of request cost 2. This proposal records CHIA's assessment and promotes that
value to an explicit held-out test; it is not a new cost abstraction, patch, or
validated global coefficient. The proposal labels the mechanism
indexed-strided-memory, although its intervention and supporting code path
are specifically **direct-strided**. It cites no indexed-load evidence for
this choice, so the review narrows its scope to direct-strided accesses only.

The independent local holdout screen now reaches new compiler decisions at
64-byte and 512-byte strides and with one versus two strided loads. With
request=2, GCC scalarizes all nine kernels; request=1 vectorizes all nine. The
cost trace adds 8 GCC units per direct-strided operation in this tested mode,
regardless of stride. This is useful compiler-boundary evidence, but it does
not resolve the target performance question. The fixed bundle has not yet run
on Saturn.

## Decision and next feedback

Accept as a bounded numeric confirmation and experimental direction, not as a
performance claim or final coefficient choice. Run the exact local holdout
bundle on the accepted target only after fresh platform admission. Compare raw
cycles and correctness by kernel, preserving the target-counter caveat. The
cross-stride cases determine whether request=2's scalarization result
generalizes beyond stride 176; the two-load cases test whether the per-op
charge becomes too aggressive as operation count grows.

After those measurements, ask CHIA to choose among (a) retaining one shared
direct-strided request value, (b) introducing a narrowly scoped distinction
only if repeated target evidence supports it, or (c) rejecting the numeric
change. A request for another boot without a new code/correctness/performance
discriminator is not an acceptable follow-up. Keep indexed costing separate.

The coordinator-composed request=2 plus DIV element=4 profile remains an
exploratory profile. Its two component interventions have target evidence in
separate kernels; no mixed-loop resource interaction or application-level
improvement has been measured. Do not call it a CHIA-authored integrated
proposal.

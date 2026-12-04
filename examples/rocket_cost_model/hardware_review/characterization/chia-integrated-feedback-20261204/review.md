# CHIA follow-up review (Dec 4, 2026)

Proposal: `saturn-proposal-20261204t060519z-a4c424a4`.

CHIA generated a **numeric**, falsifiable follow-up: test direct-strided entry
cost 8 on unseen source/trip-count/stride cases, keeping request=1 and issue=0
fixed. It used the new one-boot entry-cost target result and the matching
compiler screen. Its predicted codegen change and performance direction are
clear, and it correctly states that the calibration cases are in-sample and
`rdcycle` semantics remain unverified. This is more useful than a
measurement-only proposal.

The proposal is not ready for the numeric queue without a small schema/source
review. It calls the parameter `entry_cost` rather than the exact compiler
parameter `riscv-saturn-direct-strided-entry-cost`; keep the raw CHIA output
unchanged and require exact-name mapping before build preparation. It cites
the direct-strided evidence only (indices 0 and 1) and does not use the
supplied DIV/REM or reduction measurements to revise an integrated model.
That is acceptable for this direct-strided holdout, but this proposal must not
be described as an integrated or structural model change.

The coordinator separately composed `saturn-integrated-profile-v2` from the
reachable entry coefficient and the independently tested DIV/REM element
coefficient. That composition is manual, not CHIA-authored. The four-cell
factorial local build shows independent attribution on separate kernels and
an unchanged reduction sentinel. It does not establish an interaction or
target performance of the combined profile. CHIA should receive that result
and the eventual held-out target outcomes in its next proposal cycle, with a
concrete request to accept/reject/revise the two-term profile or propose a
reachable structural extension; it should not be prompted to rediscover the
same entry=8 hypothesis.

The exact proposal and source evidence hashes are retained in the proposal
record and
[`chia-next-integrated-feedback-20261204.json`](../chia-next-integrated-feedback-20261204.json).

# CHIA integrated evidence follow-up (2026-12-04)

CHIA emitted `saturn-proposal-20261204t135140z-80f4c021` using `gpt-6-sol`
with high reasoning effort. The schema and lifecycle record validate. The
exact proposal JSON is preserved beside this note; its SHA-256 is
`fad6dd69dc232d1f1c64a99ff2970af69c7788741bb760855950df2b88c60876`.
Its supplemental evidence manifest is
`chia-integrated-feedback-20261204.json` (SHA-256
`cb0045fcb6a9ff5621a6d630570c8ae19830c93761454421ff2f1b61a29e56f0`), and
the integrated-profile local matrix is
`integrated-profile-v2-local-matrix-20261204.json` (SHA-256
`d6c1eb893b1e252c5f5376d3c5f62bfb25d0aa7f9aa44a59156d831f8d69467b`).

## What CHIA concluded

The proposal assesses the preceding DIV/REM prediction as confirmed for the
selected N=8 u32 division case, while retaining the counter-semantics,
operand-distribution, and incomplete-N=256 limits. It then proposes a numeric
entry-cost value of 8 for the existing direct-strided prologue coefficient.
Its predicted local effect is the already-screened boundary: `rw176` N=24
scalarizes and N=48 remains vectorized, while direct-store cases and the
DIV/reduction sentinels do not change.

This is a numeric calibration proposal, not a new structural representation.
The evidence makes it a reasonable bounded experiment: entry=1 is codegen
identical to parent; entry=8 crosses a reachable N=24 profitability boundary;
and the prior request-cost contrast supports investigating fixed entry cost
separately. The request-cost timing does not itself measure entry=8, and its
hot-cache scale and the unfinished `rdcycle` audit prevent calling the
performance prediction confirmed.

## Decision and falsification

Use the existing fixed `direct-strided-entry-holdout-v1` bundle for one fresh
matched parent/entry=8 target pilot only after a fresh worker preflight and the
reviewed image/task gates pass. The bundle tests held-out N=24/48 and includes
scalar, parent, and entry=8; stock aliases parent and must not be duplicated.
The local candidate passes QEMU at VLEN=128/256. No binary rebuild is needed.

The target result is exploratory until counter scale/completion controls are
independently satisfied. Preserve raw cycles, each sample, boot identity,
full-array correctness, and clean shutdown. Reject the proposal's performance
prediction if the candidate fails correctness, if its N=24/N=48 code shape
does not match the predicted boundary, or if valid repeated target samples do
not favor entry=8 on N=24. Do not generalize from this hot-memory kernel to
applications without later workload evidence. The four-profile matrix's
component kernels are independent and their integrated ELFs alias the
single-component ELFs; that is composition, not a mixed-mechanism interaction.

## Evidence binding

The supplemental packet contains the DIV/REM repeat, direct-strided two-boot
repeat, local entry sensitivity screen, integrated-profile matrix, and prior
CHIA entry feedback. The exact paths and content hashes are recorded in the
manifest. Failed MCF guest attempts, QEMU timing, and s114 correctness failures
are not presented as performance data.

The proposer initially rejected an absolute manifest path by design; the
successful call used the repo-relative manifest. No hardware state changed as
part of proposal generation or review.

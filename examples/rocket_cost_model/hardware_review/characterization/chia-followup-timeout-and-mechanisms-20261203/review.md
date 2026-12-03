# CHIA follow-up proposal review (2026-12-03)

## Inputs and identity

- Model: `gpt-6-sol`, using the existing private CHIA Codex proposer runtime.
- Supplemental evidence manifest:
  `../chia-evidence-timeout-and-mechanisms-20261203.json`, SHA-256
  `a8e42941b3eb78b8c89b0ea4e88875a3fb99b2bf7d6271100b2cbd2ed64b364d`.
- Accepted proposal record:
  [`saturn-proposal-20261203t231632z-14d7f642.json`](saturn-proposal-20261203t231632z-14d7f642.json),
  SHA-256 `64826f9ab1dd1103bf5cb6cbf6fca922d4a3af01e9bbfd4df08114d183e70e63`.
- No compiler source, coefficients, guest, image, or worker state changed.

## What CHIA concluded

CHIA chose a measurement-only follow-up: trace the existing NAB indexed-load
guard for the test input, and establish whether the V3 versus width-only
threshold difference is actually exercised. The proposal cites the new
two-boot stride-176 result, but explicitly says it is a different memory path
and must not set indexed-memory costs. It carries the result's hot-cache and
unverified-counter limitations forward. This is a reasonable way to avoid
transferring scalar-versus-direct-strided timing into indexed costing.

The proposal's specific prediction is that the V3 guard change matters only if
an invocation falls in the differing threshold interval; if no such invocation
occurs, the observed static code delta is not a plausible explanation for NAB
runtime. This remains a proposal: it has no implementation, correctness, or
hardware gate passed. Its guard-range claim must be checked against the bound
compiler dump and branch semantics before instrumentation is built.

## Feedback-loop validation finding

The first two CHIA calls returned evidence indices that cited seed evidence
only, despite receiving the hash-bound supplement. The proposal lane rejected
both before writing records. The packet was clarified to provide an explicit
zero-based list of new evidence with a mapping to the full bound catalog; the
third call cited the direct-strided repeat and stated why it does not justify
indexed-cost changes. The proposer now fails closed if a draft cites an index
outside the supplied supplemental set.

Focused proposer tests pass (48 tests). Preserve the rejected drafts only as a
process lesson; do not treat them as hypotheses or count them as completed
iterations. The accepted record is still only a human-reviewable hypothesis,
not evidence of an optimization.

## Next validation

1. Verify the claimed V3/width-only guard interval using the saved full NAB
   compiler dump, exact comparison instruction, and branch predicate.
2. Determine whether the relevant NAB test input reaches that guard and at
   what lengths using existing profiling/instrumentation paths. Keep this
   profiling binary separate from performance binaries.
3. If reachable, perform the narrow local trace and correctness check. If it is
   not reachable, reject this proposal and ask CHIA to use the new hardware
   evidence on an actually exercised kernel/decision.
4. Do not change indexed or direct-strided coefficients from the current
   evidence alone. A later candidate needs a changed executable, correctness,
   and a short target-cycle result before it is called a cost-model improvement.

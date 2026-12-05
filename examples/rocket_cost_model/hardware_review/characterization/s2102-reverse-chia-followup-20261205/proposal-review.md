# Review: CHIA s2102 reverse-run follow-up

## Decision

Accept CHIA's proposal as a **bounded correctness-only diagnostic**. Do not use
it as performance feedback, a compiler change, or evidence for a global
direct-strided store coefficient.

## What the proposal gets right

- It treats the new exact-ELF failure as a correctness failure and declines to
  tune from the earlier attractive cycle contrast.
- It cites both the prior worker-1 pass and the reverse-order worker-2 failure,
  and notes that the common-request term cancels in the current decision
  arithmetic.
- It asks for a new case that adds information: run the same candidate first
  on worker 1 and require the full 100-sweep oracle, progress protocol, and
  successful process exit.

## Limits and execution gate

One more worker-1 run cannot by itself distinguish process order, worker,
rootfs/image, or intermittent platform effects. The observed matrix is
currently worker 1 / candidate second / pass versus worker 2 / candidate first
/ failure. A worker-1 candidate-first result fills one cell; preserve it as a
correctness discriminator only.

Worker 1's first fresh preflight failed the exact source-status check because
the completed s2102 scale sample001 descriptor was not in the retention set;
the other pinned source revisions match, and the other observed IDs are
already retained. Its prior stage plan, image receipt, descriptor receipt, and
successful result bind this exact ID to a consumed stage. A retention-only
entry plus an adjacent-ID rejection test was added. The isolated verifier
package with that exact update now passes fresh preflight: worker 1 is idle,
the accepted AGFI/driver match, and there is no reservation. This permits
source checking and a new separately named stage only; it does not permit
reuse of the old stage.

## Evidence and provenance

- CHIA model: `gpt-6-sol`, high reasoning; generated record
  `saturn-proposal-20261205t212132z-3859bb58.json`.
- Proposal SHA-256:
  `d849859091092a5f9459ad16d22a8ac32b8a1573245b41acdb7e1b6b716eabb2`.
- Hash-bound evidence manifest:
  `proposal-evidence.json`, SHA-256
  `cdb5f5f9c7aedc8ce3b06f2832309413eb51b69b7b0399ca9a71cf20f8bc6edb`.
- The proposal was schema-validated. It changes no compiler coefficient or
  source and authorized no hardware operation.

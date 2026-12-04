# CHIA follow-up review — held-out direct-strided boundary

## Identity

- Proposal: `saturn-proposal-20261204t022535z-c6b0895f`
- SHA-256: `642e04b78b2e7297b12500978bb5c0ab580058af51e69c5c7fecdac1c023b09b`
- Model: `gpt-6-sol`, high reasoning effort
- Supplemental input manifest: `evidence-manifest-v3.json`
- Manifest SHA-256: `ffe3b0ad59809d3f50d8a1e7b9ce1cf2af862bcaa3100f36750968bee594bafe`

## Assessment

This is a concrete numeric proposal: test direct-strided request cost 1 versus
2. It correctly connects the prior stride-176 hardware ordering with the new
compiler-only holdout, records the precise GCC-unit deltas, and does not equate
those units with cycles. It proposes keeping scalar and stock roles as controls
and requires full-output correctness. The proposed target batch is actionable
and should use the already built exact bundle, subject to fresh admission.

The nine held-out kernels change from vector to scalar locally at request=2,
including 64- and 512-byte strides, but no held-out Saturn timing exists yet.
Thus the proposal's `improve` direction remains a prediction. Any failed role
or counter/correctness gate must be retained without timing interpretation.

CHIA labels the mechanism `indexed-strided-memory`. That is the wrong taxonomy:
the compiler patch and measurements concern direct-strided `vlse`/`vsse`
operations, while GCC's indexed setup cost path is separate and has no support
from this evidence. Preserve the raw proposal unchanged; interpret its numeric
intervention as direct-strided only. The proposer now has a distinct
`direct-strided-memory` mechanism value and an explicit instruction not to
transfer evidence between direct-strided and indexed memory.

The coordinator-composed request=2 plus DIV/REM element=4 profile remains a
separate exploratory evaluation matrix. This CHIA proposal did not author that
composite and does not show a memory/DIV interaction. Do not change the global
compiler default from this proposal alone. The next CHIA feedback should
consume the held-out target result and explicitly retain, revise, or reject
request=2. If target admission or counter validity fails, report the blocker
and do not fabricate a performance conclusion.

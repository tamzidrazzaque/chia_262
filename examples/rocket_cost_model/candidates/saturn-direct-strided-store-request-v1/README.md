# Saturn direct-strided store request split (CHIA proposal)

This candidate implements CHIA's corrected structural proposal to separate the
GCC cost for direct-strided vector stores from the existing load request cost.
The original CHIA draft attempted to change a cost-record enum as if it were a
compiler parameter. Source review caught that distinction; the follow-up
proposal introduces a real parameter and keeps its default at 1 for parent
parity.

The patch changes only the `vector_strided_request_store` consumer under the
existing Saturn native gather/scatter cost gate. Entry and issue terms, load
requests, indexed costs, ordinary Rocket behavior, ISA legality, and scalable
RVV semantics are intended to remain unchanged. `profile-v2-parent.json`
represents the default-parity control; `profile-v2-store-request0.json` changes
only the new store request multiplier.

The motivating s2102 result is a one-sample, scalar-first exploratory result:
both full-array correctness checks passed and the request-zero role emitted
`vsse32.v`, but there was no cycle scaling gate or independent-boot repeat.
It motivates a decision-sensitivity probe, not a performance claim or global
coefficient adoption.

The patch passed a dry-run application and was built in an isolated GCC tree.
Its default value of 1 was checked against the previous compiler: the matched
parent s2102 ELF is byte-identical. With only the new store-request value set
to 0, the cost trace moves a vector-store attempt from body cost 9 to 1 at
estimated VF 8; GCC then selects VLA and emits `vsse32.v` for the 1024-byte
stride. Scalar, parent, and candidate executions all pass the complete
256x256 identity-matrix oracle under QEMU. QEMU cycle values are not timing
evidence.

The new candidate ELF differs from the earlier shared-request-zero ELF, even
though the kernel instruction path is closely related. Treat the previous
single target sample only as context; this exact build still needs a fresh
matched target measurement if its assembly comparison and contract review
remain useful. No hardware result is certified, and the coefficient is not
recommended globally from this one decision boundary.

## Updated exact-pair evidence (2026-12-05)

The exact parent and store-request=0 ELFs were subsequently run in two
correctness-passing, scale-gated worker-1 boots with reversed role order. The
parent was run first in sample001 and the candidate first in sample002. In
both boots, both roles passed full-array checks at 25/50/100 sweeps with zero
mismatches and FNV-1a `acd96c78c2c8fb25`; their target counters passed the
1x/2x/4x scaling gate. Parent/candidate cycle ratios were 5.12x/5.20x/5.21x
in sample001 and 5.14x/5.20x/5.18x in sample002. The same candidate ELF also
failed its 100-sweep scalar oracle on worker2 in a separate reverse-order
sample; preserve that failed run as a correctness failure, not as a timing
sample. These runs establish reproducible exploratory contrast on worker1,
not certified performance or general correctness.

The parent ELF is the manifest-bound stock-Rocket binary alias under the
matched build provenance; stock was not dispatched as another role. The
adapter still reports `hardware_cycle_semantics_verified=false` and
`timing_valid=false`, so the large cycle contrast is not a performance claim.
The coefficient remains unpromoted. See
[`s2102 exact-pair repeat summary`](../../hardware_review/characterization/s2102-store-request0-two-boot-summary-20261205.json)
and the individual sample records linked there.

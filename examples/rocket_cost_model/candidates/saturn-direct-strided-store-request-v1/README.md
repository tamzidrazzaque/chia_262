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

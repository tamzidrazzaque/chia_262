# CHIA direct-strided-store tie proposal: local falsification

The proposed s2102 tie-break does not match the compiler's actual accounting.
A clean, isolated GCC 15.1 build using the existing request-split source state
records `vector_strided_request_store = 8` **and** a separate body
`scalar_stmt = 1`, for vector body cost 9. Scalar body cost is 1 and assumed
VF is 8, so `saving_per_viter = 8 - 9 = -1`. The vector candidate is rejected
for a one-unit loss; it is not an exact tie. The scalar statement is charged by
the existing fully-with-length loop-control accounting (`tree-vect-loop.cc`
around the recorded `scalar_stmt` body-cost call), not by an ordinary
`vector_store` record.

I built CHIA's proposed default-off exact-tie policy in an isolated source,
build, and install tree. It correctly does not fire: the parent, tie-enabled,
and Rocket-control ELFs are byte-identical, and all use scalar stores. Setting
the existing Saturn direct-strided-store request coefficient to zero changes
the body cost to 1, selects `vsse32.v`, and produces a distinct ELF. Parent and
request-zero ELFs both pass the complete 256x256 QEMU oracle. QEMU cycle output
is retained only as functional program output and is not timing evidence.

This is a local compiler/codegen/correctness result only. It falsifies the
specific tie proposal for s2102, but neither proves that a vector tie-break is
never useful nor validates request=0 as a good global model. No hardware task
was dispatched. Direct-strided-load and indexed-memory negative controls have
not yet been run against this new policy.

CHIA then used this correction in a second proposal. It now suggests admitting
the s2102 loop despite a one-unit modeled deficit when the deficit is the
fully-with-length vector-loop `scalar_stmt`. The proposal and review are in
[`saturn-proposal-20261206t032516z-30aa229a.json`](saturn-structural-proposals/saturn-proposal-20261206t032516z-30aa229a.json)
and [`chia-followup-proposal-review.md`](chia-followup-proposal-review.md).
This is a meaningful hypothesis revision, but the one-unit control charge is
recurring vector-loop work and the scalar cost currently omits the scalar loop
IV update and branch. Waiving only the vector-side charge would retain that
asymmetry. The proposal is therefore deferred pending a relative scalar versus
active-VL control-cost experiment and direct-strided-load, contiguous-store,
and indexed-memory controls. The request-zero vector loop emits
`vsetvli; vsse32.v; sub; slli; add; bne` per vector chunk, while the scalar
loop emits `sw; addi; bne` per element; instruction counts alone do not set
GCC cost units or establish target performance.

The exact patch is [`local-prototype.patch`](local-prototype.patch), SHA-256
`d898d97e6952cfed98dd21ec548379e9f7a1c29c9d04113db1c9554a17352c31`.
The machine record is [`local-codegen-correctness.json`](local-codegen-correctness.json).
Raw dumps, ELFs, and QEMU logs remain on scratch at
`/scratch/trazzaque/Corey/saturn-strided-store-tie-v1-20261206/screen`.

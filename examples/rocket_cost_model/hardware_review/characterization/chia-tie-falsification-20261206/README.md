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

After receiving the two successful-but-exploratory parent/request-zero worker1
results and the worker2 correctness failure, CHIA proposed an explicit
scalar-loop-control-cost adjustment. The proposal is preserved at
[`saturn-proposal-20261206t033329z-b7ed6012.json`](saturn-structural-proposals/saturn-proposal-20261206t033329z-b7ed6012.json).
It now asks whether the omitted scalar IV update and latch branch should enter
the scalar-side cost; it retains the vector request and active-length costs.
This is the next hypothesis being prototyped, not a validated improvement.
Its scope must be checked across multiple control-flow shapes and negative
memory controls, and the s2102 hardware cycles remain exploratory.

CHIA's round-four response is preserved at
[`saturn-proposal-20261206t041218z-37d9a165.json`](saturn-structural-proposals/saturn-proposal-20261206t041218z-37d9a165.json).
It independently restates the scalar-control hypothesis, but its reasoning
history embeds hashes for an earlier intermediate local record/patch, while
its evidence list cites the later manifest-bound validation. Treat this as a
repeated recommendation with mixed provenance, not as evidence that CHIA
evaluated the final patch result. The final local record supersedes the
proposal's `not-run` lifecycle fields.

The first negative-control note was wrong about s111: a fresh dump comparison
shows the adjustment fires in four candidate analyses (`RVVM1SF`, `RVVMF2QI`,
`RVVMF4QI`, `RVVMF8QI`). For the `RVVM1SF` candidate it changes scalar cost
from 4 to 8 and the runtime threshold from 5 to 3; for `RVVMF8QI`, the
threshold changes from 4 to 2. The final s111 object remains byte-identical
between parameter-off and parameter-on builds. Thus s111 is a codegen
negative control, not an analysis-level negative control, and the proposed
feature has broader reach than s2102 even when it does not change final code.
The corrected dump findings and limitations are in
[`scalar-control-negative-controls.json`](scalar-control-negative-controls.json).

The local prototype's complete s2102 cost and correctness record is in
[`scalar-control-local-validation.json`](scalar-control-local-validation.json);
the relative GCC patch is
[`scalar-control-adjustment.patch`](scalar-control-adjustment.patch). The
parameter is default-off and has not been hardware evaluated. The new
candidate ELF differs from the historical FireSim candidate, so no previous
target cycles apply to it. Before a hardware stage, the next useful local work
is to add direct-strided-load and indexed controls, then make a fresh
hash-bound workload contract for these exact ELFs and pass current platform
admission.

The exact patch is [`local-prototype.patch`](local-prototype.patch), SHA-256
`d898d97e6952cfed98dd21ec548379e9f7a1c29c9d04113db1c9554a17352c31`.
The machine record is [`local-codegen-correctness.json`](local-codegen-correctness.json).
Raw dumps, ELFs, and QEMU logs remain on scratch at
`/scratch/trazzaque/Corey/saturn-strided-store-tie-v1-20261206/screen`.

## Full portable-TSVC translation-unit reach screen

The default-off scalar-control prototype was also screened against the full
original portable `tsvc.c` translation unit using the same build-tree GCC
`cc1`, target flags, and only the parameter toggle changed. The treatment
emitted 32 adjustment records at eight sites: s111, s1111, s128, s171, s1232,
s257, s2101, and s2102. Across 158 top-level text functions, only s2102's
machine-code bytes changed: its inner clear loop moves from scalar `sw` to
`vsetvli`/`vsse32.v`. The other seven sites have analysis-threshold changes
but unchanged final function code. Overall vectorized-loop count changes
116→117. Exact compiler, source, object, dump, and function-code hashes are in
[`original-portable-tsvc-full-tu-scalar-control-screen.json`](original-portable-tsvc-full-tu-scalar-control-screen.json);
raw objects and dumps remain on scratch.

This improves the estimate of codegen reach: the prototype is not an s2102-only
analysis rule, but under this complete-TU build its only emitted-code effect is
s2102. It remains a local codegen result, not a timing result. The standalone
s2102 pair separately passes its QEMU full-array oracle; the full translation
unit was not linked or run. The 4-unit adjustment is not calibrated to Saturn
cycles, and the test does not establish that its loop-control accounting
generalizes across other loop shapes.

## CHIA round-seven IV-only follow-up

CHIA revised its candidate to add only one cost unit for the relevant missing
scalar source-IV update, omitting scalar branch cost while recurring vector
backedge work is not represented symmetrically in the same profitability
comparison. The isolated GCC sensitivity build shows that this `+1` variant
selects s2102's vector candidate and emits the same ELF as the earlier `+4`
variant. Its trace is vector body 9, scalar body 1→2, assumed VF 8. Across the
full portable TSVC translation unit, only s2102 changes emitted function
bytes; 157 other functions remain identical. The exact standalone ELF passed
the existing QEMU full-array identity oracle. No hardware timing was collected,
and the scalar update's GCC cost unit is not equated with one Saturn cycle.
The proposal and full local validation are preserved in
[`saturn-proposal-20261206t044939z-iv-only.json`](saturn-structural-proposals/saturn-proposal-20261206t044939z-iv-only.json)
and [`scalar-iv-only-followup-validation.json`](scalar-iv-only-followup-validation.json).

## Cross-mechanism TSVC reach check

As a negative reach control, changing only the existing Saturn per-element
integer DIV/REM coefficient from 0 to 4 on the full original portable TSVC
translation unit produced byte-identical objects. Vectorizer dumps became
byte-identical after normalizing only process-specific pointer IDs. This source
set does not currently expose a useful DIV/REM vectorization decision for
that parameter. Keep DIV/REM custom kernels for focused calibration and use
TSVC to calibrate mechanisms it actually exercises. See the machine record
[`tsvc-div-cost-reach-20261206.json`](../tsvc-div-cost-reach-20261206.json).

The round-four and round-five historical manifests refer to earlier byte
versions of shared JSON evidence files that were later superseded. Those
manifests are retained as historical proposal inputs, but their cited old
digests do not validate against the current files. Rounds two, three, six and
seven were checked against the files presently recorded. The old manifests
were not rewritten to imply that the previous bytes remain available.

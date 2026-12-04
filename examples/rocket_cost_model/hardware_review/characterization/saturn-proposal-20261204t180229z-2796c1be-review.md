# Review: CHIA direct-strided entry-cost follow-up

CHIA's proposal is hash-bound to the two-worker `direct-strided-entry16-eval-v1`
result and the prior entry16 prediction. The proposal correctly explains that
the new runs support the N=32/N=48 scalar choice in this fixed hot-cache kernel,
while keeping counter limitations and generalization open. It classifies the
change as numeric and does not call target cycles GCC cost units.

**Disposition: retain entry=16 as an experimental candidate; do not promote it
to the integrated/default model yet.** The result repeats on two boots and the
direct-store controls remain near parity, but the current result has one stride,
small trip counts and fixed cross-role ordering. The entry=8 N=24 result also
shows that one value can move a profitability boundary in a workload-specific
way. Rocket RTL establishes that `rdcycle` is an active core-cycle counter that
includes ordinary scalar/vector waits; runtime `mcountinhibit` state and this
kernel's exact memory-completion boundary are not yet independently proven.

The proposed N=40 check is a useful held-out trip point, but it is insufficient
alone. Before selecting the coefficient, test another stride/access pattern and
include a reversed or balanced role order. Keep raw cycles, the counter-scale
gate, outputs, and worker/boot identities. Evaluate the generated decisions on
TSVC before combining this value into the primary model. The stock role in this
contract aliases Saturn parent, so these measurements say nothing about
improvement over original stock GCC or application performance.

This is a substantive CHIA evidence-feedback iteration, but only a proposal and
candidate value; no patch, compiler build, or hardware task was produced by the
proposer itself.

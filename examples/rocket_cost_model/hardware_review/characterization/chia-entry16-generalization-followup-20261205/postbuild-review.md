# Review: CHIA's post-build short-trip follow-up (2026-12-05)

CHIA's post-build proposal is
[`saturn-proposal-20261205t235217z-da9d4552.json`](postbuild/saturn-structural-proposals/saturn-proposal-20261205t235217z-da9d4552.json)
(SHA-256 `b90af947e5836427e69563adecc18b7ed5201490d8b37103303ffaccffd20737`).
The proposal is correctly classified as structural: the new branch changes
which direct-strided request-cost consumer is used for a compile-time-known
trip count. It accurately names the N8/N16 scalar and N32 vector codegen
predictions and the remaining 17–31 / unknown-trip coverage gaps.

The integrated GCC build confirms that codegen hypothesis on the nine-case
screen. Default parameter zero emits an ELF byte-identical to the historical
parent; override two scalarizes the six N8/N16 loops and leaves all three N32
loops vectorized. All five roles pass the full-array QEMU oracle at VLEN128 and
VLEN256. This confirms implementation reach and functional correctness, not
performance.

**Do not accept CHIA's `performance_direction: improve` as an evidence-based
prediction.** The integrated candidate has no target cycle data. Prior N8/N16
and N32 cycle contrasts were from a separate *global* request=2 binary, have
uncertified `rdcycle` semantics, and are exploratory. They motivate testing the
branch but cannot establish the conditional implementation's performance.
The proposal also repeats the same cutoff rather than refining it using the
successful codegen test. Record this as a limited feedback iteration, not a
newly validated improvement.

## Next experiment

The next information-bearing step is one fixed, matched target bundle containing
the historical parent and this conditional ELF on the same nine kernels,
inputs, and harness. Admit it only after fresh source-bound worker preflight and
existing image/task guards. Preserve the 1x/2x/4x scale/completion gate and
full-array correctness oracle. Because the prior s2102 worker2 run failed
correctness, do not use it as a correctness-free precedent. No target run is
currently admitted: the last formal preflight is expired and no new stage has
been created.

Before promoting the `<=16` rule, add held-out fixed trip counts around the
boundary (at least 17, 24, 31, 32) and compile-only controls for unknown trip
count, indexed memory, and ordinary Rocket tuning. Keep stride-176 separate:
its N24/32/48 behavior did not establish a universal trip-only rule. If the
conditional ELF loses to parent at N8/N16 under valid repeated target timing,
reject or revise the rule; do not increase the override to chase one case.

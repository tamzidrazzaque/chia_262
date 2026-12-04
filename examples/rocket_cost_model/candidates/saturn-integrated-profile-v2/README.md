# Integrated Saturn profile v2 (experimental)

This profile composes two already reachable GCC mechanisms: the separately
charged one-time direct-strided vector prologue term and the existing
integer DIV/REM element-cost term. It is an experimental compiler profile,
not a default and not an assertion that unrelated coefficients should be
summed across GCC categories.

| Component | Parent | Candidate | Evidence and boundary |
| --- | ---: | ---: | --- |
| Direct-strided request | 1 | 1 | Held fixed. The new entry term is tested independently from recurring demand. |
| Direct-strided issue | 0 | 0 | Held fixed. |
| Direct-strided entry | 0 | 8 | One target boot: scalar paths were faster for six tested N=8/16 cases; N=32 vector cases were effectively unchanged. The same corpus selected 8, so this is in-sample exploratory evidence. |
| Integer DIV/REM issue | 1 | 1 | Held fixed. |
| Integer DIV/REM element | 0 | 4 | Two successful N=8 target boots support the tested small-operand kernel behavior; do not generalize to other operand distributions. |
| Reduction | unchanged | unchanged | Kept as an independent control; no new reduction coefficient is inferred or integrated. |

Indexed setup remains at its existing compiler default of 1 in every
factorial cell. It is fixed, not a treatment, so the entry and DIV/REM
contrasts are conditional on that default. This matrix is not a comparison
against indexed setup disabled.

The first local factorial evaluation is complete. The exact compiler, input
source hashes, profile values, ELF hashes, codegen hashes, QEMU outcomes, and
reduction sentinel are recorded in
[`saturn-integrated-profile-v2-local-validation-20261204.json`](../../hardware_review/characterization/saturn-integrated-profile-v2-local-validation-20261204.json).
All four profile cells pass the direct-strided and DIV/REM functional oracles.
The direct-strided entry-only and integrated ELFs match each other; the
DIV/REM-only and integrated ELFs also match. The other mechanism's kernel is
byte-identical to parent. The reduction ELF is identical across all four
cells. For the 176-byte read/add/write kernel, parent keeps RVV at N=8/16/32;
entry=8 scalarizes N=8/16 and keeps the N=32 vector body. The 1024-byte
constant-store kernel is scalar in both parent and entry=8, so it is not
evidence that the new entry category affects every strided pattern.

Because these are separate translation units, this matrix attributes
mechanism-specific main effects but does not measure a mixed-operation
interaction. It also has no new target cycles. A mixed loop is justified only
if it separates plausible overlap from additive cost with a useful GCC trace
and target outcome. Reduction remains a byte-identical negative control, not
a reduction-cost experiment.

Before hardware evaluation, use direct-strided held-out trips/strides that did
not select entry=8 (N=24/48 and the 176/1024-byte patterns are prepared), and
a DIV/REM holdout that keeps operand distributions fixed while changing only
trip count. Compare against stock, immediate parent, and scalar controls.
Do not pool the two mechanisms' results, convert target cycles into GCC
units, or call the profile generally improved until held-out and independent
boot results support it. The reduction evidence remains a separate
mechanism-level result and motivates a future, compiler-reachable reduction
model only after record-level cost attribution.

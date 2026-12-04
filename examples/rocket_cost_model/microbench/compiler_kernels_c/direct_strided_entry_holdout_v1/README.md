# Direct-strided entry-cost holdout

This fixed C probe evaluates the existing Saturn direct-strided entry-cost
parameter at N=24 and N=48. Those trip counts were held out from the earlier
N=8/16/32 entry-cost screen. `direct_store_n24` and `direct_store_n48` write
one 32-bit word every 1024 bytes. `rw176_n24` and `rw176_n48` read, add, and
write one 32-bit word every 176 bytes.

## Local compiler result

The same patched GCC build compiles four profiles: scalar-only, stock Rocket,
Saturn parent (`issue=0`, `request=1`, `entry=0`), and Saturn `entry=8`.
Stock Rocket and Saturn parent are byte-identical (ELF SHA-256
`4ecd44b51294caba4114e25379f116f71c3a97b3404b113900beccc36fb8b67d`). The
entry=2 and entry=4 probes were also byte-identical to that parent, so no
duplicate roles are included in the fixed hardware bundle.

At entry=0, both `rw176` functions use an e32/m1 vector loop with
`vlse32.v`, `vadd.vv`, and `vsse32.v`. At entry=8, N=24 is scalarized to an
`lw`/`addw`/`sw` loop, while N=48 remains vectorized with the same RVV
operation classes. Direct stores remain scalar at both extents in every
profile. This demonstrates a held-out compiler decision boundary; it does
not predict which side is faster on Saturn.

The GCC vectorizer dump reports candidate VF 4 and 2 forms with vector/scalar
iteration costs 33/3 and 17/3. Increasing entry cost changes each direct
strided load/store record's reported prologue cost from 0 to 8. The dump
contains several scalable-mode and VF profitability trials; do not reduce
these records to one algebraic N threshold. The observed choice at N=24 versus
N=48 is the relevant result.

All four cases pass on QEMU 8.2.2 at VLEN=128 and VLEN=256. The harness checks
the repeated return value and every touched and untouched output word after
each treatment sample. It runs 128 calls per sample, five alternating
raw/control trials, and fences the cycle CSR boundary. QEMU `rdcycle` output
is not timing evidence. The target `rdcycle` semantics are not yet certified.

Machine-readable local record:
[`direct-strided-entry-holdout-v1-local-screen-20261204.json`](../../../hardware_review/characterization/direct-strided-entry-holdout-v1-local-screen-20261204.json).

## Next experiment

The checked-in fixed contract binds only three distinct ELFs: scalar, parent,
and entry=8. Hardware evaluation is pending fresh source-bound worker
preflight, private bundle intake, guarded image construction, correctness,
cycle-scale admission, and clean shutdown. Treat any collected cycles as
exploratory until the counter boundary is independently validated. The
N=24/N=48 result remains a held-out decision screen; it must not be used as
training evidence for this same coefficient after its hardware result is
observed.

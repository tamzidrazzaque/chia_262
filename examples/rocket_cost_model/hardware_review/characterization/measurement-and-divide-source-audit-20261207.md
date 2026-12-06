# Measurement and DIV/REM source audit (2026-12-07)

This is a bounded source audit, not a new target experiment. It clarifies what
the current evidence establishes and what it does not. The reference Chipyard
tree is `f503763b0c702ac3c423e58d8cc9d0975796a8c2`, with Rocket-Chip
`55bcad0f59436de98ea510334121de8546b9e9d7` and Saturn
`dfe75de2a8868d51d42c20612821431a9fcf645e` (source hashes below). This
binding is not an independent proof that these exact source files generated
the accepted AGFI.

## `rdcycle` meaning in the checked Rocket source

In Rocket `tile/Core.scala`, `enableCommitLog` is false. `CSR.scala` therefore
constructs `reg_cycle` on `io.ungated_clock`, incrementing by `!io.csr_stall`
and honoring `mcountinhibit.CY`. The user-readable `cycle` CSR maps to that
same `reg_cycle`. The CSR's `csr_stall` is `reg_wfi || status.cease`. For this
configuration, the counter is a target Rocket core-clock count: it advances
through ordinary pipeline stalls and vector waits, and stops during WFI/cease.
It is not a host wall-clock timer or FireSim simulator-step counter.

This source fact does **not** by itself establish the simulated core-clock to
FireSim simulation-cycle ratio, bind the checked source to the programmed AGFI,
or prove that every asynchronously issued Saturn operation is complete at a
particular software timestamp. The workload should avoid WFI/cease inside its
timed interval. Exact platform clock-ratio evidence and operation-completion
evidence remain separate certification items.

## What the DIV/REM v2 gates actually check

The admitted DIV/REM v2 binary's `COUNTER_SCALE` gate times a separate scalar
`counter_work` loop at 16,384 and 32,768 iterations. It accepts a cycle ratio
between 1.5 and 2.5 and requires distinct result checksums. This is a useful
counter-progression and broad scalar-work check. It is **not** a scale check
for any DIV/REM kernel, vector length, or vector memory completion.

For each timed DIV/REM sample, `measure_case` fences before the start CSR read,
runs repeated kernel calls, executes `fence iorw,iorw`, reads only the final
array element of each result stream used by that kernel, consumes those values
through a volatile sink, and takes the ending timestamp with ordered fences.
Full-array exact oracles execute before the timing batch and again afterward.
Thus the record establishes eventual full-array correctness after each mode
and a scalar readback dependency before the stop timestamp. It does not have a
separate per-kernel 1x/2x/4x scale gate, nor does it independently prove that
all output elements from every repeated call were globally visible before
each timestamp. Keep the two-boot N=12 data exploratory, as its result record
already does.

## Divider service path in the checked Saturn/Rocket source

The exact pinned Saturn `IntegerDivide.scala` marks vector DIV/REM
instructions as elementwise and iterative. It instantiates one Rocket `MulDiv`
with a 64-bit datapath and sets `mulUnroll` only; Rocket defaults leave
`divUnroll=1` and `divEarlyOut=false`. The wrapper backpressures issue while
the divider is busy and until the current element's result write fires, then
advances. The Rocket divider performs one subtract/compare step per DIV state
cycle. Its source lower-bound formula is `1 + w/divUnroll`, i.e. 65 cycles at
`w=64`, before any signed input/output correction. This is a serial per-active-
element service path, not the normal DLEN-grouped SIMD ALU path.

Consequently, the source supports modeling DIV/REM separately from generic
integer vector statements and scaling service demand with active element
count. It does not establish the right GCC cost units, exact measured latency,
or a magnitude-dependent early-out rule. Since the checked divider has
early-out disabled, operand magnitude alone should not shorten its fixed
64-step recurrence.

The same source tree configures the scalar Rocket tile differently:
`WithNHugeCores` explicitly sets `divEarlyOut=true` in Rocket
`rocket/Configs.scala`, while the Saturn vector divider above inherits false.
Rocket's early-out computes an MSB gap between normalized dividend and divisor
and initializes the recurrence count to the number of leading quotient
iterations it can skip. Thus **operand width alone is not the predictor**.
The checked full-width fixtures set dividend and divisor to the same MSB
position, with divisor greater than or close to dividend, so the quotient is
usually zero or one; this is a strong scalar early-out case. The small class
has a much smaller divisor MSB than dividend and a multi-bit quotient, so more
iterations remain. Scalar-versus-vector source asymmetry therefore predicts a
larger scalar advantage on this particular full-width class, which is the
direction observed in the N=12 candidate/parent raw medians. This is now a
source-supported, result-consistent hypothesis, not a confirmed target cause:
the source-to-AGFI binding is unproven, and the existing scale gate times a
different scalar loop. The useful generalization variable is the normalized
dividend/divisor leading-bit gap and quotient class, not a binary
small/full-width label. Do not generalize `element_cost=4` without per-kernel,
boundary-validated results across both high- and low-quotient cases.

## Next measurement validation

1. Add per-kernel 1x/2x/4x scaling for scalar, VLS, and VLA roles, with the
   scaling loop containing the exact kernel and input class being evaluated.
2. Include a completion witness for the full result, not only the final array
   element. Either include the full drain/check in the measured invocation or
   use a verified architectural synchronization primitive and report its cost
   separately. Keep the protocol identical across candidates.
3. Separate independent and dependent DIV/REM chains. For unsigned inputs,
   cross leading-bit gap (similar-MSB quotient 0/1 versus large quotient) with
   width; record dividend/divisor MSBs and quotient class. Add signed cases
   separately because sign-correction states are another factor.
4. Compare target `rdcycle` with simulator-cycle deltas only after the exact
   F2 clock configuration is bound; they need not be numerically identical.
5. Preserve failed scales and correctness failures. The existing broad scalar
   counter gate is necessary but does not certify per-kernel timing.

## Source identities

| Source | Revision / SHA-256 |
|---|---|
| Chipyard source tree | `f503763b0c702ac3c423e58d8cc9d0975796a8c2` |
| Rocket-Chip submodule | `55bcad0f59436de98ea510334121de8546b9e9d7` |
| Saturn submodule | `dfe75de2a8868d51d42c20612821431a9fcf645e` |
| Saturn `IntegerDivide.scala` | `7639bf2cc8978b8ec0b770544b1be5fbb9b3244624c5dfc6c5df54591e0585e3` |
| Rocket `Multiplier.scala` | `6a12af5508adc292c77b58cb31697c93c49e65c937590441c83b8e4cb825851a` |
| Rocket `CSR.scala` | `10fbf32035cf5eece8c802f16b189afbec824287cddc8b8f1218c1d8209ed61f` |
| Rocket `Core.scala` | `96ed0ad1045fdc7ddc91d963de94692006a6d3de1230d865bad5f8a6529b7882` |
| Rocket `Configs.scala` | `78e97e9c2d1fa129629a3ee200a21f89a597aacee43c9ee50f403f74cf098254` |

No hardware, worker, accepted image, compiler, or benchmark artifact was
modified by this audit.

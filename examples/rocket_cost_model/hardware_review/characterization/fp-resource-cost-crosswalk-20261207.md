# FP resource classes versus GCC cost records

**Status:** source-to-cost-consumer audit tied to existing FP v6 measurements. No
compiler patch/build or new target run. The accepted FPGA netlist has not been
cryptographically tied to this source checkout; source conclusions below are
about the reviewed pinned configuration, not a claim about every deployed bit.

## Source-grounded resource distinction

Reviewed Chipyard source checkout: `generators/saturn` at commit
`f503763b0c702ac3c423e58d8cc9d0975796a8c2`. Relevant file digests:

- `exu/fp/FPFMAPipe.scala`:
  `2e1bc6242c9c9d1c61420e9c15f80a55958745ee1c21e31cb92ef7c755e520c8`
- `exu/fp/FPDiv.scala`:
  `71bc31301c3a67917a648ab40d6424dbcfc7e282a4b7262845b9f4fab051bcb4`
- `common/Parameters.scala`:
  `ab4072c43499c0e6a6c6d9657910bfc27c65e9e5667dfea339c54d89a49b63e1`

`FPFMAFactory` includes FP add/subtract, multiply, fused operations, widening
arithmetic, and sum reductions, with the pipeline depth supplied by the
configuration. `FPFMAPipe` instantiates `dLenB / 8` tandem datapaths; at DLEN128
that is two 64-bit blocks, corresponding nominally to four FP32 or two FP64
lanes per ordinary issue group. Its add, multiply, and fused control cases
select modes of that datapath. The pipelined FU reports no internal stall, so
dependency latency, issue occupancy, and execution-group demand are separate
quantities. A four-stage pipeline depth is not a four-cycle initiation interval.

FP divide/sqrt is a different class: `FPDivSqrtFactory` marks FDIV/FRDIV and
related operations elementwise and iterative, with a distinct iterative unit.
It should not inherit an ordinary FP add/multiply group cost merely because
its vector result type is floating point. Reduction recurrence and final
extraction also have distinct vectorizer cost paths; do not add an `fp_stmt`
charge on top of existing recurrence/extraction charges without proving the
records are missing.

## GCC reach and limitation

In the pinned GCC snapshot, `riscv_builtin_vectorization_cost` selects
`fp_stmt_cost` when the cost kind is `vector_stmt` and `FLOAT_TYPE_P(vectype)`.
This callback sees the statement cost kind and vector type, not the opcode or
scheduled hardware resource. The existing Saturn `adjust_stmt_cost` handles
scalar/vector transfers, memory, and selected native memory operations; it
adds no operation-specific FP arithmetic rule. Thus ordinary reached FP
`vector_stmt` records share a type-based weight: the path does not distinguish
add from multiply/FMA by opcode, nor ordinary pipelined arithmetic from an
iterative FP divide. Other FP-related operations may use different cost kinds
(e.g. FP comparisons with Boolean result or reduction extraction), so this is a
scoped gap, not a claim that every FP operation is priced by `fp_stmt`.

The `fp_stmt` audit already establishes that its default is one abstract GCC
cost unit, not a target cycle, and that scalar normalization, memory, setup,
conversion, reduction, and transfer records must remain separate. The source
supports a structural question—whether an opcode/resource-aware target record
is needed—but does not select a numerical coefficient.

## Existing target evidence and limits

The existing FP v6 run used accepted AGFI `agfi-012e92467d7d2149a`, but only
one boot was collected. All 84 vector-multiply repeats passed; vector add and
FMA cases failed target correctness and are excluded. For independent multiply
chains, raw median cycles per vector instruction were:

| VL | Nominal DLEN128 groups | 4 chains | 8 chains |
|---:|---:|---:|---:|
| 1 | 1 | 1.546 | 1.279 |
| 2 | 1 | 1.545 | 1.271 |
| 3 | 2 | 2.042 | 2.029 |
| 4 | 2 | 2.042 | 2.031 |

This is compatible with a group-demand effect, but the measured ratios are
about 1.32x at four chains and 1.59x at eight, not 2x. The raw 4-to-8-chain
two-group rates are nearly flat; control subtraction is sensitive to chain
count. These are within-boot microbenchmark timings, not isolated FU latency,
independent-boot replication, or GCC cost units. They do not validate add or
FMA timing and do not justify setting `fp_stmt` to a group count.

## Falsifiable next compiler experiment

Use a single ordinary-C source family with separately callable FP32/FP64 add,
multiply, fused multiply-add, and divide loops, plus a reduction control. Keep
inputs, aliasing, flags, and trip counts matched. First use existing compiler
diagnostics to prove which exact vectorizer cost records each loop reaches and
bind those to the final emitted opcodes, SEW, LMUL/VL policy, and spills. Then
screen local cost changes only where they can change a profitability decision;
byte-identical ELFs receive no hardware comparison. A credible model candidate
must distinguish the iterative divider from pipelined same-width arithmetic,
avoid double charging reductions/transfers, pass full-array correctness, and
predict a held-out kernel before target evaluation.

For hardware characterization, the missing discriminator is a correctness-
passing add/FMA setup and repeated independent boots with raw cycles and
per-kernel completion/scaling gates. Until that exists, multiply is the only
usable vector FP timing subset. Do not rerun the failed add/FMA suite merely to
reproduce the same failure; use a separately validated diagnostic only if it
isolates a concrete sequence-level hypothesis.

# DIV/REM asymmetry: scalar early-out versus Saturn vector service

Date: 2026-12-07. This is a source-and-record audit, not an RTL rebuild or a
new hardware run. It uses the accepted source revisions recorded in
`hardware_review/config.md` and `saturn-firesim-discovery.json`.

## Source-grounded finding

The relevant implementation has a real scalar/vector asymmetry:

| Path | Divider parameters | Consequence supported by source |
|---|---|---|
| Scalar Rocket | `WithNHugeCores(1)` configures `MulDivParams(mulUnroll=8, mulEarlyOut=true, divEarlyOut=true)`. `divUnroll` remains its default 1. | Scalar DIV/REM can take the early-out path for favorable operand relationships. |
| Saturn vector | `IntegerDivideFactory` constructs `MulDivParams(mulUnroll=if supportsMul 8 else 0)` and a 64-bit `MulDiv`. `divUnroll` therefore remains 1 and `divEarlyOut` remains its default false. It sets `dw=DW_64`. | Each vector element is handled by the iterative 64-bit divider without scalar-style early-out. The `IterativeFunctionalUnit` stalls while an operation is active and releases an element only when its write fires. |

The Rocket divider source computes its non-early-out minimum as
`1 + width/divUnroll`, and the iterative state machine advances one
restoring-division step per cycle when `divUnroll=1`. With early-out enabled,
the source derives an early-out position from the leading-bit positions of
divisor and dividend/remainder. This is operand-relationship-sensitive; it is
not captured by the labels “32-bit” and “64-bit” alone. The vector path has no
corresponding early-out block.

This is strong source evidence for why a vector DIV/REM operation may cost
roughly one full iterative service per element while scalar operations can
finish much earlier for some data. The source revision is the exact recorded
Chipyard/Rocket/Saturn source pin, but generated source correspondence is not
the same as independently recovering the original FPGA netlist. Hardware
timings remain exploratory because the counter/completion methodology has not
been fully certified.

## The N=12 “full-width” pattern is a quotient-class test

The N=12 timed harness calls its second dataset `full-width`, but that name
describes the input bit positions, not the quotient work. Its unsigned
single-divide inputs are:

```text
u32: a = 0x80000001 + i*1009;     b = 0x90000003 + i*101
u64: a = 0x8000000000000001 + i*1000003;
     b = 0x9000000000000003 + i*10007
```

For every `i` from 0 through 11, `a < b`, so the quotient is zero. The
independent pair uses `c` near `0xe...` and `d` near `0xa...`, giving a
quotient of one for all 12 elements. By contrast, the `small` single-divide
data uses approximately 100,000 divided by 3–15 for u32, and a high 64-bit
dividend divided by 3–15 for u64. Those quotients have many more significant
bits. Thus this is not an isolated operand-width comparison: it also changes
quotient class and the likely amount of scalar early-out work.

Across the two N=12 boots, the element-cost=4 build selected scalar code while
the parent selected vector DIV/REM. Raw candidate/parent medians were highly
repeatable. Representative ratios (scalar candidate divided by vector
parent) were:

| Kernel/data | Worker 1 | Worker 2 |
|---|---:|---:|
| u32 single, small quotient-large pattern | 0.3048 | 0.3048 |
| u32 single, full-width inputs but quotient zero | 0.1133 | 0.1134 |
| u32 dependent chain, small pattern | 0.2637 | 0.2637 |
| u32 dependent chain, full-width pattern | 0.3414 | 0.3414 |
| u64 single, small pattern | 0.5349 | 0.5349 |
| u64 single, full-width inputs but quotient zero | 0.1115 | 0.1115 |

The result is consistent with scalar early-out being especially valuable when
the quotient is zero or small. It does **not** prove early-out is the sole
cause: the input classes are coupled, and the target counter protocol remains
exploratory. The 1x/2x gate measures an unrelated counter-work loop; it proves
counter progression/scaling for that control, not per-kernel scaling. Each
N=12 role does have full-array pre/post correctness checks, five within-boot
timing samples, alternating control/treatment order, and the two independent
boots reverse parent/candidate order.

## Cost-model consequence

The existing vector DIV/REM element coefficient is a useful diagnostic, not a
physical calibration. A structural model should keep separate concepts for:

1. Vector issue/setup and the number of active vector elements.
2. The vector divider's fixed iterative service per element (64-bit engine,
   `divUnroll=1`, early-out disabled in this source).
3. Scalar DIV/REM service, including the configured early-out behavior.
4. Dependence and loop overhead, without assuming independent operations
   overlap on a shared iterative unit.

The compiler generally cannot know an array's runtime quotient distribution.
An operand-range-aware model is plausible only where GCC can prove useful
ranges or profile data supplies a defensible distribution. Otherwise, CHIA
should avoid a hidden “small-value” assumption and favor conservative
operation-class costs plus held-out distributions. The scalar alternative is
currently undercosted by abstract GCC records too, so a vector surcharge alone
may produce the right decision for the wrong reason.

## Next discriminating experiment

Keep the accepted image and ISA fixed. Using the existing generic-C harness,
compare matched scalar Rocket, Saturn parent-vector, and a cost-induced scalar
candidate on the same kernels and trip counts, while changing only operand
relationship classes:

- dividend < divisor (quotient 0),
- divisor <= dividend < 2*divisor (quotient 1),
- a larger quotient with controlled quotient bit length,
- same-width random inputs with recorded quotient-bit histograms.

Do this for u32/u64 DIV and REM, single and independent-pair kernels, then add
a longer-trip held-out case. Keep exact inputs and full-array oracles. Run
per-kernel 1x/2x/4x target scaling plus warm-up, balanced role order and
independent boots. The hypothesis is supported only if scalar service changes
with quotient class as predicted while vector service remains approximately
per-element serial, and if the cost-model decision generalizes without
overfitting to N=12.

## Pinned source identities

- Chipyard outer source publication checkout: `f503763b0c702ac3c423e58d8cc9d0975796a8c2`.
- Accepted Chipyard manifest revision: `19a07f6b8d4d1db81f5561d9aeceb2cdc43407fe`.
- Rocket: `55bcad0f59436de98ea510334121de8546b9e9d7`.
- Saturn: `dfe75de2a8868d51d42c20612821431a9fcf645e`.
- `IntegerDivide.scala` SHA-256: `7639bf2cc8978b8ec0b770544b1be5fbb9b3244624c5dfc6c5df54591e0585e3`.
- `Multiplier.scala` SHA-256: `6a12af5508adc292c77b58cb31697c93c49e65c937590441c83b8e4cb825851a`.
- Rocket `Configs.scala` SHA-256: `78e97e9c2d1fa129629a3ee200a21f89a597aacee43c9ee50f403f74cf098254`.
- Rocket `RocketCore.scala` SHA-256: `2f88a01afa8da2a4dd9706e19a1707aeac4f1edbfc0d3659e8252de76b5ce243`.
- Saturn `SaturnConfigs.scala` SHA-256: `eb61feebe37b5201c9e7a42bcebe43343711c71f89be21f17aed0dee33518da0`.

No source, compiler, accepted image, worker, or manager state was changed.

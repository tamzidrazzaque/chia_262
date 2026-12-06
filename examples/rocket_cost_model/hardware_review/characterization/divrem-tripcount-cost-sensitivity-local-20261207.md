# DIV/REM element-cost trip-count screen (compiler-local)

This screen extends the fixed-width quotient-class probe to N=64, 128, 256,
512, 1024, and 4096 using the saved GCC build
`g1b306039a-saturn-divrem-clean` (xgcc SHA-256
`f30b4f4567a6fd9720b265c1650da81b2b555cf382ae27f38588eb63797e761c`, cc1
SHA-256 `08fc3e5934bf67665a9eaa40ada9dd61ee386da9a10ab25683f8adadab67cf88`).
The C body is unchanged and uses ordinary C u32/u64 division and remainder.
Only the existing `riscv-saturn-int-div-element-cost` parameter changes.

## Code-generation decisions

The function order below is u32 DIV, u32 REM, u64 DIV, u64 REM; `V` means the
final function assembly contains the corresponding RVV DIV/REM opcode, `S`
means it contains scalar DIV/REM. Every listed decision was extracted from
the final assembly, not inferred from vectorizer loop-count totals.

| N | element cost 0 | 1 | 2 | 3 | 4 |
|---:|:---:|:---:|:---:|:---:|:---:|
| 64 | VVVV | VVVV | VVVV | VVSS | SSSS |
| 128 | VVVV | — | VVVV | — | SSSS |
| 256 | VVVV | VVVV | VVVV | VVSS | SSSS |
| 512 | VVVV | — | VVVV | — | SSSS |
| 1024 | VVVV | — | VVVV | — | SSSS |
| 4096 | VVVV | VVVV | VVVV | VVSS | SSSS |

Thus, in this ordinary-C probe, the current element cost changes the selected
implementation by operation width but does not make element cost 3 or 4
recover vectorization at longer trip counts. The c=3 e32/e64 split is stable
at the sampled N=64, 256, and 4096; c=4 scalarizes all four functions through
N=4096. c=1 and c=3 were not compiled at N=128, 512, or 1024. N=64 has 16
static vector DIV/REM opcodes in each c<=2 u32 function; for N>=128 the
assembly has one in each function's loop body. This static code-size change
does not establish dynamic instruction counts.

For N=256, the c=3 dump for `div32` analyzes RVVM1SI with vector-inside cost
29, scalar-iteration cost 4, prologue cost 1, and a reported runtime threshold
of 8; the resulting assembly uses `vdivu.vv`. For `div64`, the attempted
vector mode reports vector-inside cost 10 against scalar-iteration cost 4 at
VF=2 and is rejected (`10/4 >= 2`); final assembly uses scalar `divu`. At c=4,
the vector profitability trials reject u32 and u64 variants and final assembly
uses scalar `divuw`, `remuw`, `divu`, and `remu`. GCC's trial modes and
thresholds vary; these examples are not a complete cost trace for every mode.

## Correctness and limits

At N=64 and N=4096, all four quotient-class kernels compiled with element
costs 0, 3, and 4 passed the probe's in-program full-array scalar comparison
under QEMU. This is functional checking only. No target timing, target
correctness, or performance claim is present. The other cells are compiler
assembly screens and were not executed. The raw vectorizer dumps and assembly
are archived privately at
`/scratch/trazzaque/Corey/divrem-tripcount-local-screen-20261207/raw-local-screen.tar.gz`
(SHA-256 `b19be6c37bf4c99e24e5d1b21217aa643d6e306aafec53f56c6be18e1dd6a0b0`).
The sanitized cell-level record is
[`divrem-tripcount-cost-sensitivity-local-20261207.json`](divrem-tripcount-cost-sensitivity-local-20261207.json).

This weakens the idea that a single increased per-vector-DIV element term
will naturally recover at large N in this test. It does not establish that
scalar division is faster for long loops. A hardware follow-up must include
long-trip timed roles, per-kernel 1x/2x/4x validation, independent boots, and
the quotient-class controls. Treat c=3/4 as sensitivity values, not selected
global coefficients.

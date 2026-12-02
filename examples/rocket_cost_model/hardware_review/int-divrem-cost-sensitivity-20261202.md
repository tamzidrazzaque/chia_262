# Saturn integer DIV/REM cost sensitivity screen (2026-12-02)

Status: local compiler decision and QEMU correctness results only. This screen
makes no Saturn performance claim and does not translate hardware cycles into
GCC cost units. The previously measured unsigned DIV/REM assembly results remain
one-sample hardware observations; the compiler coefficients below are not fitted
to those cycles.

## Source and compiler identity

The new [`integer_divrem_cost_v1`](../microbench/integer_divrem_cost_v1/README.md)
source contains unsigned e32/e64 quotient and remainder loops, two independent
quotients per element, a serial quotient-to-quotient dependency per element,
and loop-carried scalar quotient recurrences. Divisors are nonzero and each
kernel's output is checked against a scalar C reference.

- Source SHA-256: `3ddb5bb25239168d3bc736dc4455d3e1929cbf1672af8941b6aadbb6599aac85`.
- Parent compiler: the known-good mode-aware VLS `xgcc` from the frozen build;
  candidate: the isolated clean full-source GCC 15.1 build. Binary hashes,
  QEMU identity and exact neutral parameters are in
  [`compiler-sensitivity-20261202.json`](characterization/int-divrem-v1/compiler-sensitivity-20261202.json).
- Saturn target flags: `-O3 -march=rv64gcv -mabi=lp64d
  -mrvv-vector-bits=scalable -mtune=saturn-refv256d128`.
- The candidate's parameter defaults are issue `1`, element `0`.

## Neutral-default equivalence

For `N = 2, 4, 8, 16, 32, 64, 128`, the candidate with explicit
`issue=1, element=0` produced a byte-identical assembled `.text` section to the
parent compiler on this complete kernel suite. Both parent and candidate passed
the QEMU functional oracle at every trip count. The full ELF hashes differ
because compiler identity/build metadata differs; this check is specifically
for machine code, not ELF identity.

## Sensitivity matrix and code-generation findings

Seventy candidate profiles were built and all seventy passed QEMU:

- Issue cost `0, 1, 2, 4` at element cost `0`.
- Element cost `0, 1, 2, 3, 4` at issue cost `1`.
- Two combined checks, `(issue, element) = (2,1), (2,2)`.
- Every profile includes all ten functions and both widths, over seven trip
  counts. The JSON record gives exact ELFs and normalized per-function
  instruction fingerprints and DIV/REM opcode counts.

The GCC hook replaces a reachable native Saturn vector integer DIV/REM
`vector_stmt` charge of one with

```text
issue_cost + estimated_elements(vectype) * element_cost
```

and does so only for the matching assignment operation when its incoming
statement cost equals one. It does not change ISA flags or runtime VL. Cost
trace deltas confirm GCC estimates eight elements for e32 and four for e64 on
this target's cost path: at issue 1, a single e32 DIV raises the vector body
cost by 8 for each unit of element cost; e64 raises it by 4. A two-DIV body
raises by 16 and 8 respectively. These are compiler cost units and estimated
lanes, not measured target cycles or guaranteed active VL.

Representative `N=8` traces show both the arithmetic and decision effects:

| Kernel | issue/element | GCC vector body | scalar iteration | static threshold | emitted form |
|---|---:|---:|---:|---:|---|
| one e32 DIV | 1/0 | 5 | 4 | 2 | RVV |
| one e32 DIV | 1/3 | 29 | 4 | 8 | RVV |
| one e32 DIV | 1/4 | 37 | 4 | 20 | scalar |
| one e64 DIV | 1/0 | 5 | 4 | 2 | RVV |
| one e64 DIV | 1/2 | 13 | 4 | 4 | RVV, changed vector shape in some trip counts |
| one e64 DIV | 1/3 | 17 | 4 | 8 | scalar |
| two dependent e32 DIVs | 1/0 | 7 | 6 | 2 | RVV |
| two dependent e32 DIVs | 1/2 | 39 | 6 | 7 | RVV |
| two dependent e32 DIVs | 1/3 | 55 | 6 | 8 | scalar |

These are selected first-mode cost records, so the trace must be read together
with final assembly: GCC tries alternative modes/SLP forms after a candidate
mode fails. For example, an early e32 mode can be rejected while the final code
still uses the same RVV sequence under another mode. The table's final form is
from assembly, not from the first candidate's rejection line.

The local transition is not one universal scalarization threshold. At issue 1,
e32 single DIV/REM generally retains RVV through element cost 3 for `N>=4`, then
scalarizes at 4 (the `N=2` case scalarizes at 3). e64 single DIV/REM scalarizes
at 3 for these tested trip counts; cost 2 can alter vector shape while retaining
RVV. Independent pairs and serial chains have different trip-count/mode
boundaries: e.g. the e32 dependent chain scalarizes at element cost 2 for `N=2`
but retains RVV at that value for larger `N`; e64 dependent chain at cost 2
scalarizes for `N=2,4` but retains RVV for `N>=8`. The complete matrix is the
source of truth rather than a fitted single threshold.

Issue sensitivity is independently visible in the vector-body totals. For one
DIV, the `N=8` e32/e64 body cost goes `4, 5, 6, 8` for issue costs `0, 1, 2, 4`;
for a two-DIV chain it goes `5, 7, 9, 13`. Thus the term is applied per vector
statement. It rarely changes vector-versus-scalar classification by itself in
this grid, but it can change selected vector shape. One clear example is the
`N=4` e64 dependent chain: issue 1 emits a VL2 configuration and four
`vdivu.vv` instructions in the function; issue 4 selects VL4 with two
`vdivu.vv` instructions in the main block plus an explicit returned-VL/tail
check.
That is a code-generation sensitivity observation, not a performance prediction.

The dependent and independent forms receive the same per-statement formula.
GCC's current hook does not encode cross-statement dependency depth or overlap;
the assembly distinguishes these kernels, but choosing a dependency-aware
structural term would require a separate reachable dependence representation
and target measurements. The scalar recurrence is a useful capability negative
control: GCC reports it as not vectorized because the quotient recurrence is not
commutative/associative. Its address/register assembly may vary with global
layout and code size, so only the vectorization report—not byte identity—is used
as that control.

### Scalar fallback accounting remains asymmetric

Tracing the same pinned GCC 15.1 source found an important limitation in the
candidate interpretation. `tree-vect-loop.cc::vect_compute_single_scalar_iteration_cost`
walks the original scalar loop and records each operation as `scalar_stmt`
with its `stmt_info` (source lines 1669–1737). The RISC-V `costs::add_stmt_cost`
first obtains the scalar builtin cost, but calls `adjust_stmt_cost` only when a
`vectype` is present (`config/riscv/riscv-vector-costs.cc:1303–1334`). The
scalar fallback uses no vector type, so the new TRUNC_DIV/MOD replacement hook
does not change its scalar DIV/REM charge. Consequently, this patch changes the
vector alternative while leaving the scalar alternative at GCC's generic
scalar-statement weight. The observed vectorization boundaries are genuine
responses to that controlled one-sided experiment, but they do not establish
an accurate scalar-versus-vector cost ratio. A future calibrated model must
either add an explicitly traced scalar service term or define the vector term
relative to this existing scalar baseline. Do not infer which side is
hardware-faithful from the current threshold crossings.

## Research decision

Keep this candidate as a sensitivity instrument; do not select a nonzero element
coefficient from compiler thresholds alone. The screen demonstrates that
coefficient changes can cross real profitability boundaries for both widths
and dependence patterns. It does not tell us which side is faster on Saturn.
The next hardware candidate should be selected only after a compatible guest
path is admitted and should compare distinct, correctness-passing ELFs. Keep
single-operation e32/e64 cases as the calibration set and independent-pair plus
serial-chain cases held out for a follow-up. The scalar recurrence is a
reachability control, not part of the vector DIV calibration set.

All temporary assemblies, vectorizer dumps, executable profiles and complete
QEMU transcripts remain on scratch under `divrem-kernel-sensitivity-20261202/`
and `divrem-parent-neutral-suite-20261202/`; no licensed SPEC content is used.

## Prepared target-cycle pilot (not yet measured)

A separate fixed N=8 timing build now uses the same kernels and scalar oracle.
Its exact source, compiler, flags, transcript contract and five distinct ELF
hashes are frozen in
[`integer-divrem-cost-sensitivity-v1.json`](../microbench/generic_c_lane_v1/integer-divrem-cost-sensitivity-v1.json).
The roles are scalar control, neutral Saturn parent, issue-only 4, and element
costs 2 and 3. These are sensitivity points chosen for code-generation
differences; none is asserted to be faster. Four independent-operation or
dependent-chain cases are held out from the single-op calibration cases.

The timing wrapper uses one non-specialized indirect-call loop for treatment
and empty control, fences around `rdcycle`, alternating control order, and a
fresh oracle both before and after timing. It records five samples of 512 calls
for each of eight cases. Raw target cycles remain primary; subtracting the
empty control is diagnostic only because subtraction may distort small
differences. All five binaries and the transcript protocol pass QEMU
functional validation, but QEMU cycle counts are not timing evidence and
hardware `rdcycle` semantics have not yet been independently verified.
The bundle passes offline hash/allowlist verification. Manager-side staging
and fresh preflight are pending; there are no target measurements yet.

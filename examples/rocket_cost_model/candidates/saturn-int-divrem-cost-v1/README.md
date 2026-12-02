# Saturn integer DIV/REM replacement cost v1

This candidate replaces the existing generic vector-statement charge only for
native Saturn vector `TRUNC_DIV_EXPR` and `TRUNC_MOD_EXPR` records whose incoming
cost is exactly 1. It leaves scalar costs, ordinary integer arithmetic, ISA
legality, and runtime VL unchanged.

```text
C_vector_divrem = issue_cost + estimated_elements * element_cost
```

The neutral settings are `issue_cost=1, element_cost=0`, reproducing the
current vector statement charge. `estimated_elements` is GCC's
`vect_nunits_for_cost(vectype)` result; it is not runtime VL, active elements,
or a measured cycle count. Parameters are range-limited to 0–64. The
implementation is Saturn-gated by the existing native gather/scatter target
predicate and supports independently varying issue and estimated-element
terms. This is a deliberately narrow replacement experiment, not a claim that
the generic cost of 1 physically represents one issue event.

The exact implementation delta is in
[`saturn-int-divrem-cost-v1.patch`](saturn-int-divrem-cost-v1.patch). It was
extracted from the successful isolated GCC 15.1 candidate build at revision
`1b306039ac49f8ad91ca71d3de3150a3c9fa792a`, over the already-reviewed Saturn
source carrying the existing vector-cost/profile changes. The patch applies
cleanly to that source baseline. The built candidate identities are recorded
in [`int-divrem-cost-sensitivity-20261202.md`](../../hardware_review/int-divrem-cost-sensitivity-20261202.md)
and its machine-readable trace; this patch does not by itself reproduce the
entire GCC baseline or toolchain.

The neutral candidate matches the parent compiler's assembled `.text` for all
tested DIV/REM kernels at N=2,4,8,16,32,64,128. A 70-profile sensitivity
screen across e32/e64, DIV/REM, independent pairs, dependent chains, and trip
counts passes QEMU and identifies actual vectorization/code-shape boundaries.
Those results justify further target measurement but do not select a
coefficient. Historical direct-assembly cycles were not mapped into GCC cost
units. GCC's scalar-iteration estimator records original operations as
`scalar_stmt`, while the current target adjustment hook is called only when a
vector type is present. Thus the scalar DIV/REM alternative retains its generic
scalar weight. The tested profitability boundaries are real but one-sided;
this candidate is vector-side cost sensitivity, not a proven fair
scalar-versus-vector cost calibration. See the source trace in
[`int-divrem-cost-sensitivity-20261202.md`](../../hardware_review/int-divrem-cost-sensitivity-20261202.md). The exact compiler/build-to-hardware ELF identity is recorded in
[`compiler-build-readiness-20261202.json`](../../hardware_review/characterization/int-divrem-v1/compiler-build-readiness-20261202.json).

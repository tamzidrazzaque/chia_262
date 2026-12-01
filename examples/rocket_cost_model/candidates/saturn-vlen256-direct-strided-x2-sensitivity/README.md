# Direct-strided request multiplier x2 sensitivity

This is a bounded local GCC costing sensitivity on the pinned Saturn tune. It
layers on the reviewed direct-strided request-category prototype and changes
only `RISCV_SATURN_STRIDED_REQUEST_COST_COEFFICIENT` from 1 to 2. The
coefficient is an abstract GCC-cost sensitivity, not a conversion from target
cycles. The local result is a real code-generation change and a successful
test-size QEMU correctness check. Treat x2 as an exploratory hardware
candidate: the generated scalar code may be faster or slower on the full NAB
workload, and static vectorization counts do not decide that question.

## Evidence

The matched `644.nab_s` `molutil.c` compile used the same official test source
(SHA-256 `bd27d63e2bedbd175ada9b0d11e44e0795941918af2cceeb8388a215870d6cf8`),
GCC 15.1 pinned source, `-march=rv64gcv_zvbb -mabi=lp64d
-mtune=saturn-refv256d128 -mrvv-vector-bits=scalable -O3
-fvect-cost-model=dynamic`, and identical SPEC C/portability flags for x1 and
x2. The private source, compiler dumps, objects, and assembly remain outside
Git. Machine-readable identities and the observed cost/codegen results are in
`local-validation.json`.

At NAB's `molutil.c:603` `a_attr` access with byte stride 176, GCC estimates
four lanes for the selected `RVVMF8QI` mode. The x1 category records four
direct-strided load requests at total cost 4; x2 records the same four requests
at total cost 8. The whole vector-body estimate changes 7 to 11, and calculated
runtime/static profitability thresholds change 4/15 to 16/64. This focused
object remains byte-identical and the loop remains vectorized. That is a
counterexample to assuming every reached cost-site change affects codegen.

The full matched NAB object comparison has a different result. Across 20
objects, only `select_atoms.o` changes (x1 hash
`915e132c78efa8382f5e14e2e91d4c04dace99325ee8c6a00f0f6adea56a115e`; x2 hash
`220986087b88610d4bb8df64dc380e5c7c38ed748b15400b475512aac30a6300`). In the
`select_atoms` symbol, x1 has six `vlse32.v` and six `vsse32.v` instructions;
x2 has none. The symbol's `vsetvli` count falls 8 to 0 and counted scalar
loads/stores rise 164 to 187. In `clear_attr`, one strided load/store pair and
two `vsetvli` instructions disappear; `set_attr_if` retains its pair. The
changed direct-strided loops therefore lose vector execution in part of this
translation unit, while other direct-strided code remains vectorized.

The matched detailed vectorizer trace directly explains representative
decisions. At `select_atoms.c:409`, x1 estimates vector inside cost 10 versus
scalar iteration cost 3 and selects the variable-length vector loop. With x2,
the direct-strided load and store each rise from 4 to 8; vector inside cost
rises 10 to 18 while scalar cost stays 3. At estimated VF4, GCC reports
`18 / 3 >= 4`, rejects the vector version as unprofitable, and emits scalar
code. At `select_atoms.c:484`, the vector inside estimate rises 12 to 20 while
scalar remains 5; at VF4, x2 likewise fails the profitability test. Other
fixed-width attempts also report unprofitable vector versions. Some final
fallback messages say unsupported data type/VF1; those are later retries and
are not the evidence for the primary cost-model rejection.

The x2 executable was linked from the matched x1 set of 20 objects, with only
the x2 `select_atoms.o` substituted. It passed the official SPEC test input
under QEMU user-mode 8.2.2 (`rv64,v=true,vlen=256,elen=64`) and the official
`specdiff` test reference. The output SHA-256 matched the reference exactly.
This is test-size functional evidence, not official `runcpu` validation or
target performance.

This is a strong causal code-generation result: the x2 coefficient removes
some Saturn vector execution from these strided regions. That is neither a
performance win nor a performance loss by itself. The stride-176 hardware
screen found cases where scalar memory operations beat their vector
counterparts, which makes the scalarized candidate worth measuring on the
actual NAB workload. Those hot, small-footprint measurements justify the
direction of an exploratory test, but they do not calibrate coefficient 2.
Keep x1 as the immediate attribution control, compare x2 with stock as well,
and use target workload-invocation cycles to decide what happened. Do not
convert microbenchmark cycle ratios into GCC cost units.

The local sensitivity is not yet manager-admissible: it lacks the v2 role-3
compiler snapshot and official SPEC validation transcript required by the
existing intake. Complete those provenance gates with the standard structural
candidate and bundle helpers before a single F2 pilot. Leave the ambiguous
busy FireSim worker untouched; use only a separately idle worker after fresh
preflight. Preserve the known code-generation and QEMU results even if target
cycles show no benefit.

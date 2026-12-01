# Saturn e32 direct-strided per-body issue-cost ablation

This candidate layers one separately named, exploratory GCC cost term on the
neutral direct-strided x1 parent. It adds a count-one term beside the existing
`cnunits` request term at the supported direct-strided memory operation's
`vect_body` site. **Count one is charged per modeled vector-body iteration; it
is not a one-time loop setup/preheader cost.** The parent request term remains
proportional to GCC's compile-time estimated lanes (`cnunits`). The code does
not inspect runtime VL or masks.

The new term is returned as one GCC cost unit only when both conditions hold:

1. the Saturn native gather/scatter-cost hook is enabled; and
2. `vectype` is a vector whose inner mode is 32 bits (e32).

The generic target hook returns zero for the new enum values. The call sites
remain under the existing direct-strided predicate and Saturn hook. Thus
indexed operations, contiguous vector memory, unsupported direct-strided
operations, segmented `VMAT_LOAD_STORE_LANES`, and non-Saturn cost behavior
retain their prior paths. This patch changes only the vectorizer's cost model;
it does not change lowering, ISA legality, or scalable-vector semantics.

## Parent and source binding

Immediate parent: `saturn-vlen256-direct-strided-split-v1`, neutral request
multiplier 1, patch SHA-256:

`535ef2a952dda615f40e4173995a7ff3e3dde4a5409482267583aaaa6f4f90de`

This is a layered delta: apply the parent patch to the pinned pristine GCC
source before applying `strided-issue-v1.patch`. The parent manifest binds the
pinned GCC revision `1b306039ac49f8ad91ca71d3de3150a3c9fa792a` and pristine
source hashes. The delta hash and exact source/build gate are in `manifest.json`.

## Mode and cost evidence

The retained private width-only NAB vectorizer dump (`molutil.c.183t.vect`,
SHA-256 `91bf18b24689b835b4421f0fc9ab625e8e4f328eeacd11c016126387fbd9ec81`)
identifies the line-603 loop as `vector([4,4]) int` with reported vectorization
factor `[4,4]`; this is the vectorizer's poly/scalable mode description, not a
runtime VL. Its SHA-256 is
`91bf18b24689b835b4421f0fc9ab625e8e4f328eeacd11c016126387fbd9ec81`.
Separately, the prior direct-strided x1 compiler record at `molutil.c:603`
reports four `vector_strided_request_load` records at cost four and
`inside_cost=4`; that is the recorded `cnunits`-scaled parent request behavior.
It does not preserve enough diagnostics to recover VF and `cnunits` as
independent scalar values or prove that this exact dump and cost record came
from byte-identical compiler inputs. Do not conflate the mode's polynomial
notation, the cost hook's estimated lane count, and runtime VL.

Pinned-source review establishes that `builtin_vectorization_cost(vectype)`
receives the vector type, so checking the inner mode's bit size for 32 is a
compile-time e32 gate. The focused source audit is recorded in the parent
proposal review; this candidate makes no claim that the mode gate alone proves
any NAB codegen or performance change.

The measured stride-176 e32 microbenchmark supports distinguishing vector and
scalar memory routes in a hot fixed-address loop. Its target cycles are not
converted to GCC cost units. The added coefficient of one is a controlled
ablation value, not a cycle-derived calibration.

## Validation status

The source chain was reconstructed in an isolated temporary tree. The codeload
archive SHA-256 matches the pinned source-build audit. The flattened setup=1
patch was applied first; all five touched files then matched the neutral x1
parent's `base_source_sha256` values exactly. The neutral direct-strided x1
patch and this e32 issue delta both passed sequential `git apply --check`.

An isolated GCC 15.1 `all-gcc` build then succeeded. On the actual NAB
`molutil.c` translation unit, the matched x1 parent and issue candidate both
vectorize `countmolatoms` at line 603. The target loop reads `a_attr` with a
176-byte stride and emits `vsetvli` for e32,mf2, `vlse32.v`, `vand.vi`,
`vadd.vv`, and `vredsum.vs`. The cost-bearing pass reports the compile-time
request count as four; the new issue record contributes one more GCC cost unit.
It changes vector body cost from 7 to 8 and the static threshold from 15 to 16;
the runtime threshold stays 4. The final internal scalable mode and vectorizer
factor are pass-specific and are not runtime VL: the final dump selects
`RVVMF8QI`, while assembly sets VL from the remaining atom count.

The x1-parent and issue-candidate `molutil.o` files are byte-identical
(SHA-256 `c3c28a5323f8ecad75c1d0efcbd811bdcc27d619455c55b1acd31e987971f921`).
So this +1 term did not change code generation for the affected NAB loop. The
stock compiler is a separate control: it records loop-body cost 5 and
thresholds 8/32; the code at this loop remains vectorized as well. The tune
and source differ across stock and Saturn candidate, so only the x1-parent to
issue-candidate comparison isolates this delta.

No full SPEC executable, correctness run, QEMU run, or hardware task was
started. Since the focused object is identical to its immediate parent, this
candidate is not admitted for an F2 performance run. Raw licensed source,
compiler dumps, objects, and disassembly remain in private storage outside Git;
the sanitized result is in `local-validation.json`.

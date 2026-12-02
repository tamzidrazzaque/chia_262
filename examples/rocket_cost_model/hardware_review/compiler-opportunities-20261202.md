# TSVC compiler opportunity screen

Date: 2026-12-02  
Scope: read-only synthesis of existing TSVC-RVV and custom-kernel compiler
records. No hardware or QEMU was run, no compiler was built, and no canonical
file was edited. Source files, raw assembly and licensed benchmark material
remain in their existing private locations.

## Summary

The best near-term target information comes from **s2102** and **s114**, where
the compiler changes between scalar memory code and a real RVV memory path at
an explicit profitability boundary. **s31111** is a useful third experiment
because it changes the LMUL and SLP reduction sequence in a frequently
executed four-element helper, but the ordinary loop-vectorizer reduction
trace is not the cause of the final emitted RVV code. It tests SLP/code-shape
selection more than a missing loop-reduction surcharge.

This challenges the coordinator memo's H4 priority list: it correctly
separates s114's coefficient boundary, int_div's VLS/VLA heuristic, and the
mostly dormant s122 tail. But it misses s2102's full-matrix-correctness-backed
strided-store transition and s31111's verified SLP LMUL/code-sequence change.
Those two produce more actionable target contrasts than s122's likely-unused
tail. Do not treat vectorization count or source-line set as a proxy for
dynamic benefit.

## Ranked opportunities

### 1. s2102: scalar stores versus strided vector stores

**Why it is promising.** The inner loop at `src/tsvc.c:2261` assigns zero to
`aa[j][i]`, a 256-iteration FP32 store loop with a 1024-byte stride, repeated
across the matrix. Under stock Rocket and the ordinary Saturn profile
(request coefficient 1, issue 0), the loop stays scalar. A local Saturn
profile with direct-strided request cost 0 emits a vector strided store.
The trace reports estimated VF 8: request=0 gives vector body cost 1 versus
scalar iteration cost 1; request=1 gives body cost 9 and rejects at
`9 >= VF 8`. The vector path includes `vsse32.v`; compiler setup switches to
`e8,mf4` to encode the large byte stride. This is a genuine full instruction
route change, not just a vector-width or static-size difference.

**Correctness/provenance.** The private QEMU oracle initializes all 65,536
matrix cells to nonzero values, runs scalar and request=0 roles, and hashes
the complete post-run matrix. Both match the expected identity matrix hash
`acd96c78c2c8fb25`, and both exit successfully. This is stronger than the
standard zero-initialized case, but it is QEMU functional evidence only.
The vector path uses a deliberately extreme zero request-cost coefficient;
that coefficient is a sensitivity endpoint, not a recommendation. The
upstream `s2102_ref` reorganizes clearing as contiguous row stores plus a
strided diagonal store; it remains a separate, not-yet-runtime-validated
algorithmic reference and must not be called optimal.

**GCC reach.** `s2102-cost-sensitivity.json` directly records the body cost,
VF, decision and object identities for request values 0/1/2 and issue
sensitivity. The current Saturn profile's loop decision is rejection, while
profitability bypass proves GCC can emit the vector instruction. This
distinguishes a profitability/model question from RVV backend capability.
Because only request=0 crosses the boundary in the existing screen, do not
pretend this is a calibrated coefficient interval. Keep issue fixed at zero
for the first target comparison so the cause is interpretable.

**Target information gain and cautions.** This is a high-information test of
whether Saturn benefits from one vector strided-store instruction over 256
scalar stores for a large stride, and of whether the request-cost abstraction
is overly pessimistic for this exact store pattern. Existing microbenchmarks
show scalar strided paths can be competitive, so the outcome is genuinely
uncertain. The executed active VL and timing are not recorded in the local
codegen receipt; do not infer active VL from estimated VF. A measured win
would establish a local opportunity, not a general direct-strided coefficient.

### 2. s114: a cost boundary changes a long triangular loop from RVV to scalar

**Why it is promising.** At `src/tsvc.c:214`, s114's triangular inner loop
loads `aa[j][i]` with 1024-byte stride, loads `bb[i][j]` contiguously, adds
FP32 values and stores contiguously. The complete triangular shape has 32,640
inner iterations per pass. With request=3 and issue=3, GCC chooses a scalable
VF8 vector candidate whose hot loop uses `vlse32.v`, `vle32.v`, `vfadd.vv`,
and `vse32.v` (plus scalar fallback for short rows). Raising only the
direct-strided issue coefficient from 3 to 4 raises the body estimate from
31 to 32; `32/4 >= VF8` rejects the vector candidate, leaving scalar
`flw/flw/fadd.s/fsw`. Raising issue to 5 emits the same scalar ELF as issue
4. This is an actual and sharply localized vectorization boundary.

**Correctness/provenance.** Four roles—scalar, stock GCC, Saturn request=1,
and Saturn request=4—pass a private full-array oracle against `s114_ref`:
the FNV-1a over all 256x256 FP32 outputs agrees at
`d749dbf1df3a9309`. The separate request=3/issue=3 versus request=3/issue=4
sensitivity run also passes the full-array oracle. The diagnostic ELF includes
post-timing instrumentation and is not the eventual performance ELF. The
aggregate sum differs in scalar and vector builds because `sum2d` itself is
compiled differently; the full-array oracle is the appropriate check.

**GCC reach.** The source-exact issue trace reports estimated VF, every body
cost contributor, threshold, final decision, and distinct ELF/assembly hashes.
The coefficient is compiler-wide for ten direct-strided issue consumer
sites, but the matched vectorization-summary audit observed only s114 change
when issue moved from 3 to 4 at request=3. That is strong evidence of
reachability for this loop, not proof all other generated instructions stay
identical. The existing memo is right to avoid a coefficient recommendation.

**Target information gain and cautions.** This is a high-value test of a
mixed access pattern: one large-stride load plus contiguous load, FP add, and
contiguous store. It asks whether the issue coefficient crosses the correct
profitability boundary, and whether the whole RVV route beats its scalar
alternative. It is more realistic than a pure strided microkernel, while
still having a transparent body. Existing memory characterization is not
enough to predict this mixture, and its cycles are not GCC units. Avoid
spending a slot on issue=5 because it is byte-identical to issue=4. Compare
request=3/issue=3 and request=3/issue=4 as the causal pair; include stock only
if its ELF/path remains a useful distinct baseline. No dynamic profile
currently proves its fraction of full-suite runtime, though 32,640 inner
iterations per pass gives a substantial static work opportunity.

### 3. s31111: four-element reduction SLP changes LMUL and lowering

**Why it is promising.** s31111's helper reduces four FP32 values and is
inlined into a 20,000-iteration outer loop. The current-profile trace says
the loop-vectorizer trial rejects the trip-4 loop (estimated VF4, minimum
trip threshold 6; the next VF2 candidate also rejects). Yet subsequent
inlining/basic-block SLP emits RVV code. Stock and Saturn use `e32,mf2`,
VL=2, two vector loads, `vfadd.vv`, `vfredusum.vs`, and `vfmv.f.s`. The
profitability-bypass build uses `e32,m1`, VL=4, with additional setup/copy
before `vfredusum.vs`. The intrinsic reference uses an `e32,m8` shape, but
in this artifact it aliases the Saturn ELF and is not an independent
performance candidate. This is a useful warning that an apparent “loop not
vectorized” report can coexist with vector SLP code, and that different
vectorization settings can change the final LMUL and reduction sequence.

**Correctness/provenance.** A later diagnostic overlay uses exactly
representable positive binary fractions, hashes all 32 inputs, and checks
the scalar reduction result bitwise after `BENCH_STOP`. Scalar, stock,
Saturn, and bypass roles all pass twice (warm-up and timed call), producing
binary32 `0x4205e000`. This is stronger than checksum equality. The
diagnostic source and ELF epoch differ from the earlier full-TU screen;
performance evaluation must use a separately identified and equivalently
validated build. The source shape has eight helper uses per loop body and
20,000 outer iterations, but no sampled dynamic profile confirms the exact
hot instruction frequencies.

**GCC reach.** The exact loop reduction cost record has no fold-left body
charge; its `vec_to_scalar` record is in the epilogue. GCC rejects that
loop-vectorizer trial, and the observed final instructions come from
inlining/basic-block SLP. Therefore a new loop-reduction body surcharge is
not currently a reachable explanation for the changed sequence. The local
experiment tests a distinct SLP selection/lowering effect; the next compiler
trace should identify which SLP cost/mode decision changes before any
reduction-specific patch is proposed. This challenges the memo's H3 only in
priority, not its warning against adjusting an unreachable fold-left cost.

**Target information gain and cautions.** This offers a compact hardware
comparison of a short SLP reduction with `mf2/VL2` versus `m1/VL4` and an
intrinsic `m8` reference. It can test whether the larger LMUL and added setup
help or hurt on Saturn. The bypass build changes the profitability policy
and maybe other code in the translation unit; use function-level normalized
assembly and distinct ELF identities to isolate s31111. Do not infer that
`m8` is optimal because it is explicit RVV, or that one bigger vector is
better. The oracle validates numerical correctness for the diagnostic input,
not performance or all inputs.

## Lower-priority / false-positive cases

- **s122 tail:** stock and Saturn both have e32,m1 main vector code, while
  Saturn adds a statically present e32,mf2 cleanup path (`vl1re32.v` versus
  element loads/stores, gather/add). Standard extent 32,000 is divisible by
  VLEN256/e32/m1 VLMAX=8, so the added path is inferred dormant. QEMU
  checksum matches at the standard arguments, but does not prove branch
  execution or non-unit-stride correctness. This is not a target priority
  until an argument-controlled trip count executes the tail and gets a
  full-array oracle.
- **s112/s1112:** their main vector loops are same-sequence across stock and
  Saturn; differences are tail or static-size artifacts. s112's 7/31,999
  remainder is about 0.022%. No dynamic or target evidence justifies a slot.
- **s2102 request=0 and s114 issue=4:** both are decision-boundary endpoints,
  not recommended coefficients. Test them as diagnostic alternatives, then
  use hardware feedback to reject or refine the structural model.
- **Stride-176 custom C:** previous scalar evidence is reproducible enough to
  preserve, but vector roles failed and must remain excluded. It should not
  displace correctness-ready s2102/s114 or be used to fit the shared memory
  model.

## Recommended sequence and hypotheses

1. If admitted target resources exist, compare the already validated s2102
   scalar role and request=0 role first. Hypothesis: direct-strided store
   demand is low enough in Saturn that one RVV `vsse32.v` route beats a
   repeated scalar store route. Falsify if vector has no advantage or if a
   failure occurs; retain the unusual coefficient as an endpoint, not a
   model choice.
2. Compare s114 request=3/issue=3 versus request=3/issue=4. Hypothesis: the
   issue=3 RVV mixed-memory loop is faster than scalar, making issue=4 an
   over-penalty; alternatively, scalar wins and the pessimistic boundary is
   directionally correct. The pair isolates one coefficient and already has
   a full-array oracle. Do not compare issue=5 redundantly.
3. Then compare s31111 stock/Saturn `mf2/VL2` against bypass `m1/VL4` only
   after confirming function-level binaries, timing boundaries and code
   identity. Hypothesis: wider SLP reduction shape changes latency/setup in a
   short repeated reduction; outcome may inform a future SLP-aware mechanism,
   not the loop reduction cost presently proposed.

For all three, measure the application/kernel invocation with the existing
target counter path, preserve raw results and exits, and compare exact distinct
ELFs. Do not use QEMU cycles or static instruction counts as performance.
Keep matched input and any diagnostic-only overlays separate from the
performance builds. These are exploratory single-candidate comparisons,
not final coefficient confirmation.

## Evidence index

- `hardware_review/tsvc-rvv-pilot/s2102-cost-sensitivity.json`
- `hardware_review/tsvc-rvv-pilot/s2102-nonzero-full-matrix-oracle-validation.json`
- `hardware_review/tsvc-rvv-pilot/s114-issue-request-sensitivity-20261202.json`
- `hardware_review/tsvc-rvv-pilot/s114-qemu-full-array-correctness.json`
- `hardware_review/tsvc-rvv-pilot/s31111-qemu-correctness-screen.json`
- `hardware_review/characterization/s31111-current-profile-cost-trace-20261202.json`
- `hardware_review/tsvc-rvv-pilot/s31111-diagnostic-qemu-oracle.json`
- `hardware_review/tsvc-rvv-pilot/s122-qemu-correctness-codegen-screen-20261202.json`
- `hardware_review/tsvc-rvv-pilot/codegen-screen-20261202.json`
- `hardware_review/tsvc-rvv-pilot/full-tu-screen-summary.json`

# Saturn structural cost-model implementation status

Updated November 30, 2026. This status follows
[SATURN_COST_MODEL_PLAN.md](SATURN_COST_MODEL_PLAN.md). Licensed SPEC inputs,
source-derived dumps, binaries, assembly, and raw run logs remain in private
storage; this report records only sanitized identities and aggregate findings.

## Fixed environment and stopped campaigns

- The experiment target remains the accepted `FireSimREFV256D128RocketConfig`
  image (`agfi-012e92467d7d2149a`) with its accepted driver and guest platform.
  No image, driver, RTL, or guest-platform rebuild was performed for this work.
- Saturn MCF/NAB loop services are absent and no Saturn adaptive-loop processes
  are running. `/scratch/trazzaque/spec-loop/status.json` is stale metadata.
  Active Boom research MCF processes are separate and were not changed.
- Work continues in the isolated `codex/saturn-cost-model-implementation`
  worktree. The user's `/scratch/trazzaque/Corey` checkout and its existing
  edits were left untouched.

## Compiler readiness and controls

- The pinned GCC 15.1 source revision is
  `1b306039ac49f8ad91ca71d3de3150a3c9fa792a`. The no-op rebuild is content
  addressed as
  `c6b3c935274a369f649a4ba76d565c4006a6e9ff12a8835416eab5610d63628e`; its
  manifest binds the archive/source, build environment, target tools, runtime
  files, wrappers, sysroot, and frontends.
- The frozen installed compiler and fresh no-op rebuild were not equivalent:
  the MCF ELF comparison differed in 542 function records and executable
  layout. That comparison is a build-path confound, not a cost-model result.
- A matched rebuilt-stock epoch was established: MCF role 2 and role 3 built
  with the same no-op compiler produced identical ELFs and passed the SPEC test
  harness under QEMU. The NAB role-2 ELF also matches the no-op compiler's
  output exactly (zero changed functions and unchanged section layout). QEMU
  time is not target performance evidence.
- Historical MCF/NAB loop records are not being used as a performance result.
  Static RVV counts are reachability clues only, not dynamic importance.

## Structural candidates built and locally screened

An exploratory candidate, `saturn-vlen256-group` version 1, was built from a
fresh pinned GCC tree. Its private manifest identifies candidate
`26f5142ded00e2e8c10d46a583a8c3b0d9fcceef42c2869a5dd06ee274a218d7`; the
private patch SHA-256 is
`d59eeab87be944aa0d00a6e96c6bd573b0becc29016cf4a6229f7fc8f738bd98`.
The patch and manifest remain outside Git. The manifest's reviewer field is a
Codex self-review, not an independent approval. This candidate is therefore
exploratory and is not admitted for target performance measurement.

V1 pairs a likely VLEN256 estimate with a 128-bit DLEN resource demand for
same-width add, subtract, bitwise, and shift vector statements. It leaves
multiplication, division, memory, reductions, and conversions on the existing
costing path. The patch adds a Saturn tune whose scalar tune fields copy
Rocket's values and selects a distinct vector-cost path.

The first candidate build failed at link time because an accessor definition
was in the wrong namespace. That failed tree was retained. A corrected build
from a fresh pinned source tree succeeded; the failed tree was not reused.
The candidate driver reports GCC 15.1.0 and its manifest binds the patch,
source, build, and resulting compiler identity.

### V1 scope correction and why it is superseded

The candidate also overrides GCC's target-wide `estimated_poly_value` hook
for `POLY_VALUE_LIKELY` when Saturn scalable RVV is selected. This hook has
callers beyond vector statement profitability, including vectorizer VF and
data-reference estimates, inlining's vector-move estimates, stack-size/slot
estimates in `cfgexpand`, RTL cost estimates, and loop-versioning estimates.
Therefore the old manifest text claiming that only vector profitability and
strategy can change is too narrow. The emitted-code changes cannot be
attributed only to the new group-demand multiplier. The exact candidate
manifest is preserved unchanged; this status corrects its interpretation.
V1 is not used for further performance work. Its matched role-2 comparison
found 16 changed mnemonic sequences and 8 changed RVV sequences in 8 functions.
Six candidate-only vectorized source locations appeared. The global width
hook could affect those choices and other compiler consumers, so this does not
isolate the DLEN group-cost rule.

### V2: local width estimate, no global hook

V2, `saturn-vlen256-group-local` version 1, keeps the width estimate inside
the Saturn vector statement cost callback. GCC's global `estimated_poly_value`
hook is unchanged. The patch and manifest remain private. The v2 patch
SHA-256 is `ce8736792125004ec5819170821cdeeab53fda6f94f5ac4250a81af2c30b7a8b`;
the manifest SHA-256 is
`28acd609618b73e361c8b65d2d8026e0200bde8b6fdcd6463b035102be181128`.
Candidate ID is
`4068c0bc8277a39ff696cb1744ae3d6e8a1b450377992be272eef515418334b1`.
Its manifest records a Codex self-review, not independent patch approval.

Matched role-2 and v2 NAB `test` artifacts used the same rebuilt-stock epoch,
source, input, and vectorizer diagnostic settings. The candidate completed the
official SPEC `runcpu --action=validate --size=test` under QEMU. The candidate
ELF SHA-256 is `4bedb0208092d5973d4c114e738617d95dc1290dd46f556b6dae8d36670f6e01`;
role 2 is `d9d47a3399f97ab5276d82da515a3ca0ea654781a23408ba936253910b08366f`.
The diagnostic comparison reports:

- 1,200 `vector_stmt` cost records per dump; the count-weighted modeled cost
  sum rose from 1,353 to 1,576. This is GCC's static cost, not cycles.
- 48 vectorized source locations in each build, with no new or lost loop
  locations. The cost-only model did not increase the number of vectorized
  loops in this test.
- One changed RVV mnemonic sequence, in `rot4p`; its static RVV mnemonic count
  changed from 215 to 167. This is a code-generation effect, not evidence of
  speedup.
- The focused `molutil.c.183t.vect` trace for `rot4p` identifies a concrete
  decision change in the two inlined `concat_mat` loops at source line 1578.
  Stock GCC reports both loops vectorized, choosing `RVVM1DF` for the first
  analyzed instance and `V16QI` for the second. V2 rejects the first analyzed
  instance as unprofitable and retains the second with `V16QI`. Thus the lost
  `RVVM1DF` choice belongs to the first inlined `concat_mat` loop in GCC's
  analysis order. The dump does not label that instance with source argument
  names, so it does not yet map it conclusively to one of the two source-level
  call sites.
- In the corresponding vectorizer records, eligible double-precision vector
  additions in this first loop are charged 1 in stock and 2 in v2, matching
  the candidate's DLEN128 group multiplier. V2 then records “vectorization not
  profitable” / “Loop costings not worthwhile” for that loop and does not
  vectorize it; stock proceeds to select `RVVM1DF` and vectorizes it. This
  binds the changed cost category to an explicit changed compiler decision.
  It does not establish that the model predicts target performance correctly.
- Reviewing the pinned Saturn source exposed a model-scope problem that blocks
  v2 from hardware measurement. `REFV256D128RocketConfig` sets VLEN256/DLEN128
  (`generators/saturn/chipyard/SaturnConfigs.scala:33-37`); Saturn forwards
  those widths into `VectorParams` (`generators/saturn/src/main/scala/rocket/Configs.scala:23-40`).
  The selected `refParams` use segmented vector FMA and do not share the scalar
  FMA (`common/Parameters.scala:23-36`). In `exu/fp/FPFMAPipe.scala:386-399,
  432-468`, the FP datapath instantiates `dLenB / 8` FP lanes and routes both
  FP add and FP multiply through that same per-lane FMA pipeline (two lanes at
  DLEN128). V2 raises the
  cost of FP add expressions but leaves FP multiply expressions at stock cost.
  No source evidence reviewed so far justifies that asymmetry for the affected
  double-precision matrix loop. This is a candidate-model defect to resolve,
  not evidence that the Saturn RTL is wrong. Source identity: Chipyard
  `f503763b0c702ac3c423e58d8cc9d0975796a8c2`, Saturn
  `dfe75de2a8868d51d42c20612821431a9fcf645e`.
- The `rot4p` disassembly changes from 498 to 335 instructions overall and
  from 215 to 167 RVV instructions. Within that function, static `vfadd.vv`
  occurrences change from 40 to 8 and `vfmul.vv` from 34 to 2. These are
  static instruction counts; no dynamic frequency or target-cycle evidence is
  available, so the region's runtime importance remains unknown.
- Whole-function encoding/layout fingerprints differ for 1,824 of 1,860
  functions, but only 7 functions have changed mnemonic sequences. This shows
  why whole-function hashes cannot be interpreted as instruction changes.

V2 changes cost records and one emitted RVV function sequence without
changing the whole-workload count of vectorized loop sites, but it removes one
of two vectorized loop instances observed in `rot4p`. That is a concrete
compiler effect and a reason to scrutinize the candidate's expected behavior;
it is not yet evidence that the model is inaccurate or that performance will
improve or regress. The cost-to-decision trace is now bound at the loop and
cost-category level. The two inlined instances share one source line and GCC's
dump does not identify the specific source call argument; runtime importance
also remains unknown. More importantly, v2's FP add/multiply cost asymmetry is
not justified by the reviewed Saturn source. V2 stays a diagnostic candidate,
not an admitted hardware-performance candidate.

### V3: align the FP operation class with the pinned FMA datapath

After the source review above, an exploratory private v3 candidate applied the
same DLEN group cost to FP add/subtract/multiply. It keeps integer multiply
outside this rule because Saturn uses a separate segmented integer multiplier.
The patch SHA-256 is
`ff1a3e6f250751c454a6996ba88be3833492742340f1d670190958a70ce1ab7c`; its model
ID is `saturn-vlen256-group-fp`, and its private candidate ID is
`32acfdfa0a48c7d8a0238f462bb376bc298109efc1167a90e2f5311f88d95b83`. It was
built from a fresh pinned GCC tree at revision
`1b306039ac49f8ad91ca71d3de3150a3c9fa792a`; the produced GCC SHA-256 is
`1acb8400c6b5f0a363ae0dc270dad74d5801dfe82529887e2ae0df26db6ae2b3`. The
manifest still records self-review only, so this is a diagnostic build, not an
independently approved candidate.

The official NAB `test` validation completed under QEMU. Its actual output
bytes match role 2; source-tree and input hashes also match. The private
artifact-bound record is
`/scratch/trazzaque/saturn-cost-model-phase0/nab/structural-fp-v3/first-experiment-record.json`,
SHA-256
`780bedfa3d96d33dc20e274bafed42108727784322c30f7dfa17c99c34b46d7a`.
V3 charges FP add and multiply as 2 each in the first analyzed `rot4p` loop;
that loop remains rejected as unprofitable. Its `rot4p` mnemonic sequence is
identical to v2, with the same static RVV count (167) and the same function
instruction count (335). The direct v2-to-v3 ELF comparison found five changed
mnemonic sequences and no changed RVV sequence. This shows that making the FP
cost class internally consistent did not create an additional vector-code
change in this NAB test. It does not show whether v2/v3's shared vectorization
decision is good for Saturn performance. No F2 task or timing was run.

The independent cost-model review found that v3 is a useful structural
diagnostic, but not ready for an F2 pilot. The pinned RTL supports the direction
of charging FP add/subtract/multiply consistently: these operations use the
segmented FP FMA lanes. The source does not calibrate the proposed
`ceil(vector_width / 128)` multiplier to GCC's abstract `vector_stmt` cost
units, latency, throughput, overlap, or end-to-end cycles. V3 also applies the
same group multiplier to integer add/subtract, bitwise operations, and shifts;
the reviewed evidence does not yet justify those operation classes. Treat v3
as a falsifiable cost-model hypothesis, not a hardware-derived cost or an
admitted model. A separate readiness review confirmed the local artifact
bindings and identified fresh target preflight, diagnostic-flag equivalence,
and checking NAB's previous target failures as outstanding pilot gates.

### V4: FP-only rule with a reduction guard

V4 narrows the adjustment to floating-point elementwise add, subtract, and
multiply, and explicitly excludes reductions. Its patch SHA-256 is
`e7e6bdc127dcded3e56ba366fbda825a4c2ed84fb3d91862442e0394c0ed2fe4`; the
manifest SHA-256 is
`875c35edb04e16194cfa8124dc87eb952a9036898ec63bbcc02ec129a8113d12`. The
fresh pinned GCC build succeeded. Candidate ID is
`663dc18160dc6dbbc959f0bc69afa3be82513877483db442664327dfc542d909`, with
candidate GCC driver SHA-256
`c548b76155b722fc7153020c6007f3b5c442bca9757d6bfea7dd5405986680cf`. The
independent review approved this patch for diagnostic builds only. The
DLEN-based multiplier remains an uncalibrated hypothesis in GCC cost units.
The sanitized patch, manifest, and corresponding GCC license are preserved in
[`candidates/saturn-vlen256-fp-group-v1`](candidates/saturn-vlen256-fp-group-v1/).

A matched role-2 diagnostic build was regenerated with the exact no-op
compiler used for the stock control; its ELF is byte-identical to the frozen
role-2 artifact. In the `rot4p` trace, GCC reports two inlined `concat_mat`
loop instances at `molutil.c:1578`. It does not identify which inlined instance
maps to which of the two source call sites.

For the first analyzed instance, stock role 2 accepts `RVVM1DF` and vectorizes
the loop. V4 raises the modeled vector-body cost from 42 to 74 while retaining
the 53-unit prologue; GCC's profitability threshold rises from 4 to 18, and
the loop is rejected across the examined modes. The second instance remains
vectorized using `V16QI` in both builds. This is a matched compiler-decision
and code-generation effect, not a performance result.

The role-2-to-v4 ELF audit reports 8 changed mnemonic sequences and 1 changed
RVV sequence. Within `rot4p`, static instruction count changes from 498 to
335, RVV instruction count from 215 to 167, `vfadd.vv` occurrences from 40 to
8, and `vfmul.vv` from 34 to 2. The v4 and v3 `rot4p` mnemonic/RVV sequences
are identical; their only reported function-level encoding difference is in
`p_bracket`, with no RVV sequence change. Static counts do not establish
dynamic frequency or runtime importance.

The candidate passed official SPEC `test` validation under QEMU. Its
`hkrdenq.out` hash matches role 2 exactly. Diagnostic-on and diagnostic-off
candidate builds produced byte-identical ELFs
(`e7e5f629571c7997489e80a3a0b71c5c107b27fa0ccb3352feee2d104e5a2bca`). This
establishes local correctness and diagnostic-flag neutrality for this build;
it is not native Saturn validation.

The artifact-bound private record is
`/scratch/trazzaque/saturn-cost-model-phase0/nab/structural-fp-only-v4/first-experiment-record.json`,
SHA-256
`030fc77fcaa6fed4548a9f37ffef6d20e656319a6e52e176bfb429ee42b017ed`. It
binds compiler and patch identities, source/input and invocation hashes,
matched role-2/candidate ELF and output hashes, the cost-to-decision trace,
and private logs/dumps. No F2 task or target timing was run.

### Tune-only attribution control

To separate Saturn tune registration/default vector costs from the v4 FP
repricing, a fresh GCC tree at the pinned revision was built with only a
`saturn-refv256d128` tune registration. Its scalar tune fields copy Rocket's
values and it points at GCC's unchanged `generic_vector_cost`; it contains no
Saturn cost callback and no global estimate hook. The private patch SHA-256 is
`3550eb731398dd5764c9398123029e83912c287d93838f76e7e5ed5cc5671f12`; the
control candidate ID is
`9fb170aef47b083bafb32c890aa4d30602eb222879b5ca0275a3cd4ec548ae88`.

The control was built and validated with official SPEC `runcpu` for
`644.nab_s`, `test`, under QEMU. Its generated ELF hash is
`d9d47a3399f97ab5276d82da515a3ca0ea654781a23408ba936253910b08366f`, exactly
the hash of the matched role-2 ELF in the v4 experiment record. Its
`hkrdenq.out` hash is
`2d580a95e2e596f2e06485149e9d91880bf47ded5a5495a366a80d4cea2a9afd`, matching
both the recorded role-2 and v4 output hashes; the official test validation
reported success. Thus the tune registration and generic vector-cost defaults
alone do not change this test's executable. The v4 code-generation difference
is isolated to its additional FP repricing for this build treatment. This
attributes a compiler effect; it does not establish whether that effect is
better for Saturn.

The tune-only control's raw vectorizer-dump hash differs from the earlier
role-2 and v4 dump hashes. We do not infer semantic differences from those raw
hashes; the byte-identical role-2 ELF and existing artifact-bound v4
cost-to-decision trace provide the attribution. The control receipt, compiler
manifest, SPEC logs, binary, output and dump remain private under
`/scratch/trazzaque/saturn-cost-model-phase0/nab/tune-only-control/`. The
sanitized receipt SHA-256 is
`03cff4ed7476bc8feb3e4eb40db0bbbb098a47e09e0f64537e18f71f9db94f5d`.
There was no F2 execution, target-cycle collection, or performance result.

## CactuBSSN local structural screen (not a performance result)

To avoid relying only on the earlier NAB case, the official `607.cactuBSSN_s`
test input was screened with four compiler treatments: scalar role 1, generic
Rocket-tuned RVV role 2, a Saturn tune-only control using GCC's unchanged
generic vector costs, and the v4 FP-only structural model. The official SPEC
test validator passed for all four under QEMU. The three compared output files
(`gxx.xl`, `gxy.xl`, and `spec_test.out`) have identical hashes across all four
treatments. QEMU was used only for correctness; no runtime from these runs is a
performance measurement.

The role-2 and tune-only control ELFs have identical instruction sequences and
section layout (zero changed function, mnemonic, or RVV mnemonic sequences).
The v4 ELF differs from the tune-only control in 39 mnemonic sequences across
functions, including five RVV sequences; its `.text` section is 104 bytes
larger. The changed code is therefore attributable to the v4 FP repricing for
this treatment. Function-address/layout changes are not counted as separate
instruction-sequence changes.

The vectorizer dump comparison provides concrete, mixed code-generation
effects:

- In `StaticConf_ConfToPhysInPlace`, the loop at line 122 remains vectorized,
  but the selected mode changes from variable-length vectors to 16-byte
  vectors.
- In two `MoL_LinearCombination` OpenMP loops (lines 234 and 270), stock
  vectorizes one loop in each function; v4 vectorizes neither and reports that
  the vector version is not profitable. For one FP multiply statement in this
  region, the recorded vector-statement cost changes from 4 to 10.
- `ReductionNorm4` still reports 29 vectorized loops, while its static RVV
  mnemonic count changes from 245 to 251. GCC's marked reduction recurrence
  uses its existing reduction-cost path, but FP elementwise operations within
  the reduction-containing function are repriced and can change its lowering.
- The four inspected dumps contain 43 changed function/kind/location cost
  totals. These are GCC's modeled costs, not hardware cycles or a prediction
  of whole-program runtime.

This result passes the plan's local correctness and predicted-code-effect
checks for a second workload, but it is not a validated candidate win. Runtime
importance of the changed regions is unknown, the DLEN-based coefficient is
uncalibrated, and the vectorization rejections could help or hurt on Saturn.
The private artifact-bound record is
`/scratch/trazzaque/saturn-cost-model-phase0/cactu-probe/first-experiment-record.json`
(SHA-256
`f554fdd81a1cb24f1218fc388969ccada2033f6ff0f5f646f45c8828f74ee68c`). Raw
SPEC material, build trees, disassembly, compiler dumps, and logs remain
private. No F2 run or target timing has occurred.

The first v4 build attempt stopped because the home NFS volume was full while
SPEC wrote its build log. The failed tree and all Cactu build/run/executable
artifacts were preserved under the private scratch phase-0 directory before
SPEC's benchmark-scoped cleanup reclaimed space. A fresh v4 build on a unique
label then completed in 311 seconds and passed official validation. This was a
storage failure, not a compiler or workload failure. The SPEC working build
directory now points to the private scratch volume; no historical MCF/NAB
results or the separate Boom build were removed.

## NAB local evidence (not a performance result)

V1 through v4 NAB test executables were built with vectorizer diagnostics.
Each official SPEC `runcpu --action=validate --size=test` completed with the
harness's success result under QEMU. The metadata's supplemental validator
checks only that success line; the private v2/v3 experiment records separately
bind actual output hashes, which match role 2 byte-for-byte. These are local
correctness screens, not native Saturn validation receipts, and no performance
claim follows from them.

V1 evidence is in `/scratch/trazzaque/saturn-cost-model-phase0/nab/structural-v1/`;
v2 evidence and its record are in the private
`/scratch/trazzaque/saturn-cost-model-phase0/nab/structural-local-v2/`;
v3 evidence and its record are in the private
`/scratch/trazzaque/saturn-cost-model-phase0/nab/structural-fp-v3/`. These
directories are outside Git.

To test whether diagnostics perturb code generation, role 2 and v3 were each
rebuilt through SPEC with `-fopt-info-vec-all` and `-fdump-tree-vect-details`
removed, using the same respective compiler and remaining target flags. Both
no-diagnostic ELFs are byte-identical to their diagnostic-enabled counterparts:
role 2 `d9d47a3399f97ab5276d82da515a3ca0ea654781a23408ba936253910b08366f`,
v3 `da5d8c0bc98ed1e5c331e09a21d0ff180e66e651a7821a1337955faeb1392432`.
The successful private builds and hashes are recorded in
`/scratch/trazzaque/saturn-cost-model-phase0/nab/diagnostic-flags-equivalence.json`
(SHA-256
`215afa6493eba673bab6dd8c5098be671938d5c16bc9c4a4cc0e6cba8f5880fa`). The
expanded record also includes v4's exact diagnostic-on/off ELF match, recorded
in its private experiment record above.

Vectorizer dumps contain accepted and speculative/rejected analyses. An
aggregate dump count or sum of `vector_stmt` costs is not an observed runtime
cost. The v2 private experiment record binds matched source and input
identities, invocation records, compiler and ELF hashes, the `rot4p`
cost-to-decision trace, emitted code delta, and unknown runtime importance.
Its SHA-256 is
`707026180af99eeccf20123754080746cda85a8f5e7273c93f9961428bb5502d`. The v3
record makes the same bindings after correcting the FP add/multiply cost
asymmetry; its SHA-256 is
`780bedfa3d96d33dc20e274bafed42108727784322c30f7dfa17c99c34b46d7a`. The v4
record above adds the reduction guard and matched cost-to-decision evidence.
These records show official SPEC test validation under QEMU and byte-identical
output to role 2. They remain local correctness/compiler-effect records, not
hardware evidence. Runtime importance is unknown. No F2 task, paired timing,
or target performance run has started.

## Implementation already in the repository

- Opt-in vectorizer diagnostics and cost-dump audit tooling.
- ELF comparison that preserves instruction encoding, relocation, and layout
  changes while reporting separate mnemonic and RVV mnemonic sequence counts.
- Versioned structural-patch admission with exact patch/review hashes, source
  revision and file hashes, an allowlist, and fixed Saturn tune identity.
- Isolated structural builds from pinned pristine source trees.
- Role-3 structural-candidate binding to `-mtune=saturn-refv256d128`; roles 1
  and 2 retain the Rocket tune.
- No-op compiler provenance for tools, sysroot, and resolved runtime files.

## Next gates

1. Complete an independent review of the Cactu cost-to-decision trace,
   especially the two lost FP loops and the vector-mode change. Confirm that
   the Cactu changes follow from the intended operation-class callback and
   record whether the reduction-containing code effects are expected.
2. Recheck the fixed Saturn manager/worker with fresh admission and preflight.
   Confirm the worker is idle and the accepted image/driver/guest identities
   match the plan before staging Cactu artifacts.
3. If the candidate remains justified after that review, perform the plan's
   two fresh role-2/no-op readiness pairs, then one fresh role-2/v4 pilot pair.
   Keep role 1 as the frozen scalar context; do not restart the MCF/NAB loops.
   A pilot is not a performance confirmation.
4. Keep SPEC inputs, binaries, raw logs, disassembly, and raw compiler dumps
   private. Push only sanitized code, hashes, and status documentation.

## Cactu handoff and compiler provenance readiness

The prior manager bundle format assumed the original frozen GCC executable,
one input, one output, and a Rocket-tuned role 3. Those assumptions did not
match this experiment: the compiler treatments use a matched no-op GCC build
epoch, role 3 is Saturn-tuned, and Cactu has two official test inputs and three
validated outputs. Rather than weaken the old intake, schema v2 adds explicit
compiler snapshot/build provenance, target tune, structural model manifest,
and patch hash checks. Schema v1 remains supported for previously admitted
bundles.

`produce_cactu_cost_model_bundles.py` packages the already-built role 1, role 2,
and v4 role 3 artifacts without rebuilding or rerunning them. It verifies the
receipt ELF/output hashes, checks each of the three output files byte-for-byte
against the official `507.cactuBSSN_r` test references, audits the ELF, and
keeps only the exact SPEC success line from the raw log. The raw SPEC command
file is deliberately excluded because it records process environment data.
Role 2 and role 3 have identical packaged inputs, argv, stdio paths, and
expected outputs.

The producer ran the manager-side verifier on each new bundle, then a separate
verification pass accepted all three. A role-2/v4 parity check confirmed equal
input, argv, stdio, and output hashes; a tampered structural patch was rejected.
No manager host performed an intake transaction. The role 1, role 2, and v4
role 3 manifest SHA-256 values are respectively
`3181536059c64460f9d957f1d4b4c2bece0ed2b7ec89fc608832d6480a0c70f1`,
`4187da4c9978e1780f0e876f16807cb8ba28d7795d071cf1e7412dcdbe3e4b2b`, and
`f418a1d35fa2e76437970d9783e58e3afed6d962d547630f51720b8c1af42292`. The
private transfer archive SHA-256 is
`41421c8275c6ad2aa46aca0b6f1663929b82fa878ba3ad892f8c666fc2bf066a` (23,326,720
bytes); its member paths, modes, ownership metadata, manifests, and every
payload digest were independently checked. The updated private
manifest/provenance receipt SHA-256 is
`0d3734654f803e097984608315e51783e151265c663e72d807e6a1c7fa927707`.
The bundles and licensed material remain private under the phase-0 scratch
area. These are content identities, not F2 receipts or performance results.

The current execution host has no mounted Saturn manager lane or AWS CLI, so
no fresh worker preflight or hardware task was possible in this step. The
bundles are ready for transfer/intake after the manager deploys the v2 verifier.
Then resume with two fresh role-2/no-op readiness pairs and, if they pass,
exactly one role-2/v4 correctness-and-collection pilot. Do not treat the
small SPEC test input as a performance result; select the authorized workload
size for later performance evaluation and preserve the same inputs within each
pair.

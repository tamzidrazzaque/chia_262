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

## NAB local evidence (not a performance result)

V1, v2, and v3 NAB test executables were built with vectorizer diagnostics.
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
`1ab5aaf706323d0070fc7cd53751cd0ac2e98ccb1a8eb2381581e7f401cd0b75`). This
establishes diagnostic-flag neutrality for these two NAB test builds only.

Vectorizer dumps contain accepted and speculative/rejected analyses. An
aggregate dump count or sum of `vector_stmt` costs is not an observed runtime
cost. The v2 private experiment record binds matched source and input
identities, invocation records, compiler and ELF hashes, the `rot4p`
cost-to-decision trace, emitted code delta, and unknown runtime importance.
Its SHA-256 is
`707026180af99eeccf20123754080746cda85a8f5e7273c93f9961428bb5502d`. The v3
record makes the same bindings after correcting the FP add/multiply cost
asymmetry; its SHA-256 is
`780bedfa3d96d33dc20e274bafed42108727784322c30f7dfa17c99c34b46d7a`. Both
records show official SPEC test validation under QEMU and byte-identical output
to role 2. These remain local correctness/compiler-effect records, not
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

1. A narrowed v4 patch is staged privately at
   `/tmp/saturn-vlen256-fp-only-v1.patch` (SHA-256
   `e7e6bdc127dcded3e56ba366fbda825a4c2ed84fb3d91862442e0394c0ed2fe4`). The
   independent reviewer approved it for a diagnostic build after confirming
   FP-only operation coverage and the `vect_is_reduction` guard. This is not
   target-performance approval; the DLEN-based multiplier remains an
   uncalibrated hypothesis in GCC cost units. The build is underway from a
   fresh pinned source tree in `/tmp/saturn-vlen256-fp-only-v1-build/`.
2. Complete the v4 build, then repeat the compiler-decision, ELF, and local
   correctness trace. Preserve v1-v3 unchanged as diagnostic evidence.
3. Map the two inlined `concat_mat` loops to source call sites if GCC's inline
   provenance allows it. Runtime importance remains unknown; do not infer it
   from static instruction or dump counts.
4. Before any target task, check NAB's prior target-side failures and select a
   workload that is both safe on the accepted image and actually exercises the
   revised rule. Then perform fresh admitted manager/worker preflight and the
   plan's readiness controls. The earlier MCF/NAB services are stopped; do not
   restart those loops.
5. Keep private output hashes and official SPEC validation evidence bound to
   the candidate; do not move licensed files or raw compiler dumps to Git.

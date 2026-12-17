# Comprehensive Saturn GCC cost model V2

This directory contains the comprehensive Integrated V2 implementation and
historical profiles/experiments. The final campaign selected the integrated
i009 profile documented in `integrated-rocket-saturn-campaign-20261208/`.
Statements below that say “pending” or “experimental” describe the status at
the time of those individual V2 screens; they are not the final campaign
status. See the repository-root `SATURN_RESEARCH_ARCHIVE.md` for the closeout
entry point.

## Implemented model components

The V2 source patch keeps the existing Saturn memory and integer DIV/REM
interfaces and extends existing GCC cost consumers with independently
configurable controls. Frozen V2 profiles retain their original 34 fields and
hashes. The renderer accepts those immutable profiles by defaulting the two
round17 beat-service controls to zero; the separate round17 candidate profile
uses all 36 fields:

- A `cost_vlen_bits` parameter configures the likely scalable-width estimate
  used by the Saturn vectorizer cost hook. Zero preserves GCC's prior estimate.
- `cost_dlen_bits` supplies the physical-width denominator for operation group
  calculations.
- Integer ALU (add/subtract/bitwise/shift/unary) and multiply have independent
  issue and physical-group service controls. They are currently neutral; the
  code exposes ablations without asserting distinct integer coefficients.
- FP add/subtract, multiply, FMA, divide, square root, compare, and conversion
  each have independent issue and service parameters. Streaming classes use
  `issue + ceil(estimated vector register bits / DLEN) * group_service`;
  divide/square root use `issue + estimated elements * element_service`.
  These replace the generic `vector_stmt` record only when the class is
  non-neutral. FP reductions are excluded so their recurrence and finalization
  remain on GCC's existing reduction path. This is a structural compiler-cost
  proposal, not a cycle model.

Existing compatible controls cover indexed setup; direct-strided load/store
request, issue and entry; and integer DIV/REM issue and estimated-element
service. The V2 profile selects the frozen V1 settings and enables experimental
physical-group treatment for FP add, multiply, and FMA. The tested multiply-add
probe charged separate multiply/add vectorizer records; its final assembly
contracted to `vfmadd.vv`, so the FMA-specific cost parameter was not shown to
reach that profitability decision. FP divide/sqrt, comparison, and conversion
controls remain neutral pending operation-specific reach and cost-record
screening. The selected profile is an executable experiment, not evidence that
each enabled term affects compiler decisions. All profile values are emitted explicitly;
`ablation-profiles.json` defines independent removal controls.

V2 implements configurable formulas for integer DIV/REM; integer ALU and
multiply; operation-class FP; likely vector width and physical-group inputs;
indexed setup; direct-strided issue/request/entry; ordinary contiguous
extra-beat demand; and experimental scalar/vector loop control. Existing
parent behavior remains for segmented NF transposition, indexed address
generation beyond setup, spill costing, reduction recurrence/extraction,
permutation/transfer synchronization, and overlapping decoupled sequencers.
The segmenter has a reachable `segment_permute_N` path, but current research
shows per-field record multiplicity and direction/EEW/VL effects that the
fixed table does not represent. The initial NF2 residual-service hook missed
the ordinary-C AoS load because GCC entered the cost hook with a non-null SLP
node and an unfinalized `VMAT_INVARIANT` access type, despite exposing a raw
DR interleave group of size 2. The revised default-off path uses that
pre-lowering DR group identity without depending on the SLP-node or access-type
labels. In this probe, residual-service cost=1 changes vector-loop cost from
4 to 8; enabling contiguous-load extra-beat=4 adds no further charge. The
final `vlseg2e32.v` assembly remains byte-identical. This supports cost-hook
reachability and the local double-count guard, not the coefficient, hardware
behavior, correctness of a new binary, or target performance. The primary V2
profile remains neutral for this component. The spill estimate does not yet see relevant
LMUL stress, extraction perturbations did not change assembly, and no
source-grounded GCC consumer currently represents sequencer overlap. These
are concrete blockers, not claims that the hardware work is absent. The
store-request-zero and scalar-IV candidates are not enabled in the main
profile.

## Balanced direct-strided loop-control candidate

`loop-control.patch` adds three independent, default-off controls to V2:

- relevant scalar induction updates omitted from scalar iteration records;
- a recurring scalar backedge in the scalar comparison;
- a recurring vector backedge in the VLA comparison.

The hook runs only for fully-with-length loops where RISC-V cost collection
observes a native direct-strided store. The scalar-IV term skips artificial
IVs, updates already charged as scalar records, and updates without relevant
loop uses. This avoids charging the same update twice. Use
`profiles/direct-strided-balanced-loop-control-candidate.json` to exercise the
balanced CHIA round3 candidate while `profile.json` keeps these controls off.

CHIA proposed this structural change after two operation-group ablations
changed estimated FP body cost without changing thresholds or assembly. It
predicts a vectorization boundary at s2102 N17, with N23/N24 as rejection
checks because the prior scalar-IV-only candidate regressed there. The balanced
candidate is buildable and compiler-local until correctness and target
performance are validated; the earlier scalar-IV results do not establish its
performance.

## Source and build provenance

`source.patch` adds operation-class controls and makes the existing likely-width hook
configurable. Its GCC base revision and per-file before/after hashes are in
`source-manifest.json`. The source is an existing integrated Saturn GCC 15.1
scratch tree, not a clean Git checkout. The exact modified-file before hashes
bind the patch base; no new full source archive was created. The existing configured build is reused at
`/scratch/trazzaque/Corey/saturn-store-request-split-v1-build-20261205/build-fullsource`.
Build and correctness status are updated in the manifest only after the actual
compiler command completes. The scratch source-before copy and private build
logs stay outside Git.

## Commands

Validate and render the complete profile:

```sh
python3 examples/rocket_cost_model/candidates/saturn-comprehensive-v2/profile.py \
  examples/rocket_cost_model/candidates/saturn-comprehensive-v2/profile.json \
  --tune saturn-refv256d128
```

Unit checks:

```sh
python3 -m unittest discover -s examples/rocket_cost_model/candidates/saturn-comprehensive-v2/tests -v
```

For all profiles, preserve identical ISA/ABI/optimization flags and source
inputs. Compare external stock, Saturn parent behavior, numerical-only-28,
Integrated V1, V2, and the explicit ablations. Build correctness controls and
inspect compiler traces/assembly before target evaluation. Never infer target
cycles from QEMU or translate cycles to GCC cost units.


### Contiguous memory request sensitivity

The V2 GCC hook now has independent beat-width and extra-beat coefficients for ordinary `VMAT_CONTIGUOUS` vector loads and stores. The existing vector load/store record remains the base instruction/first-beat cost. The optional term adds only extra estimated physical beats, using GCC's likely vector-width estimate and a known nonnegative misalignment offset. It does not apply to indexed, direct-strided, segmented, reverse, permuted, or unknown-misalignment accesses.

The primary V2 profile keeps both extra-beat coefficients at zero. `profiles/contiguous-extra-beat-sensitivity.json` sets them to one GCC cost unit per extra 128-bit beat for compiler-local sensitivity analysis. This uses the Saturn 128-bit maximum contiguous request payload as a structural width hypothesis; the coefficient is not a target-cycle conversion and is not hardware-calibrated.

CHIA round17 adds `contiguous_load_beat_service` and
`contiguous_store_beat_service`. These controls charge every estimated physical
beat, including the first, while retaining GCC's generic per-vector-operation
load/store cost as the issue charge. They apply only to ordinary contiguous
accesses. For each direction, the full-beat service term and legacy extra-beat
term are mutually exclusive to prevent duplicate service charges. Both new
controls default to zero, preserving the selected V2 behavior. The diagnostic
profile `profiles/contiguous-store-beat-service-4.json` is a falsifiable
compiler-cost experiment, not a cycle conversion or promoted model. It still
requires an isolated compiler build, correctness checks, assembly/cost-trace
review, and target evaluation.

`profiles/contiguous-store-extra-beat-4.json` is the exact store-only CHIA
round7 candidate (load cost remains zero). The matched full portable-TSVC
translation-unit screen found normalized instruction-stream changes in 13 of
158 functions, but only four functions changed opcode sequences; `s2102` was
unchanged. This is compiler-local screening only, not evidence that all changed
functions execute or that the candidate improves runtime. The separate
N8/N16/N32/N64 probe factorial passed 16/16 QEMU full-array checks. Full-TU
TSVC correctness and Saturn timing remain open.

The `all-implemented-mechanisms-diagnostic` profile sets every implemented V2
control to a nonzero diagnostic value. It is intentionally not a promoted
profile: several coefficients have no target calibration, and it exists to
make interactions and ablations executable in one compiler. Parent behavior
remains available through the explicit `parent-cost-behavior` ablation; the
selected profile stays conservative.

`profiles/comprehensive-structural-v2-experimental.json` is a single
whole-model experiment that activates the implemented integer ALU/multiply and
DIV/REM formulas, operation-class FP formulas, VLEN/DLEN group estimate,
full-beat contiguous service, direct-strided entry/issue/load/store request
terms, indexed setup, and the segmented-load residual. The previous scalar-IV
regression is retained as evidence: the three loop-control values are
independently configurable but zero in this frozen profile. Likewise, strided
store request remains nonzero; the exploratory request-zero setting is not
generalized. Coefficients are GCC cost units, not cycle estimates. This profile
is an experimental candidate, not a promoted model.

The exact profile compiled against the mixed ordinary-C suite and passed its
full-array QEMU correctness oracle. QEMU's `rdcycle` scale gate failed, as
expected for this non-target environment, and emitted no timing result. The
local record is
`hardware_review/characterization/comprehensive-structural-v2-local-validation-20261208.json`.
The isolated compiler build and the target-required profile have not yet been
evaluated on FireSim. Do not infer target performance from QEMU or from this
code-generation screen.

The initial segmented-load reachability screen remains recorded in
`hardware_review/characterization/comprehensive-v2-segmented-nf2-load-hook-screen-20261207.json`;
the follow-up implementation and cost trace are in the round12 proposal and
evaluation records. The prior full-array QEMU pass applies to the original
probe binary. The revised compiler has no new target correctness or timing
result, so retain this as an experimental ablation rather than a promoted cost.

CHIA round8 consumed round7's factorial and full-TU codegen feedback, validated
the store-only proposal against registry v36, and requested target timing of
the existing candidate before selecting any further coefficient. It made no
performance prediction and introduced no new cost term. The proposal and the
new immutable V2 context are recorded in registry v37.

Round9 consumes the full-TU and factorial evidence and asks for one target
comparison of V2 N32 baseline versus store-only extra-beat=4. Both exact ELFs
pass the full-array QEMU oracle, but this candidate-versus-V2 result is not a
stock-GCC comparison and no target timing has been collected. The all-controls
local mixed-kernel screen found no change: both profiles estimate vector/scalar
costs as 7/2, keep the loop scalar, and emit byte-identical assembly. This is a
negative interaction result for one kernel. Profile tests, proposer tests,
model/profile/registry validation and `git diff --check` pass. The last worker
preflights are stale.

### Round13 FP DIV boundary follow-up

The default V2 FP-divide profile remains `fp_div_element=0`. In the ordinary-C
array-divide probe, `fp_div_element=1` preserved the V2 parent's RVV code, while
8 crossed the local profitability boundary to scalar `fdiv.s`. Both binaries
now pass a full-array QEMU oracle for N=257 using the same source and all other
profile values fixed. This validates functional execution of these two
compiler outputs only. It does not establish Saturn timing or justify setting
the parameter globally. CHIA round13 therefore requested a balanced parent vs
8 target measurement and explicitly selected no coefficient. See the immutable
proposal and QEMU record in the characterization directory.

### Round12 segmented group consumer follow-up

The earlier access-type/SLP reachability issue was corrected by carrying the
pre-lowering DR interleave-group size into the V2 cost hook. The probe changes
the estimate from 4 to 8 for residual service 1, and combined residual+beat
cost remains 8; final `vlseg2e32.v` assembly is unchanged. The primary V2
profile keeps the component neutral. The revised compiler passes the N64 full-array QEMU oracle; target
evaluation remains pending.

The revised NF2 probe's QEMU record is `hardware_review/characterization/comprehensive-v2-segmented-nf2-qemu-correctness-20261207.json`. Residual=0 and residual=1 binaries are byte-identical; the parameter changes only the profitability estimate in this case.

## Frozen i009 source patch

`i009-cumulative.patch` is a flattened patch from pristine GCC parent
`1b306039ac49f8ad91ca71d3de3150a3c9fa792a` to the final measured i009 source
snapshot. It removes the earlier scratch-tree patch prerequisite. Its SHA-256,
all 13 source postimage hashes, and final xgcc/cc1 identities are in
`i009-cumulative-patch-manifest.json`. The model/profile and result are described
in `../../../../integrated-rocket-saturn-campaign-20261208/`.

The patch modifies GCC source files under their existing upstream GPL terms;
the patch does not change or replace GCC license notices. The complete GCC
source tree provides `COPYING3` and per-file headers when applying/building it.

# Saturn structural cost-model implementation status

Updated December 1, 2026 UTC. This status follows
[SATURN_COST_MODEL_PLAN.md](SATURN_COST_MODEL_PLAN.md). Licensed SPEC inputs,
source-derived dumps, binaries, assembly, and raw run logs remain in private
storage; this report records only sanitized identities and aggregate findings.

## Current progress: December 1, 2026

## Stride-176 compiler decision / FireSim pilot

The same-compiler fixed-trip screen and target pilot are complete. At trip
counts 1, 2, 4, 8, and 16, Saturn x1 emits scalar code through N=4 and RVV at
N=8/16; the direct-strided x2 profile stays scalar and its ELF is byte-identical
to the scalar control. Rocket-tuned GCC emits RVV only at N=16.

On the accepted VLEN256/DLEN128 image, one FireSim run produced 35 valid rows
each for scalar and Saturn x1. Their median raw `rdcycle` per call was 39.006
vs. 109.020 at N=8 (+179.5% for x1) and 73.006 vs. 160.538 at N=16 (+119.9%).
The x1 RVV choices were slower in this hot 176-byte-stride microkernel. This is
useful preliminary feedback for the x1/x2 profitability boundary, not an
application result or a calibrated coefficient. Seven trials occurred inside
one boot; cycle semantics have not been independently certified. The raw
three-role task failed overall because Rocket exited status 2 at N=16, trial 5
after 33/35 rows. Those partial Rocket rows are excluded, and no retry was
performed. The guest had one successful UART completion, clean shutdown, a
passing VLEN256 probe, and idle worker postflight. See
[`hardware_review/characterization/stride176-compiler-v1/`](hardware_review/characterization/stride176-compiler-v1/)
for sanitized measurements; raw logs remain private.

## TSVC-RVV workload transition audit and smoke preparation

An independent source audit examined upstream
[`nthu-pllab/tsvc_rvv`](https://github.com/nthu-pllab/tsvc_rvv) at
`70718d5eaf03e8112be95d1f7439f81278f13881`. The upstream checkout remains
untouched. A source-only private overlay is being used for smoke preparation;
preserve the permissive UIUC/Polaris license and attribution terms if we vendor
it.

The suite has individual function selection, scalar `tsvc_novec`, vectorized
`tsvc_vec`, a `VEC_BYPASS=1` profitability control, staged C transformations,
FP32 RVV intrinsic references with LMUL1/2/4/8, and a `USE_CYCLE` counter mode.
The bypass disables cost-model profitability vetoes; it does not bypass ISA
legality. Its intrinsic references are not assumed optimal. The audit found
uninitialized-`vl` loop-increment behavior in at least `s000_ref` and
`s4115_ref`; audit any selected reference and repair only a private derived
copy. The suite's default timing is host wall-clock, while its `SIMULATOR=1`
path reads `instret` by default or `cycle` with `USE_CYCLE`. There is no
explicit end-read serialization fence. It uses fixed problem sizes (LEN_1D
32000, LEN_2D 256), checksum-level comparison, FP32 only, and no runtime
short-trip selector.

The stock installed RISC-V Linux GCC 15.1 does not accept the Saturn tuning
name. The existing-tree incremental profile-enabled GCC accepts both
`-mtune=rocket` and `-mtune=saturn-refv256d128` with the expected scalable RVV
flags; its driver/frontend hashes are recorded in
`candidates/saturn-memory-cost-profile-v1/same-compiler-profile-screen.json`.
The TSVC agent built four private static Linux role ELFs with this compiler:
scalar, stock (`-mtune=rocket`), Saturn, and Saturn `VEC_BYPASS=1`. Intrinsic
references reuse the Saturn ELF. ELF ABI/disassembly checks pass locally; no
TSVC ELF has been executed under QEMU or on a worker. The private patch for
uninitialized-`vl` increments in `s000_ref`, `s1111_ref`, and `s4115_ref` is
not runtime-validated. For `s000` and `s1111`, stock, Saturn, and bypass all
vectorize and emit identical normalized C-loop assembly; scalar does not
vectorize. The explicit references use e32,m8, while compiler-generated loops
use e32,m1. The selected pilot therefore establishes buildability and codegen
comparisons, but the two C kernels do not expose a cost-policy decision
difference. The role hashes and offline findings are in
`hardware_review/tsvc-rvv-pilot/`. Before TSVC becomes the primary CHIA
workload, prove its Linux guest execution, `cycle` counter semantics,
timing overhead/boundaries, per-kernel correctness, and clean Saturn shutdown.
Keep `s242` and `s4115` held out for the first calibration; retain our custom C
kernels for FP64, integer, stride, and short-trip coverage. SPEC results remain
preserved as earlier evidence and later generalization tests.

- Manager reconciliation tied Cactu `pilot-role2` to the former busy worker: its plan identifier matched live FireSim `+prog0`, and the stage receipt bound that worker. The stage ended with return code 1 after 17,979 seconds. It had no stage-local watchdog cleanup receipt, so watchdog attribution remains an inference from duration and the prior budget. The detached process/screen was confirmed orphaned and stopped through the reviewed exact-job cleanup helper, which revalidated PID/job/driver hash before TERM. UART and cleanup receipt are outside the Cactu stage at private `recovery-evidence/cactu-pilot-role2-orphan-20261201/`. Postflight found no FireSim driver/screen and passed idle preflight with 14.33 GB free. The separate accepted worker was not touched and previously passed idle preflight with about 50.65 GB free. All six old Cactu plans remain preserved; two run attempts ended rc=1 and four never started. Cactu is deferred pending meaningful improvements on development workloads.

- The revised case-isolated FP64/RVV microbenchmark v6 passes all 60 QEMU
  configurations and 420 timed functional repeats. The target guest completed
  and powered down cleanly with all 481 expected CSV rows. Of 84 scalar
  repeats, all passed. Of 301 attempted vector repeats, 180 failed output
  checks; another 35 repeats were skipped after five vector warmup failures.
  All vector VL readbacks matched. Failures were in add/FMA; multiply had no
  failed repeat. Thus 205 correctness-passing repeats remain eligible for
  preliminary per-case timing summaries, not a pooled FP score. In correct
  vector multiply cases, the four-chain adjusted median was 0.965
  cycles/vector-op at VL1/2 and 1.458 at VL3/4, qualitatively tracking the
  predicted one-versus-two DLEN128 groups. This is one-run preliminary evidence,
  not a GCC cost-unit conversion. The 4,542,797,492 target cycles are whole-run
  cycles, not workload timing. QEMU cycles remain explicitly non-hardware
  timing. The sanitized 60-case summary is in
  hardware_review/characterization/fp-v6/; raw UART and CSV remain private.
- The bounded target readback diagnostic returned the expected VL1 result for
  repeats 0–6, then returned 200002 instead of 200001 on repeat 7. A guest
  kernel sync Oops followed, and UART output stopped. The task was stopped
  within its diagnostic scope; worker idle postflight passed. The attempt is
  preserved as a correctness failure, not a performance sample. No inference
  about the initiating cause is claimed.
- The published FP target CSV, summary, and UART hashes were verified against
  the private manager artifacts and bound to the F2 guest run; local QEMU
  outputs have distinct hashes. The only complete RVV FP family is multiply.
  Its 84/84 passing repeats are now summarized across VL and 2/4/8 independent
  chains in the fp-v6 README. Treat four-versus-eight chain VL1/2 as a plateau;
  VL3/4 at eight chains is slower in adjusted values, with control-amortization
  and one-boot limitations stated. Add/FMA failures remain documented and are
  not being debugged further.
- The width-only role-3 NAB pilot completed on worker 1 using the frozen
  sample-6 input/reference and cycle wrapper. The official SPEC output
  validator passed tolerance: 1 of 17 numeric tokens differs by 2.12e-5
  relative, below the 0.01 threshold. Workload invocation cycles were
  33,983,325,276; the existing stock sample is 33,525,364,716, a +1.366%
  unpaired exploratory difference. Whole-boot cycles were 38,062,468,292.
  The candidate is not an exact-output hash match and this single comparison is
  not a confirmed regression or speedup. Worker 1 passed idle postflight.
- The direct-assembly vector-only memory screen remains recorded separately at
  `hardware_review/characterization/memory-v1/`: 18/18 warmups and 126/126
  repeats passed, with 3,903,277,457 whole-boot cycles. The distinct
  scalar-control extension completed one accepted-image target run. It passed
  36/36 warmups and 252/252 repeats; actual VL matched requested VL in every
  row; there were no failures or skips. Workload controller and FireSim exited
  successfully, the guest powered down, and fresh worker postflight found the
  worker idle. Whole-boot cycles were 4,035,591,947, not a workload-only
  measurement. Its per-case target summary and limits are in
  `hardware_review/characterization/memory-scalar-v1/`; raw CSV/UART remain
  private, with their hashes in the summary.
- The existing proposal-only CHIA path then completed one real Codex call using
  `gpt-6-sol` and the hash-bound scalar-memory evidence manifest. The generated
  indexed-memory setup/request proposal and its review are recorded beside the
  characterization. Review accepts it as a hypothesis only: GCC's cost site
  sees estimated lanes (`cnunits`), not runtime VL or mask density;
  scalar/vector timing is qualitative; and direct-strided needs its own
  ablation rather than being folded into indexed costing. That proposal call
  itself did not build or dispatch anything; the follow-on local GCC work is
  recorded below.
- The scalar-control run qualitatively preserves the earlier vector-only
  pattern: contiguous operations are nearly flat across VL, indexed load/store
  cost grows from about 7 adjusted cycles/body at VL1 to 12 at VL2 and 18 at
  VL4, and strided load/store shows grouped scaling. Scalar control bodies are
  about 1/2/4 adjusted cycles for counts 1/2/4 (about one per active element).
  The prior vector-only boot has different ELF and run identity; its vector
  values are descriptive unpaired context, not pooled with this extension.
  Both screens use hot fixed addresses and do not characterize streaming
  bandwidth or GCC cost units.
- The direct-assembly unsigned integer DIV/REM suite completed one accepted
  Saturn target boot on worker 1. All 54 cases passed, including scalar
  `divu`/`remu` and RVV `vdivu.vv`/`vremu.vv` for e32/e64, VL1/2/4, and 1/2/4
  independent chains. The sanitized per-case result is
  `hardware_review/characterization/int-divrem-v1/target-summary.json`; its
  SHA-256 matches the private manager summary, and source/UART/FireSim evidence
  confirms the cycle fields are target `rdcycle` despite the ELF's baked
  `qemu_not_timing` display label. e64 four-chain vector cases cluster near
  67–68 adjusted cycles per active element, versus about 64 adjusted cycles
  per scalar operation, consistent with serialized element service through
  the shared iterative divider. Every case has one sample and no variability
  estimate. The correctness-passing e32 `vremu.vv` VL4/four-chain row is a
  high outlier (90.36 adjusted cycles/element); it remains visible and is not
  used to fit a coefficient. These data motivate a per-estimated-lane
  unsigned DIV/REM cost hypothesis, not a calibrated GCC cost or application
  performance claim. Worker 1 passed idle postflight; worker 2/Cactu was not
  touched.
- Workload reach for unsigned vector DIV/REM is not confirmed in the inspected
  NAB, MCF, or Cactu builds. The target suite establishes that the instruction
  class is measurable, not that changing its cost would affect these
  applications. Keep an application-facing DIV/REM change deferred until a
  matching GCC cost record is found in a workload dump.
- The data-movement source audit distinguishes register permutations and
  scalar/vector transfers from indexed memory gathers. Current checked-in
  workload evidence does not bind `vec_perm`, transfer, or final reduction
  records to dynamic hotness in NAB/MCF/Cactu. Existing opcode counts remain
  reachability clues; do not tune these classes from them alone.
- A neutral structural GCC patch, `saturn-vlen256-native-memory` v1, is
  drafted and manifest-bound. It retains width-only behavior and routes only
  Saturn native indexed/strided IFN cost records through the existing vector
  gather/scatter categories, preserving `cnunits` and `vect_body`; the current
  numeric weights remain 1, so it should be cost- and code-neutral versus the
  same width-only baseline. The independent source review supports its scope.
  The patch applies to a fresh pinned GCC tree and its allowlist/test updates
  pass; the isolated GCC 15.1.0 build completed. Controlled native gather and
  scatter tests changed only cost categories: 143 records, aggregate costs,
  vectorization choices, and assembly matched the same width-only compiler with
  the hook disabled. A Rocket-tune control retained scalar-load costing. This
  neutral test does not calibrate a memory coefficient or imply a performance
  candidate. The first target memory screen is complete; the audit records its
  per-pattern data and the next indexed-versus-strided costing hypothesis.
- A follow-on direct-strided split was independently source-reviewed and
  compiled in an isolated incremental GCC tree. It adds distinct direct-strided
  request-cost records only; there is no setup term. At multiplier 1, the new
  per-lane category exactly matches the prior scalar-load/store lane surrogate.
  In the actual NAB `molutil.c:603` path, the dump records
  `.MASK_LEN_STRIDED_LOAD` at byte stride 176 and reports four direct-strided
  load-request records at cost 1 each; the parent charged four scalar-load
  units for the same total. All 20 NAB C objects compiled with
  exact retained role flags are byte-identical to setup=1; the focused object
  hash is `302c7321c534d0a56a21a2ea303bc34a79ec75e12932662fe07532a1ce6ce542`.
  The ordinary Rocket control also matches byte-for-byte and emits no strided
  categories. This validates source reachability and neutral accounting, not a
  cost improvement. No new ELF link, QEMU/SPEC harness run, or FireSim run was
  made. The prototype and its exact patch/review binding are under
  `candidates/saturn-vlen256-direct-strided-split-v1/`; it remains layered and
  manager-inadmissible pending flattening and exact official validation.
- A separate multiplier-4 sensitivity patch changes only the new direct-strided
  request multiplier. Across matched full NAB object builds, four objects
  differ: `molutil.o`, `molio.o`, `regex-alpha/regcomp.o`, and
  `select_atoms.o`. Direct-strided loops no longer vectorize in those units;
  the detailed `molutil.c:603` trace explicitly rejects the vector loop as
  unprofitable after charging the higher request cost. Other loop diagnostics
  lack detailed cost traces, so their exact rejection mechanism remains open.
  x1 and x4 test ELFs both passed the same local QEMU/specdiff test input; the
  x4 ELF hash is
  `35a37b56e36045bca224cfd004e769f98bb66df9b193625bf1b910d036fb6c97`.
  This proves a cost-only change can alter vectorization decisions without
  changing tested output, not that x4 is a useful or calibrated Saturn weight.
  Its sensitivity record and overlay are under
  `candidates/saturn-vlen256-direct-strided-x4-sensitivity/`; no official
  `runcpu` success transcript or FireSim timing exists, so it is not admitted.
- The matched multiplier-2 sensitivity now has full local codegen and
  test-size correctness evidence. All 20 x1/x2 NAB objects were compared;
  `select_atoms.o` is the only different object. A detailed same-flags GCC
  vectorizer trace at `select_atoms.c:409` shows direct-strided load/store
  body cost increasing from 4+4 to 8+8, total vector-body cost 10→18, while
  scalar iteration cost stays 3. At estimated VF4, x2 fails GCC's explicit
  profitability test (`18 / 3 >= 4`); x1 selects the variable-length vector
  version. At `select_atoms.c:484`, vector-body cost 12→20 with scalar cost 5
  similarly rejects the VF4 version. In disassembly, six `vlse32.v` and six
  `vsse32.v` instructions disappear from `select_atoms`; one strided pair also
  disappears from `clear_attr`, while `set_attr_if` retains its pair. The x2
  ELF was linked from the matched x1 object set with only x2 `select_atoms.o`
  substituted and passed the official NAB test input under QEMU 8.2.2 and
  exact `specdiff` reference comparison. This is a causal, correctness-passing
  codegen sensitivity. Removing vector execution is not itself evidence of a
  regression: the hot stride-176 screen found scalar routes can be faster, but
  it does not predict NAB application performance. There is no target timing
  or official `runcpu` receipt yet, so treat x2 as an exploratory candidate,
  not a demonstrated improvement or regression. Full hashes and per-symbol opcode counts are in
  `candidates/saturn-vlen256-direct-strided-x2-sensitivity/local-validation.json`.
- The memory assembly suite now has matched scalar load/store controls for the
  same hot contiguous, strided, and indexed addresses at 1/2/4 operations per
  loop. The exact cross-built ELF passed all 36 QEMU cases, 36 warmups, and 252
  repeats with zero failures; inspected timed loops contain the expected
  scalar `ld`/`sd` operations. QEMU cycle fields remain invalid as hardware
  timing. Its ELF SHA-256 is
  `6ef364584df83d43b86afad4227121f7c85368cedea24b61dde5a215e4117dd6`; the
  sanitized functional-validation record is
  `microbench/memory_rvv/qemu-validation.json`. A focused summarizer test
  confirms the `lmul=scalar` rows stay separate from vector rows. This updated
  binary is distinct from the earlier vector-only target screen. Its own
  accepted-image target run is complete and recorded above; neither run is
  repeated or pooled with the other.
- The indexed-memory setup=1 sensitivity received an independent review,
  bound to delta SHA-256
  `d1adf0ec497c4973331173c113f3f7b61fa9f8ef12f3e4d90beda45a67456ded` and
  recorded in `candidates/saturn-indexed-memory-split-v1/setup-coefficient-1-review.json`.
  This approves it only as an exploratory local candidate. The exact setup=1
  ELF now passes official `runcpu --action validate --size test` for NAB under
  QEMU, with the SPEC `Success` line and byte-identical reference output. Its
  sanitized receipt is
  `candidates/saturn-indexed-memory-split-v1/spec-harness-validation.json`.
  No F2 memory pilot is admitted yet because the complete compiler/build/runtime
  provenance bundle remains incomplete. A source audit now verifies all 143,305
  non-patch files against the pinned archive extraction, all nine patch
  postimages, and compiler/wrapper/ELF hashes. It does not reconstruct the
  missing original standard build snapshot metadata or satisfy manager admission. The indexed setup/request split is
  implemented and tested as a
  local GCC candidate: setup=0 reproduces V3 cost totals, while setup=1 changes
  synthetic and NAB profitability thresholds without changing the tested
  output. One `p_bracket` guard immediate changed; all 20 matched NAB objects
  were audited, and both linked test ELFs passed the official test input under
  QEMU/specdiff. No full-reference run or FireSim timing exists. Keep it local
  until the existing verifier has a complete compiler/build/runtime provenance bundle.
  The target screen supports keeping indexed and direct-strided costs separate, but does not determine GCC coefficient values. It also uses e64/16-byte striding, unlike NAB molutil.c:603 (e32/176-byte stride); do not extrapolate that screen to this workload site. The memory microbenchmark batches already passed on the accepted image (252/252 scalar-controlled repeats, plus 126/126 vector-only repeats), so a duplicate batch is unnecessary. A later read-only manager review found the separate worker idle with about 50.65 GB free and no Cactu plans bound; the Cactu worker still has the orphaned FireSim process described above. No task was dispatched and Cactu was untouched.
- Manager intake was resolved without relaxing validation: the exact
  `spec_vector_baseline.py` dependency from commit `57e8528` was installed with
  an out-of-Git backup. Schema-2 bundle verification, guarded 2-GiB image
  construction, trigger no-op/hash checks, and fresh preflight all passed
  before the one NAB pilot. Cactu remains on worker 2 and was not changed.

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

Before transfer, the producer exercised the manager verifier locally on each
new bundle, then a separate local verification pass accepted all three. A
role-2/v4 parity check confirmed equal input, argv, stdio, and output hashes; a
tampered structural patch was rejected. The subsequent actual manager intake
is recorded below. The role 1, role 2, and v4 role 3 manifest SHA-256 values are respectively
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

## Manager intake, guest construction, and first readiness attempt

The Cactu schema-v2 archive was transferred to the authorized manager and
independently admitted there. The manager receipt binds the same archive
SHA-256 and all three role manifest hashes listed above. Intake checked archive
integrity, safe member paths/types, member hashes, schema and compiler/model
provenance, ELF identities, and the official test-output bindings. The
sanitized manager intake receipt is SHA-256
`5a3fb0aefdf1b7b7726be5c66537e1934500a123434344147a4914a3e5d62420`.
Private snapshots and receipts remain on the manager.

All six planned guests (four role-2 readiness images and the role-2/v4 pilot
images) were constructed at exactly 2 GiB and passed image verification against
the accepted boot binary and platform. Existing host-init trigger helpers were
not rebuilt: `make -q` returned zero before and after, and all six protected
trigger hashes were unchanged. The accepted base image and boot binary hashes
also remained unchanged. Fresh preflight passed before staging and before the
first run; the accepted AGFI, driver, shell, SDK, and platform identities
matched the fixed platform gate.

Exactly one role-2 readiness task was dispatched. FireSim booted the guest,
the VLEN-256/RVV probe and workload-launch markers were observed, and the
watchdog recorded no panic, oops, or guest-failure evidence. The run reached its
predeclared 1,800-second timeout while FireSim still reported the simulation as
running. Captured UART contains no SPEC completion marker or output; correctness
and workload completion therefore remain unestablished. The watchdog returned
124, the manager task returned 1, and the task is classified as a timeout, not
as a correctness failure or performance sample. The private timeout-cleanup
receipt SHA-256 is
`7dbd95f43a9f787bd20e3edb94759f8f51732b3e0e3b4b40a165dc4ca6ca8e26`; the
private post-timeout preflight passed and found the worker idle. The exact
timed-out stage is consumed and must not be retried as if it were a fresh
sample. No other role was dispatched, no valid pair was collected, and no
candidate-performance conclusion is available.

The manager-side readiness path is therefore demonstrated through admission,
guest construction, dispatch, and clean worker recovery, but not through a
completed Cactu workload. The preserved UART and FireSim task record show the
guest boot and workload launch, but provide no target-cycle progress counter or
SPEC completion. A same-platform role-2 `605.mcf_s` test task completed in
2,434 and 2,443 seconds on prior admitted runs; its local QEMU workload time
was 74.58 seconds. The Cactu role-2 local QEMU workload time was 462.96 seconds.
This confirms that the 1,800-second cap was below observed successful task
durations on this lane, but scaling the MCF ratio to Cactu would not be a
reliable Cactu runtime estimate. The Cactu target runtime remains unknown and
may be materially longer than the failed 30-minute attempt. Do not use QEMU
elapsed time as target performance or as a direct timeout predictor.

Before another F2 dispatch, declare an explicit per-task time/resource budget
and choose between a longer bounded Cactu readiness attempt and screening a
different unmodified SPEC test that demonstrably reaches the same FP cost rule
and passes local correctness. Do not switch to MCF merely because it is known
to complete if it does not exercise this candidate; do not switch back to NAB
without resolving its known target correctness failures. Once a bounded
role-2 readiness task completes correctly with collection and clean shutdown,
resume fresh readiness checks and then the one role-2/v4 pilot. Keep every
timeout separate from performance samples.

## Current bounded role-2 pilots (December 1, 2026)

While the Cactu role-2 guest was still active, a second worker was used for one
NAB role-2 diagnostic baseline, as a separate exploratory task. Both tasks use
the accepted Saturn AGFI and driver but have separate worker leases, images,
plans, and run identities. Cactu has an 18,000-second manager timeout; NAB has
a 7,200-second timeout and is not eligible for a role-3 run unless its baseline
passes target correctness and collection.

At 02:12 UTC, the Cactu FireSim simulation had been active for about 60 minutes;
its guest booted and launched the workload. The NAB simulation had been active
for about 8 minutes; its guest booted and launched the workload. Both task
processes and worker-side FireSim drivers were live at the last check, and both
workers were assigned to their intended separate tasks. Neither had a
completion receipt, validated output, collected target cycles, or clean
shutdown yet. FireSim's `Sim running` status proves the manager still sees an
active simulation, not that the benchmark is making forward progress. There is
no performance result to interpret at this point. Raw UART, manager logs,
inputs, and binaries remain private.

The admitted guest timing path is workload-scoped: its runner wraps the exact
SPEC process in BusyBox `time -p`; the live NAB UART reports that Linux selected
`riscv_clocksource`, and the accepted kernel configuration enables
`CONFIG_RISCV_TIMER`. The pinned FireSim source documents target time in base
clock cycles. This supports treating the guest `real` value as simulated guest
elapsed time, rather than manager/host wall time. The collector also captures
the FireSim `*** PASSED *** after N cycles` count, but that count spans boot and
shutdown; it is not a workload-only cycle delta. Report these two timing fields
with their distinct scopes and do not convert one to the other without the
accepted timebase frequency and a validated conversion.

The preconstructed Cactu v4 role-3 stage is already bound to the same worker,
benchmark, input identity, platform digest, and `busybox-time-posix-elapsed-v1`
timing protocol as the active role-2 stage. Its image receipt exists, but it
has no run-start receipt. It remains held until role 2 completes and its output,
timing, and shutdown evidence are collected and accepted.

The initial NAB dispatch command exited before the guarded adapter wrote a
start receipt or contacted FireSim; that stage was not consumed. A fresh
preflight and separately bound attempt were then used. The current NAB task has
a `runworkload.started.json` receipt and is the sole hardware attempt for that
stage. Do not retry it or start NAB role 3 unless this task completes with
valid target output, timing collection, and clean shutdown.

### Updated results and pair dispatch (December 1, 2026, 02:31 UTC)

NAB role 2, sample 3, has now completed and passed the private result collector.
The measured SPEC process elapsed time is 33.52 seconds on the guest clock;
FireSim reported 37,599,367,577 cycles for the entire simulation, including
boot and shutdown. The collector verified the exact expected `hkrdenq.out`
SHA-256 (`2d580a95e2e596f2e06485149e9d91880bf47ded5a5495a366a80d4cea2a9afd`),
the accepted executable hash, VLEN 256, RVV full/tail checks, and clean guest
shutdown. FireSim returned 0, and a fresh post-run preflight found the worker
idle with the accepted AGFI and driver. The private collected summary is
`results-nab/nab-role2-pilot-003-collected/result.json`; its SHA-256 is
`c0560a7e54074c48db6132e3980cd86e3f7f8e4d6bea97e6bf8ef061983f16ef`.
This is one successful target baseline sample. It does not explain away prior
NAB failures or establish run-to-run variance.

The V4 NAB bundle then passed content/hash, model-patch, candidate/compiler,
QEMU official-test, and exact role-2 input/invocation/reference parity checks.
It was admitted privately, staged as role 3 sample 3 on the same worker and
platform, built as an exactly 2-GiB guest, and passed image verification. The
existing trigger helpers were a no-op (`make -q` returned 0 before and after,
all six hashes unchanged); the boot binary was only copied from the accepted
parent image and its SHA-256 remained
`dbdf30cae7e8c88d3242c24a97591582686a0dbcc985b8b9cf34a72739673eb8`. Fresh
preflight and infrasetup passed. The single V4 `runworkload` dispatch began at
02:31 UTC under its 7,200-second limit. At this snapshot the FireSim simulation
was active but the guest was still booting; there was no role-3 correctness,
timing, or performance result yet. No retry is authorized for this stage.

The separate Cactu role-2 baseline remained active on worker 1, with no
completion or collection receipt at this snapshot. The Cactu V4 image remains
preconstructed but undispatched. These parallel jobs use distinct workers and
stages; their timing records must be analyzed as separate workloads.

### December 1, 2026, 03:20 UTC: repeat boot failures and active runs

This section supersedes the 02:31 snapshot above. The successful NAB role-2
sample 3 remains the only valid NAB baseline result. Its matching role-3 sample
3 did not reach the SPEC command: Linux panicked during the normal `S10mdev`
sysfs scan, with `find` as the current task. The captured exception was
`cause=2` (illegal instruction), at
`kernfs_get_inode+0xa8` (`0xffffffff80232224`) with instruction value
`0x85260207`.

A fresh stock role-2 sample 4 used the same role-2 bundle/executable, input,
platform digest, accepted boot binary, AGFI, driver, and target configuration
as sample 3. It booted, launched the benchmark, then panicked about 35.4 guest
seconds later while `cp` was handling outputs through `mmap`. Its exception was
also `cause=2`, at `do_raw_spin_unlock+0x88`
(`0xffffffff80060004`) with instruction value `0x000f0007`. The guest failure
evidence was retained, the failed stage was not collected as a benchmark
result, and post-run preflight verified worker 2 idle before the next task.

The frozen `br-base-bin-dwarf` disassembly explains the common symptom: the
first reported PC is two bytes into a 32-bit `bltz` instruction in
`kernfs_get_inode`; the second is two bytes into a 32-bit `sh` instruction in
`do_raw_spin_unlock`. Starting instruction decode at those halfword offsets
combines an instruction's upper halfword with the next instruction and yields
the reported illegal FP-load encodings. This is evidence of execution/PC
divergence from the frozen kernel code. It does not identify the faulting RTL
block or distinguish PC/branch handling from instruction-fetch, replay, or
memory/exception-state corruption.

The stock role-2 pass in sample 3 and its failure in sample 4 show run-to-run
outcome variation for this fixed software configuration; two attempts do not
establish a statistical failure rate. The V4 sample-3 panic happened before
the V4 executable launched, and the stock sample-4 panic occurred without the
V4 executable. These observations argue against a V4-only compiler cause. They
do not rule out a general interaction with the Saturn/Rocket execution path,
including possible effects from vector execution in the stock role-2 run.

The guest busybox, `S10mdev`, `S40network`, and `S99run` files extracted from
the role-2 and V4 rootfs images have identical SHA-256 values. Both images use
the accepted base boot binary SHA-256
`dbdf30cae7e8c88d3242c24a97591582686a0dbcc985b8b9cf34a72739673eb8`. No
kernel, driver, compiler, ELF, or FPGA image rebuild was made.

After the role-2 failure, the preconstructed V4 sample-4 image was dispatched
as one fresh exploratory attempt on worker 2. It passed the `S10mdev` scan,
network setup, and reached the SPEC launcher by 03:16 UTC; it was still
running at 03:20 UTC with no completion, correctness, or timing receipt yet.
Because role-2 sample 4 failed, this V4 attempt is not a same-sample paired
comparison. If it completes correctly, comparison with the earlier valid
sample-3 baseline is exploratory and unpaired, not confirmation.

The Cactu role-2 baseline remained active on worker 1 at this snapshot, about
2 hours 8 minutes after dispatch. The worker-side FireSim process was runnable
at approximately 100% CPU and its heartbeat target-cycle count continued to
advance; UART was quiet after launching the compute workload. This verifies
simulation-cycle progress, not application-level completion. There was still
no result or completion receipt. Its V4 image remains staged and undispatched.
All raw UART, task logs, licensed inputs/outputs, and binaries remain private.

### December 1, 2026, 03:33 UTC: NAB role-3 sample 4 collected

NAB V4 role-3 sample 4 finished cleanly on the accepted F2 target. The strict
collector accepted the stage and verified its role-3 executable SHA-256
`e7e5f629571c7997489e80a3a0b71c5c107b27fa0ccb3352feee2d104e5a2bca`, VLEN256
full/tail vector probe, exact `hkrdenq.out` reference SHA-256
`2d580a95e2e596f2e06485149e9d91880bf47ded5a5495a366a80d4cea2a9afd`, and
clean guest shutdown. The SPEC process elapsed time was 33.53 guest seconds;
FireSim reported 37,621,419,992 cycles for the whole simulation, including
boot and shutdown. These timing scopes are distinct. The worker passed a fresh
post-run idle preflight.

The successful NAB role-2 sample 3 and role-3 sample 4 used the same worker,
input, invocation, and platform, so they form the preliminary stock-versus-V4
comparison despite having different sample IDs. Both passed output and guest
shutdown checks. Their 0.01-second guest-time difference is not a speedup
claim, and the whole-boot cycle difference below is not workload-only. The
other attempts are kept separately as failures: role-3 sample 3 panicked during
startup, and role-2 sample 4 panicked after the benchmark launched. The role-3
sample 4 result
summary is privately preserved at
`results-nab/nab-v4-pilot-004-collected/result.json` (SHA-256
`587949f8b633e1ace1ffd48f1352a2950a5acd45af088d9f9940cc30c0f9d318`). Raw
UART and SPEC output remain in the private FireSim result directory.

The requested preliminary FireSim whole-boot cycle comparison is stock role 2
sample 3: 37,599,367,577 cycles; V4 role 3 sample 4: 37,621,419,992 cycles.
V4 is 22,052,415 cycles higher, or +0.058651% relative to stock. Both counts
are from successful runs with matching workload/platform conditions, but each
includes boot, the guest SPEC process, and shutdown. The difference therefore
is not a workload-only cycle delta or a defensible speedup estimate. Do not mix
the failed role-3 sample 3 or role-2 sample 4 into this arithmetic; their
failure receipts and UART remain separately preserved.

The current runner does not measure SPEC-only cycles: it records BusyBox
`time -p` around the SPEC process, while the FireSim `*** PASSED *** after N
cycles` record spans the whole simulation. The existing RVV sanity probe uses
user-mode `rdcycle`, and its successful FPGA receipts show the counter is
available, but those reads cover only that short probe. A lightweight wrapper
can read `rdcycle` immediately before and after the unchanged SPEC executable
without modifying SPEC source or rebuilding the compiler or FPGA. Keep this
investigation parallel to the Cactu role-2/V4 pilot; for now report whole-boot
cycles explicitly as such and do not substitute guest seconds as cycles.

Collection exposed a manager tooling-version mismatch: the checked-out
`chia_262-saturn` package only accepted bundle schema 1, while the admitted
sample uses schema 2. Collection was run with the schema-2-capable collector
from source commit `cbfa11f`, staged read-only under the private lane's
`collector-code-cbfa11f/` directory, plus the matching accepted platform
receipts. No manager repository files or fixed hardware artifacts were changed.
The post-run preflight is preserved separately from the pre-dispatch preflight
used to bind the measurement.

### December 1, 2026, 03:50 UTC: Cactu pair reverified; baseline live

The current Cactu role-2 sample 4 still has no completion receipt. At 03:49 UTC,
the worker-side FireSim process remained runnable at 99.9% CPU and its heartbeat
had advanced to 559,491,882,067 cycles; UART remained at the SPEC workload
launch marker. This confirms simulation-cycle progress only, not application
completion. The 18,000-second watchdog remains active.

Before dispatching the candidate later, both staged Cactu images were
reverified with the schema-2-capable stage verifier. The role-2 and V4 stages
have different executable hashes but match on benchmark, test size, input ID,
argv, stdin/stdout/stderr paths, input hashes, expected-output hashes, worker
identity, and fixed platform digest. Both are bound to the same intended worker
and platform. V4 remains undispatched until role 2 passes correctness,
collection, and clean-shutdown checks.

At 03:53 UTC, the Cactu role-2 task was still active, with no completion
receipt. FireSim remained runnable at 99.9% CPU and the heartbeat had advanced
to 573,639,795,389 cycles after about 2 hours 41 minutes. UART remained at the
workload-launch marker. The watchdog is still active; this is simulator
progress, not a correctness or performance result.

At 03:57 UTC, it remained active without a completion receipt; the heartbeat
had advanced to 588,217,071,751 cycles after about 2 hours 45 minutes. This
confirms the target simulation is advancing, but the guest has not yet reported
SPEC output or clean shutdown.

### Workload invocation cycle counter implementation

The existing run adapter records guest `time -p` and FireSim whole-boot cycles;
it did not previously record the SPEC invocation's `rdcycle` delta. The RVV
gate's existing user-mode `rdcycle` reads are present in successful F2
receipts, which establishes that the accepted image exposes this counter to a
normal guest process.

The staged runner now supports protocol `riscv-rdcycle-process-v1`. Its static
RV64 `cycle-exec` wrapper reads `rdcycle` in the child immediately before
`execvp`, waits for the unchanged SPEC command, and reads it again in the parent
after `waitpid`. On the accepted single-hart target, this measures elapsed
target cycles across the invocation, including small process-launch, wait, and
kernel overhead; it is not a retired-instruction counter. The wrapper preserves
stdout/stderr, argument vector, and program exit status. The SPEC source and
ELF are unchanged. The collector validates the cycle record and stores its
delta separately from whole-boot cycles and guest elapsed seconds.

The wrapper was built statically with the already-installed RISC-V GCC 15.1.0
using `-march=rv64gc -mabi=lp64d -O2 -static -Wall -Wextra -Werror`. Its source
is `saturn_spec/cycle_exec.c`; the private executable SHA-256 is
`026a3c4f7abcbef4bf4b8f91f2ef263bde2572eb576a4e7a04f67d81e781dc00`. The
manager will stage it as a content-hashed overlay, not as a change to the
accepted base image. The stage/collector tests pass (66 tests), and ELF
inspection confirms a static RV64GC executable. No F2 run has yet exercised
this wrapper; the successful gate counter reads validate counter access, while
the first instrumented workload run will validate the end-to-end measurement.
The active Cactu role-2 task uses the legacy time-only protocol and remains
untouched; do not treat its whole-boot cycles as workload cycles.

At 04:11 UTC, the legacy Cactu role-2 task was still active without a
completion receipt. Its FireSim process remained runnable at 99.9% CPU and the
heartbeat had advanced to 638,152,019,965 cycles after about 2 hours 59
minutes. It is still simulator progress only; the guest has not reported
correctness, timing, or shutdown yet.

At 03:33 UTC, the Cactu role-2 baseline remained live after 2 hours 20 minutes.
Its worker-side FireSim process was runnable at 99.9% CPU and the heartbeat
cycle count had advanced to 501,175,251,511; UART still ended at workload
launch. This confirms simulator progress, not application completion. Its
18,000-second watchdog remains active, and no Cactu output, timing, or
performance result is available yet. The preconstructed Cactu V4 stage remains
undispatched until the baseline is collected and accepted.

### December 1, 2026: fresh Cactu task and worker-state check

A later manager-side check supersedes the earlier “watchdog remains active”
status above. The Cactu stage completion record reports return code 1 after its
18,000-second budget (started 01:12:28 UTC; completion recorded 06:12:08 UTC).
The worker still has a live `screen` and `FireSim-f2` process from that run, but
no matching manager controller, watchdog, or runtime-lock holder was found.
Fresh preflight therefore rejects that worker because an FPGA driver is still
active. This is evidence of a timed-out task with a leftover simulator process,
not evidence of a completed workload or useful progress. The process was left
untouched; no Cactu correctness result or timing is claimed.

The Cactu worker root filesystem was 96% full with 14 GiB free and 5% inode
use. A separate compatible worker passed fresh preflight with the accepted
image/driver/SDK and about 52.8 GB free. Cleanup review found no checked backup
that was byte-identical to a present canonical copy; no files were deleted.
The NAB e32/176-byte-stride microbenchmark is being staged for one run on the
separate idle worker. Cactu and its leftover process remain untouched.

### December 1, 2026: width-only/V5-equivalent NAB hardware pilot

The schema-2 manager compatibility issue was resolved using the reviewed
verifier and manifest. The verifier accepted the exact staged role-3 candidate
and audited ELF SHA-256
`21414d6315153dc18f26da131670bbd6a108dafa4cd407e8fd3ed311b47fb427`; this is
the same ELF as the existing V5 build, so no compiler rebuild or duplicate V5
execution was performed.

The single collected candidate pilot passed FireSim exit, the established 1%
numerical output validator, cycle collection, and clean shutdown. Stock role 2
sample 6 measured 33,525,364,716 workload-invocation cycles; width-only/V5 role
3 sample 1 measured 33,983,325,276. The candidate is +457,960,560 cycles
(+1.3660%) in this unpaired one-run comparison. Both samples use input
`nab-test-rv256d128-current-noop-v1`, the same `cycle-exec` wrapper
(`026a3c4f...e781dc00`), accepted AGFI `agfi-012e92467d7d2149a`, accepted
driver, VLEN, and platform. The sample IDs differ. Whole-boot counts were
37,599,367,577 and 38,062,468,292; these include boot/shutdown and are not the
primary comparison.

The candidate's output is not byte-identical to the stock/reference output:
the accepted validator reports one small numeric difference within its 1%
tolerance. Treat the timing as exploratory and do not claim a confirmed
regression or improvement from one pair. Failed attempts remain separate from
these successful receipts. Worker 1 passed idle postflight after this pilot.
Fresh read-only preflight reports 3.25 GB free, below the 5-GiB threshold for
constructing another 2-GiB guest. Worker 2's active Cactu task was not touched.

### December 1, 2026: NAB-shaped e32 stride-176 memory screen

The new direct-assembly microbenchmark ran once on the alternate accepted
Saturn worker. Its exact guest and controller exited 0, FireSim passed, all 12
cases passed warmup, all 84 target-`rdcycle` repeats were eligible, and the
worker passed idle postflight. The whole-run target count was 3,770,962,967
cycles; it includes boot and is context only.

Raw medians are cycles per 100,000 loop iterations. Vector
`vlse32` load at VL1/2/4 measured 9.000/9.001/14.001 cycles per vector
instruction; matched scalar loads of 1/2/4 words measured 3.000/4.000/6.000
cycles per iteration. Vector `vsse32` stores measured 9.000/9.001/20.000;
matched scalar stores measured 3.000/4.000/6.000. The matched no-memory
controls are about 2 cycles per iteration. Control-adjusted medians are
recorded separately in the machine-readable
[characterization](hardware_review/characterization/nab-stride176-v1/summary.json):
loads vector 7.000/7.000/12.001 vs scalar 1.000/2.000/4.000; stores vector
7.000/7.000/18.000 vs scalar 1.000/2.000/4.000. Raw cycles remain primary;
subtraction changes the apparent gaps substantially for the scalar cases.

This is one boot with seven repeats per case, fixed hot addresses, and one
repeated vector destination/source. It compares complete scalar and vector
routes, which use different memory paths; it is not streaming bandwidth,
independent-memory throughput, pure load-use latency, NAB application timing,
or a conversion to GCC cost units. The result motivates distinct scalar,
strided-vector, and VL-sensitive accounting, but does not select a coefficient
or justify scalarizing NAB. Keep the direct-strided cost patch unchanged until
the per-operation request/group path is traced against this evidence.

The FireSim ELF used the manager's GCC 13.2.0 build; its source hashes and
effective compile command are bound in the summary. The local QEMU correctness
receipt belongs to a different GCC 15.1.0 ELF with a different binary hash.
The target ELF passed correctness in its own FireSim run; do not claim the
QEMU receipt validates that exact target binary.

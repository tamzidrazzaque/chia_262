# Cost-model composition and follow-up hypotheses (Dec 2, 2026)

Status: source/evidence synthesis for the fixed FireSimREFV256D128 target. This
document proposes a way to compose the existing and candidate cost categories;
it is not a calibrated model and makes no performance claim. Measurements below
retain the scope and limits recorded in their source summaries.

## Why composition is the next modeling problem

The existing model already separates several physically different demands:
ordinary vector statement issue, direct-strided setup/issue/request estimates,
indexed setup/request estimates, segment surcharges, transfers, and reductions.
Simply adding new terms to the current body sum can count the same work more
than once. For example, a segmented memory instruction currently accrues its
ordinary load/store statement charge and an NF-specific surcharge for each
recorded vector load/store. Replacing that surcharge with total transpose-row
service would charge the memory instruction a second time. Likewise, adding a
per-lane iterative divide penalty on top of a generic vector statement charge
may overstate cost if the latter is intended to include issue already.

GCC's RISC-V vectorizer records `count * stmt_cost` into body, prologue or
epilogue totals (`config/riscv/riscv-vector-costs.cc`,
`costs::add_stmt_cost`). Its target builtin-cost hook receives a cost kind and
vector type, while `adjust_stmt_cost` additionally receives statement metadata.
This creates two viable levels of implementation:

1. **Narrow residual terms:** retain GCC's existing additive framework and add
   only the hardware demand not already represented by a record. This is
   easiest to screen and should be preferred for the first isolated changes.
2. **Resource-aware aggregate:** collect vector-body records into resource
   classes and compare scalar and vector alternatives using a shared resource
   envelope. This is a larger structural experiment and must preserve current
   behavior for non-Saturn targets.

Do not implement the second level by blindly summing all resource demands.
Memory, arithmetic and data movement can overlap; summing full service counts
assumes serialization. Conversely, taking only the maximum is an optimistic
lower bound and can omit instruction-supply and recurrence constraints.

## A falsifiable resource-envelope proposal

For one vector-loop body iteration, define normalized demands by resource class
`r`:

```
D_r   = sum_i (records_i * service_i,r)
P     = vector instruction-supply demand
L_dep = longest known dependency path / loop-carried recurrence demand
S     = one-time setup/prologue demand
T     = tail/epilogue demand
```

An initial *screening* estimate is:

```
X = {P, every D_r, L_dep}
C_body(alpha) = (1 - alpha) * max(X) + alpha * sum(X)
C_loop = S + vector_iterations * C_body(alpha) + T
```

Here `alpha` controls how much work between the optimistic max-resource bound
and the fully additive bound is exposed. It is a tuning control, not a claim
about cycles; `alpha=0` gives the optimistic max bound and `alpha=1` gives the
sum bound. The model must not put the same event in both `P` and `D_r`; an
instruction-supply slot and a multi-cycle FU occupancy are distinct events,
but their overlap is exactly what alpha is meant to represent. `L_dep` is a
critical-path lower bound and must not be added once per statement. GCC
currently lacks general dependence scheduling information at its cost hook,
so an initial prototype should only use explicit recurrence metadata where
GCC already identifies it; otherwise keep `L_dep` unknown rather than
inventing it.

This proposal is falsifiable against kernels with the same instruction counts
but different resource mix. If independently measured mixed-operation kernels
track the sum, `alpha` should approach one; if they track the maximum, it should
approach zero. If neither predicts decision boundaries, the resource classes
or service normalization are incomplete. This comparison requires target data;
existing isolated microbenchmarks cannot identify `alpha`.

## Category allocation rules that avoid double-counting

| Mechanism | Existing representation | Candidate residual | Guard against duplicate charge |
|---|---|---|---|
| Group-streaming arithmetic | One generic `vector_stmt` by type in the current hook | Operation-family service demand, perhaps `ceil(active_elements / elements_per_group)` for a proven group-streaming unit | Replace or split the generic vector statement weight for that opcode; do not add a second full instruction issue charge |
| Iterative DIV/REM | Same generic `vector_stmt` weight as ordinary integer ops | Per-element iterative service, bounded by the active/estimated elements that the emitted instruction actually processes | Model as scalar-like iteration demand plus one vector instruction-supply event; compare against scalar loop alternatives on the same normalization |
| Indexed/strided memory | Existing split costs setup, issue and estimated-lane requests; actual scalar load/store costs remain separate | Distinct setup or request behavior only where the current trace shows it is missing | Preserve one setup per vector operation and one request per estimated lane; never add another lane multiplier to an already scaled record |
| Segmented memory | Ordinary load/store record plus `segment_permute_NF` surcharge; conventional and SLP record multiplicities differ | Load/store-specific row/chunk service, active-VL and EEW effects; subtract ordinary memory service already counted | Add a *residual per actual cost record*, not total row handshakes as an NF surcharge. Verify SLP versus conventional paths and aligned versus unaligned records |
| Reduction | `vect_model_reduction_cost` records initialization, body, epilogue and extraction differently for ordinary, fold-left and conditional reductions | Explicit recurrence/init/finalization only when the lowering has corresponding work not already charged | Do not price an unreachable fold-left body record or charge extraction twice through both reduction and `vec_to_scalar` |
| Permute/transfer | Generic `vec_perm`, `vec_to_scalar`, `scalar_to_vec`, and register-move additions | Instruction-class service and transfer dependency when the emitted code contains it | Do not charge conceptual broadcasts absorbed by `.vx/.vf/.vi`; keep allocator move costs distinct from vectorizer transfer records |

## Evidence-grounded candidate hypotheses

### H1: distinguish serial iterative arithmetic from group-streaming arithmetic

In the existing `int-divrem-v1` target screen, independent four-chain vector
DIV/REM cases were approximately 67–69 control-adjusted cycles per active
element for most e32/e64 and VL cases; the matched four-chain scalar controls
were about 64.5 cycles per scalar instruction. The e32 VL4 `vremu` result was
an isolated high point and should not be fit. Each point is one sample; the
control subtraction retains setup, memory, loop and fence costs. This is
consistent with serial per-element iterative work, not a group-streaming
vector divide. The same report explicitly prohibits treating these as GCC
units.

The current RISC-V cost hook assigns a generic integer `vector_stmt` weight;
`adjust_stmt_cost` has statement metadata, and the GCC consumer path for this
opcode is reachable. An independent arithmetic review corrects the initial
proposal: generic vector weight 1 is abstract, and GCC does not define it as
vector issue or first-lane service. Therefore test a **replacement** cost
first, rather than adding lane work to an assumed issue charge. Any tunable
issue and per-element terms must be defined so their neutral setting
reproduces the current generic total exactly; use an integer-add negative
control to detect overbroad classification. Keep scalar counterpart
accounting separately traced before claiming comparable units. Predicted
consequence: short DIV loops may lose vectorization when the replacement
serial-lane model plus setup exceeds the existing body cost, while
group-streaming ALU loops retain their own treatment. The one-sample
int-div hardware result does not calibrate either term.

The strongest falsifier is a correctness-gated repeat showing raw target cost
does not scale from VL1 to VL2 when both are one DLEN128 group, and instead
changes only at group boundaries (or cycles per element fall systematically
with VL). Existing timing is single-sample and control-adjusted trends may be
misleading, so obtain new target data only after local codegen creates a
distinct, correct treatment. Full arithmetic review:
[`int-divrem-cost-review-20261202.md`](int-divrem-cost-review-20261202.md).

Falsification: if cost dumps show these DIV/REM operations do not reach the
target statement hook, or if scalar/vector generated instruction sequences
are identical under the proposed range, reject or move the experiment to a
compiler decision where the category is reachable. A target timing experiment
must compare correctness-passing distinct ELFs and cannot reuse the historic
single-sample microbenchmark as a coefficient.

### H2: segmented loads/stores need an asymmetric residual, not one NF constant

The source-grounded `segment_permute_7.md` audit derives different load and
store transpose handshakes, with byte-width restrictions and double-buffered
overlap. It also records that conventional loop costing and SLP lane-load
costing do not produce the same multiplicity, while unaligned memory records
bypass the current surcharge. Therefore `segment_permute_NF` cannot represent
all NF7 behavior with a single universal scalar. The exact first target should
be aligned conventional non-SLP NF2 loads. For `c` copies and ordinary load
weight `L`, current accounting is `C_old = c * 2 * (L + p2)`: the vectorizer
costs both fields and adds the NF2 surcharge to each. A group aggregate must
replace only those two `p2` increments:

```text
C_new = c * (2 * L + R_load(NF=2, EEW, VL, alignment, mask))
```

It must not add a whole-group residual on top of the current `p2` terms or once
for each field. The residual may be informed by ordinary beat demand and the
segmenter's distinct input/output service, but handshake counts are not cycles
or GCC units. One source-grounded abstract hypothesis for that residual is

```text
S_load = max(w_mem * D_mem, w_in * D_in, w_out * D_out)
R_load = max(0, S_load - w_mem * D_mem) + b_load
C_new  = c * (2 * L + R_load)
```

where `D_*` are counts in different hardware stages, `w_*` are uncalibrated
GCC-scale weights, and `b_load` is a startup/drain term only if a corresponding
GCC cost region is reachable. If only body records are available, omit
`b_load` in the first prototype. The neutral setting must reproduce the old
`c * 2 * (L+p2)` total exactly.

Before implementation, a source-exact trace must show `VMAT_LOAD_STORE_LANES`,
NF, EEW, `count`, `ncopies`, region, alignment, selected tuple mode and final
`vlseg2e*` lowering. Start with an aligned NF2 load; keep SLP, unaligned paths,
stores and other NF values out until the base case is exact. See the complete
equation, guard list, and falsifiers in
[`memory-segmented-cost-research-20261202.md`](memory-segmented-cost-research-20261202.md).

### H3: reductions need phase/origin attribution before coefficient changes

An independent reduction review found that global `vec_to_scalar` conflates
fold-left body work, horizontal-reduction finalization, and scalar extraction.
The current `reduce_sum` exact trace has no fold-left body record and its
initial VF2 candidate passes; s31111's short loop is rejected, but later helper
SLP emits the same normalized instructions in stock and Saturn. The previous
global transfer-cost perturbation is therefore unreachable for the cited
current trace and should not be applied.

The narrow next step is a diagnostic cost record carrying algorithm/origin,
body/prologue/epilogue region, count, vector type/estimated lanes, and whether
the typed transfer adjustment applies. Only if an identified record actually
lies in the decision's body sum should a one-unit category-specific sensitivity
be tried. Keep a separate fixed-cost model for seed, recurrence, horizontal
finalization, and scalar return; do not append all four to existing costs. The
full analysis and falsifiers are in
[`reduction-cost-research-20261202.md`](reduction-cost-research-20261202.md).
No reduction target timing exists.

### H4: compiler screening should separate cost decisions from later heuristics

Existing local results expose several outcomes worth keeping distinct:

- `s2102` offers the clearest immediate capability-versus-profitability test:
  normal Saturn keeps its 1024-byte-stride FP32 store loop scalar, while
  request=0 emits `vsse32.v`. A nonzero full-matrix QEMU oracle passes for both
  roles. This is a sensitivity endpoint, not a recommended coefficient; target
  behavior is uncertain because scalar strided operations can be competitive.
- `s114` has an actual direct-strided request/issue profitability boundary:
  request=3/issue=3 emits a VF8 vector loop; increasing only issue to 4 moves
  body cost 31 to 32 and scalarizes. Issue=5 emits the same ELF as issue=4.
  Full-array correctness passes; there are no target cycles. Do not spend a
  separate target slot on the issue=5 alias.
- `s31111` is useful for SLP shape, not evidence for the unreachable loop
  fold-left record: normal stock/Saturn helper streams match, but profitability
  bypass selects `m1/VL4` instead of the normal `mf2/VL2` SLP reduction
  sequence. Its diagnostic numerical oracle passes. This can test LMUL/setup
  effects, but it does not justify a global `vec_to_scalar` change.
- `int_div` N=64 is vectorized in both profiles but uses scalable VL4 code for
  Rocket and fixed AVL2 code for Saturn. A patched mode-aware VLS estimate and
  a one-parameter peel-threshold control both pass local QEMU; the threshold
  control reproduces the Rocket ELF. The likely issue is a VLA VF estimate
  reused as a fixed-VLS iteration divisor. This is a compiler mode-selection
  heuristic question, distinct from whether vector DIV's generic unit cost is
  wrong. The prototype changes several arithmetic kernels together and has no
  target result.
- `s122` is a warning against ranking by vector instruction count: Saturn's
  extra narrow-vector tail path is static and likely dormant at the standard
  extent. `s112` likewise has an identical hot loop and a tiny inferred tail.
  Neither is a strong first target candidate without a workload that actually
  executes the changed path.

The follow-up screen should attach an exact cost trace and normalized assembly
to every claimed opportunity. If final assembly is unchanged, or only a
dormant tail differs, that is a no-code-change/no-dynamic-impact result and
should not consume scarce target slots. The existing mode-aware VLS patch is a
compiler-policy control, not a new opcode cost model.

The independent full screen ranks existing correctness-ready candidates
`s2102` first, `s114` second, and `s31111` third; details and caveats are in
[`compiler-opportunities-20261202.md`](compiler-opportunities-20261202.md).

### H5: resource composition must be tested with mixed-operation code

The FP multiplication screen records adjusted cycles/instruction around 0.965
for independent four-chain VL1/VL2 cases (one predicted DLEN128 group) and
around 1.458 for VL3/VL4 (two groups). This 1.51x relation is below the naive
2x group ratio; it is compatible with overlap/setup effects but does not prove
which one. The memory screens are separate, hot, fixed-address measurements.
Neither can identify cross-resource overlap. Therefore keep existing per-class
models as controls and make the next structural composition claim conditional
on a mixed arithmetic+memory and arithmetic+permute kernel screen. A measured
lower-than-sum result would motivate a shared-resource envelope, not an
arbitrary reduction of every operation weight.

## Immediate local validation sequence

1. Preserve the manager access failure as a separate blocker: the requested
   explicit identity path was absent. Do not search other identities or block
   local work on it.
2. Finish source/trace review for iterative DIV/REM, reduction paths, and
   segmented memory. The existing source audit is pinned; do not rebuild GCC
   merely to restate it.
3. For each candidate, require a reachable GCC record and a predicted decision
   boundary before editing. Use existing profile parameters where sufficient;
   reserve a structural patch for a new semantic category the interface cannot
   express.
4. Screen matched local builds and correctness, compare actual assembly, and
   retain unchanged-ELF results as no-code-change outcomes.
5. Reopen target timing only after an admitted worker/stage exists. Claim no new
   performance result in the interim.

This memo is a research proposal based on existing evidence and pinned source
audits. It is not yet a GCC implementation or an agent-generated CHIA result.

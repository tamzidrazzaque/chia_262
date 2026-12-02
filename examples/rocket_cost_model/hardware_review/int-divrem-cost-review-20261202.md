# Saturn integer DIV/REM costing review

Date: 2026-12-02  
Scope: read-only review of the existing target characterization, GCC cost
reach, and the proposed H1 in
`/tmp/saturn-canonical/examples/rocket_cost_model/hardware_review/composition-and-open-hypotheses-20261202.md`.
No source, canonical files, compiler, or worker was changed.

## Finding

H1's central distinction is credible: Saturn DIV/REM is served element by
element by an iterative unit, unlike ordinary arithmetic that streams across
DLEN128 groups. But its proposed equation `issue + estimated_elements *
iterative_unit` must **replace** the generic vector statement weight as the
first isolated candidate, not be added on top of it. GCC's generic
`int_stmt_cost=1` is an abstract category weight; the code does not define it
as either a measured vector issue charge or a first-lane service charge. Thus
the claim that it already includes “issue” is also unproven. Adding full
per-element service to it would silently choose one interpretation and risks
double-counting. A replacement experiment makes that uncertainty explicit.

This is not yet a numeric recommendation. The single-sample FireSim data
supports the shape “roughly one serial service per active element” but cannot
calibrate GCC units or establish an application benefit. In particular,
do not infer that the divider consumes exactly 67–69 GCC cost units per lane.

## Evidence and scope

### Hardware mechanism and measurements

The `int-divrem-v1` record reports 54/54 correctness-passing target cases,
with one sample per case. The four-independent-chain adjusted cycles per
active element are approximately 67–69 for e32/e64 DIV and e64 REM across
VL1/2/4; e32 VL4 REM is a visible 90.36 outlier and must remain excluded
from fitting. Scalar four-chain `divu` and `remu` controls are 64.49 adjusted
cycles per scalar instruction. Adjustment still includes setup, memory,
loop, and fence effects; it is not a pure operation latency. These values
are real Saturn target `rdcycle` measurements, but the one-sample record has
no run-to-run variability.

The shape is stronger evidence against a **group-count-only** model than it is
for a coefficient: the e64 VL1 and VL2 cases each fit in one DLEN128 group,
yet raw per-instruction time approximately doubles from VL1 to VL2; the
VL2-to-VL4 change also approximately doubles as active elements double.
Per-active-element values stay roughly flat. This is consistent with
serial element service. It does not identify how that service composes with
instruction supply, vector setup, or other resources.

The RTL snapshot at
`/home/eecs/trazzaque/private-research/rocket-vector-validation/chipyard-f503763b/generators/saturn/src/main/scala/exu/int/IntegerDivide.scala`
lines 30–47 marks DIV/REM as iterative and instantiates Rocket `MulDiv` at
width 64 with default `divUnroll=1`; line 47 stalls while a request is not
ready or the current vector operation is not last. Lines 53–82 feed a vector
element into that scalar unit, with request width fixed at `DW_64`. In the
paired Rocket source `Multiplier.scala` lines 32–42, defaults are
`divUnroll=1` and `divEarlyOut=false`, with the documented minimum latency
formula `1+w/divUnroll`; lines 129–145 show one restoring-divider iteration
per cycle and completion after the width-dependent count. This supports a
serial service hypothesis, not simultaneous vector-lane issue. The source
snapshot is relevant evidence, but the record does not establish that this
exact source revision is bit-for-bit the RTL paired with the accepted AGFI.
The hardware measurements therefore remain the primary evidence for the
target behavior.

### GCC cost reach

Pinned GCC source is revision
`1b306039ac49f8ad91ca71d3de3150a3c9fa792a`.

- `gcc/tree-vect-stmts.cc:6820+` handles `vectorizable_operation`; at
  `:7151–7152` it invokes `vect_model_simple_cost` for ordinary vector ops.
- `vect_model_simple_cost`, `gcc/tree-vect-stmts.cc:902–929`, records each
  body operation as `vector_stmt` with the copy count. The current
  `integer_divrem-v1` dump confirms each divide/remainder as one such record
  at abstract cost 1, and generated code contains `vdivu.vv`/`vremu.vv`.
- `gcc/config/riscv/riscv.cc:12486–12510` maps `vector_stmt` to the common
  FP or integer statement cost; the generic integer value is 1. This mapping
  has no opcode-specific DIV/REM distinction.
- `gcc/config/riscv/riscv-vector-costs.cc:1109–1117` documents
  `adjust_stmt_cost` as the later fine-grained hook because the builtin hook
  lacks opcode information. It receives `stmt_info`, `vectype`, and kind.
  `:1256–1289` calls it and records `count * stmt_cost`. That is a reachable
  place to classify the GIMPLE DIV/REM statement and substitute an isolated
  cost for `vector_stmt`; the existing function currently specializes
  transfers and memory, not integer arithmetic.
- Scalar alternatives are costed through scalar-statement records (for
  example `gcc/tree-vect-loop.cc:4975–4978` records body scalar work). The
  cost hook must be traced in the exact local candidate before assuming the
  scalar `TRUNC_DIV_EXPR`/`TRUNC_MOD_EXPR` path can be adjusted with equivalent
  metadata. At minimum, the vector-side classification is evidenced; a
  matched scalar-side adjustment is a validation requirement, not yet proven
  by the cited vector dump.

The existing `int_div` N=64 trace is a separate issue: both profiles record
the division at cost 1, while Saturn chooses fixed AVL2 and Rocket chooses
runtime AVL. That mode-selection behavior must not be misattributed to DIV
service costing. A mode-aware VLS fix or control changes more than the DIV
cost hypothesis.

## Competing equations (abstract units only)

Let `L` be the **estimated active elements processed by the emitted vector
operation**, not the runtime AVL and not automatically the vectorizer VF.
Let `G = ceil(L * SEW / DLEN)` where applicable, with DLEN=128 for this
accepted target. Let `c0` be today's generic vector statement weight.

1. **Current generic baseline:** `Cvec = c0`. This is the observed model, not a
   claim that hardware service is constant.
2. **Replacement / iterative service (recommended first screen):**
   `Cvec_div = c_issue_div + L * c_iter_lane`; `Cscalar_div = c_scalar_div`.
   All terms are abstract GCC units to be screened against scalar and other
   operation costs. Keep `c_issue_div` and `c_iter_lane` separately tunable.
   Do not set either from measured target cycles. This asks whether lane
   scaling changes a real profitability boundary without preserving an
   unjustified interpretation of `c0`.
3. **Residual/additive alternative (sensitivity control only):**
   `Cvec_div = c0 + L * c_iter_lane` or, more conservatively,
   `c0 + max(L-1,0) * c_extra_lane`. These encode two different assumptions
   about what `c0` already covers. Neither is justified until a controlled
   boundary sweep shows which normalization better predicts choices.
4. **Group-streaming alternative:** `Cvec_div = c_issue + G*c_group`.
   Existing target timing makes this a useful falsifiable negative control:
   it predicts no service increase from e64 VL1 to VL2 when both are one
   group, unlike the observed raw timing shape. However, the measurements
   are not precise enough to rule out a more complex model with fixed and
   group terms.

The proposed shared-resource envelope from H1's surrounding memo could later
combine issue and iterative-unit demand, but isolated DIV/REM timings cannot
calibrate overlap with other classes. Do not apply its `alpha` composition to
this one operation yet.

## Strongest falsifier and next local experiment

**Strongest falsifier of per-active-element service:** on a correctness-gated
repeat, raw treatment cycles at fixed operation count fail to grow with VL
from 1 to 2 despite the current near-2x one-group change, while changing
mainly when crossing a DLEN group boundary (or adjusted cycles/element
systematically fall with larger VL). That would favor instruction/group
service or setup-dominated behavior over one iterative service per element.
The current one-sample data makes this a useful falsifier, not a settled
conclusion. No repeat is proposed here.

**Concrete next local candidate:** use the already available matched
`int_div` probe/traces at trip counts N=2,4,8,16,32,64 (keep N=128 held out)
and create a narrowly scoped Saturn-only vector DIV/REM replacement profile
in `adjust_stmt_cost`, keyed on the actual GIMPLE operation and `vector_stmt`.
Screen a small abstract grid for `c_issue_div` and `c_iter_lane`, while
keeping the existing scalar profile initially fixed only as a diagnostic;
also inspect the scalar-equivalent cost path before claiming a fair scalar
versus vector comparison. Record the first N where body/prologue/outside
costs change the profitability result, then check whether final assembly
actually changes and run the existing correctness check. Include integer add
as a negative control and preserve exact executable hashes. If no codegen
boundary moves, report that result instead of expanding the patch. This is
compiler-source and trace validation only; it does not require FireSim or a
GCC rebuild under this review assignment.

An alternative-cost patch should be rejected if opcode classification is
unreachable, the emitted op is not the assumed `vdivu.vv`/`vremu.vv`, or
cost changes only alter a mode heuristic in a way that cannot be attributed
separately. Do not promote N64's current VLS/VLA difference as an
improvement without target timing.

## Limits

- The target operation screen has a single sample per case and one notable
  outlier; it does not establish variability or calibrated cost units.
- The no-op controls are matched diagnostically but not exact timing shadows.
- The RTL snapshot has not been proven identical to the RTL used to build the
  accepted image.
- The simple unsigned probe proves GCC codegen reach and QEMU semantics, not
  Saturn correctness/performance of compiler-generated code.
- No dynamic workload frequency, application impact, or CHIA proposal result
  is established by this analysis.

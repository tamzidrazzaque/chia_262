# Saturn active-VL costing audit

Status: pinned-GCC feasibility analysis only. No active-VL patch or hardware
run has been made. This remains separate from V5, whose LIKELY polynomial
width hook describes a VLEN256 capacity point.

## What GCC knows

GCC separates likely vector width from trip-count knowledge.
vect_vf_for_cost and vect_nunits_for_cost use the target's POLY_VALUE_LIKELY
estimate (tree-vectorizer.h:2232–2260). The Saturn V5 hook changes that
estimate for the Saturn tune; it does not learn runtime VL.

Trip-count analysis is separate (tree-vect-loop.cc:853–960). GCC can retain an
exact positive compile-time iteration count, but unknown or symbolic counts
do not provide a runtime residual-VL distribution. With exact niter and a
known vector form, GCC can compute a specific epilogue remainder. For unknown
niter/peeling it uses an estimated VF/2 tail in relevant paths
(tree-vect-loop.cc:4539–4555,4710+). Partial-vector, fully length-controlled,
select-VL and scalar/vector epilogue forms are represented separately; GCC
does not generally know dynamic mask population.

The V5 NAB diagnostic at molutil.c:1607 reports exact niter=4 and scalable
vector factor [2,2]. Under V5 LIKELY this is VF=4, exactly e64,m1 VLMAX for
VLEN256. It is a full-width negative control, not evidence of partial-VL
behavior. Other loops at molutil.c:1771/1790 have unknown trip information and
use the generic VF/2 epilogue estimate.

## Safe, narrow experiment

An active-work costing policy is feasible only with loop-cost context. Keep
V5's likely-width value, legal vector modes, ISA minimum, and emitted
length-agnostic/select-VL behavior unchanged. Initially adjust cost only when
the loop has exact niter, known selected VF/interleave copies, and known
tail/peel strategy. For a known remainder, predict q full vector iterations
plus the actual r-lane tail using the selected implementation form. For
unknown niter or dynamic predicates, preserve the current cost path.

The target hook that receives only a polynomial width cannot implement this
policy correctly. A narrow loop-cost-context implementation is required.
Do not multiply by both loop VF and per-statement vector lanes; do not use
mask density unless it is known and represented.

## Falsifiable local ablation

Compare a frozen tune-only or V5-width control against an otherwise identical
known-trip-only active-work cost patch:

1. Known N=VLMAX (the NAB e64,m1 N=4 loop): negative control; no active-tail
   adjustment is predicted.
2. A real exact-trip N<VLMAX loop and a real N=q*VLMAX+r loop, if existing
   workload diagnostics expose them. Predict the actual scalar peel,
   vector/mask form, and body/prologue/epilogue costs. If no such real loops
   exist, do not claim tail behavior was validated.
3. Dynamic unknown-trip loops, such as the recorded molutil.c:1771/1790 class:
   negative control; they must remain unchanged.

Record trip count and assumptions, selected mode/VF/interleave, chosen
partial/length/epilogue form, cost entries and thresholds, emitted code and
ELF hash, and QEMU correctness. Falsify the change if the full-width negative
control moves, a known remainder is priced incorrectly, an unknown-trip loop
changes, or any ISA/vsetvl legality or generated semantics change. This test
measures the model's cost estimate, not dynamic lane activity or hardware
performance; a later target run is justified only after codegen and correctness
match the prediction.

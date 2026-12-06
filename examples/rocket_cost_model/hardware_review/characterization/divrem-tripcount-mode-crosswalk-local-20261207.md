# DIV/REM trip-count mode crosswalk (2026-12-07)

## Scope and provenance

This is a compiler-local inspection of the saved `integer_divrem_cost_v1`
trip-count sensitivity screen. The private archive was verified before reading:

- Archive: `/scratch/trazzaque/Corey/divrem-tripcount-local-screen-20261207/raw-local-screen.tar.gz`
- SHA-256: `b19be6c37bf4c99e24e5d1b21217aa643d6e306aafec53f56c6be18e1dd6a0b0`
- Source: `examples/rocket_cost_model/microbench/integer_divrem_cost_v1/quotient_class_probe.c`
- No compiler rebuild, correctness run, or hardware dispatch was performed here.

## Observed u32 quotient code shape

| Trip count | Element-cost profile | Vectorizer result | `div32` body |
|---:|---:|---|---|
| 64 | 0 | fixed 16-byte vector mode | `vsetivli VL=4, e32, m1`; 16 statically emitted `vdivu.vv` operations; no scalar divide in the body |
| 64 | 3 | VLA vector mode | one `vsetvli` loop body with `e32,m1`; one `vdivu.vv` per vector-loop iteration |
| 64 | 4 | scalar | scalar loop with `divuw`; no vector DIV |
| 128 | 0 | VLA vector mode | one `vsetvli` loop body with `e32,m1`; one `vdivu.vv` per vector-loop iteration |
| 256 | 0 | VLA vector mode | same loop shape as N=128, with trip bound 256 |

The vectorizer report describes fixed 16-byte vectors at N=64/cost0, while the
final function sets runtime VL to four 32-bit elements and statically unrolls
the entire 64-element input into sixteen vector DIV instructions. At cost3,
the same N=64 function becomes a VLA loop with one vector DIV in its loop body.
At cost4 it scalarizes. N=128 and N=256 already use the VLA form at cost0.

This means three quantities must remain distinct in later explanations:

1. The cost hook's estimated/likely lane count used during profitability math.
2. The vectorizer's chosen mode and VF/loop transformation.
3. The final code's active VL and static or dynamic operation count.

The N=64 example is not evidence that the estimated-lane coefficient is
overcharging: it shows that changing the coefficient also changes the selected
loop form. Nor does it imply sixteen concurrent divides; Saturn's iterative
vector divider is elementwise in the reviewed source, and this assembly count
is static issue-site count. No target timing was collected for these cases.

## Interpretation and next falsifiable check

Keep the existing cost0/3/4 grid as compiler sensitivity evidence. To attribute
the mode transition, inspect exact `vect_nunits_for_cost`, selected vector
mode, `vf_for_cost`, and `likely` values for this source at N=64, then compare
with N=128 under the same compiler/profile. A useful hardware test must compare
matched, correctness-passing N=64 fixed-VL versus VLA versus scalar executables
and retain the N=128 VLA control. Do not call one mode universally cheaper and
do not translate the observed target cycle ratios from other DIV/REM cases into
this code shape.

The fixed-trip-count screen's assembly is not included as evidence here; it
used a different constant-trip/SLP-shaped source and did not isolate generic
loop profitability.

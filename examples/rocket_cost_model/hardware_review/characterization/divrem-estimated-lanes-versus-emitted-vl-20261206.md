# DIV/REM estimated lanes versus emitted active VL

**Status:** crosswalk of an existing local compiler diagnostic; no new GCC
build, target run, timing claim, or coefficient proposal.

The N=12 `u32_div_one` record in
[`divrem-n12-cost-shape-20261206.json`](divrem-n12-cost-shape-20261206.json)
reports all of the following for the same parent compile:

| Quantity | Recorded value | Meaning |
| --- | ---: | --- |
| Architectural Saturn VLEN / DLEN | 256 / 128 bits | Register capacity versus datapath width |
| GCC `RVVM1SI` reported vectorization factor | 4 | The selected loop's compiler factor in this diagnostic |
| Saturn DIV/REM cost-hook `estimated_elements` | 8 | `TYPE_VECTOR_SUBPARTS` evaluated through the likely-width cost estimate |
| Emitted active configuration | VL=4, e32, m1 | Actual immediate in `vsetivli` in the saved assembly |
| Emitted vector DIV operations | 3 `vdivu.vv` | Static VLS-unrolled body for 12 elements; 4 active elements per op |
| Parent vector-inside / scalar-iteration cost | 5 / 4 | GCC abstract cost units, not cycles |
| Element-cost=4 vector-inside cost | 37 | The hook's lane-scaled term raises this by 32 (`8 × 4`); loop is rejected |

This makes a concrete accounting question visible: the custom service term is
multiplying by the likely scalable lane estimate 8, while this fixed-trip VLS
code emits each vector operation with active VL=4. The divider FU itself is
elementwise and iterative, so the emitted instruction represents four active
element requests, serialized by the single divider, for each of the three
instructions. The trace's comparison also considers an `RVVM1SI` candidate at
VF=8; do not collapse that candidate estimate into the selected VF or emitted
VL. These are distinct quantities.

This is **not yet proof of an overcharge**. The likely-width estimate may be
deliberate when GCC compares scalable candidates at VLEN=256; other VLA cases
can have runtime VL greater than the minimum factor, and hardware service may
also depend on execution grouping. It does show why the N12 element-cost=4
result cannot be interpreted as “four hardware cycles per lane” or compared
directly with scalar DIVW cost. The coefficient absorbs both a hardware
service hypothesis and a choice of estimated lane quantity.

## Falsifiable local follow-up

For the same fixed source and compiler snapshot at N=12, 24, 48, and 128,
record per candidate mode: architectural VLEN, DLEN, minimum ISA VLEN, LMUL,
GCC vector type, `vect_nunits_for_cost`, selected VF, profitability divisor,
VLS or VLA decision, emitted `vsetvli` AVL/VL, and static vector operation
count. For each emitted vector DIV/REM operation, infer active elements from
the actual VL and compare that with the lane multiplier used in its cost
record. Repeat the crosswalk for a non-iterative arithmetic instruction,
contiguous load/store, and reduction before generalizing the result.

Keep three cost hypotheses separate: architectural register-capacity lanes,
runtime active elements, and instruction-specific execution requests/groups.
The Saturn divider source supports one request per active element; it does not
establish that this should be modeled as a DLEN group count. Do not patch the
hook until the crosswalk shows which quantity the cost consumer requires and
whether a changed representation alters actual GCC decisions. Any target
comparison must first use per-kernel workload scaling/completion checks; the
existing DIV/REM global `counter_work` gate is not sufficient.

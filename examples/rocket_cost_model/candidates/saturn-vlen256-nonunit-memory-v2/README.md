# Saturn combined nonunit-memory cost probe v2

This candidate layers on the VLEN256 width-only estimate and the V1
Saturn-specific native gather/scatter cost category. It changes the per-lane
target price of the shared native indexed and direct-strided IFN categories
from 1 to 2 on the Saturn tune:

`cost = estimated_native_lanes * 2 * common_gather_or_scatter_cost`

The extra unit per lane is a structural sensitivity probe for nonunit vector
memory service. It is **not** a conversion of measured cycles into GCC cost
units. The target screen found adjusted indexed cycles/op rising from about 6
to 11 to 16 across VL1/2/4, while direct-strided load cycles were about 6, 6,
and 11; contiguous load/store operation costs stayed approximately flat. These
different results argue that a shared category is only a temporary ablation,
not a final Saturn model. The screen is a hot, single-destination loop and
retains counter/fence overhead, so it supports a relative-cost hypothesis but
does not calibrate the value 2.

## Scope

The patch is gated by `-mtune=saturn-refv256d128` and doubles the existing
`vector_gather_load` and `vector_scatter_store` category returns whenever
those categories are requested. In the native IFN path, that includes both
indexed gather/scatter and direct-strided operations; generic gather/scatter
category requests may also use the adjusted price. It retains the existing `cnunits` lane
count and body location. It does not change scalar loads/stores, ordinary
contiguous vector load/store-cost records, segment operations, the VLEN
estimate, ISA legality, or scalable-vector semantics. The real NAB dump reaches
two gather-category records but no scatter record. Independent inspection of
the vectorizer dump establishes that the second record is a
`MASK_LEN_STRIDED_LOAD`; GCC routes it through the shared gather category.
Source-level constant stride that GCC lowers to `vluxei` is an indexed gather
in emitted code.

## Local NAB diagnostic

Using the existing isolated GCC 15.1.0 build, the same NAB `molutil.c` and
compile-time options (with assembly output and a detailed cost dump), the two
native memory cost records change from count 4 / cost 4 to count 4 / cost 8.
The indexed gather at `molutil.c:583` moves vector inside cost from 8 to 12
and its runtime profitability threshold from 4 to 8 (static threshold 11 to
20). The direct-strided load at `molutil.c:603` moves inside cost from 7 to 11
and the runtime threshold from 4 to 16 (static threshold 15 to 64). GCC keeps
the same loop
decisions, and `molutil.s` remains byte-identical to V1
(`6854befa373754d1affbb9982b849f592e33aa46d181ae545c8fcf45275e6ad6`). Thus
the probe affects modeled profitability but does not alter this translation
unit's generated code. This is not a full NAB executable build or a correctness
run; other translation units may respond differently.

## Status and limitations

The isolated GCC build completed successfully and the NAB `molutil.c` compile
exited 0. A `-mtune=rocket` negative control had no gather/scatter cost category;
its 15-instruction stream matched the unpatched stock compiler. The actual NAB
dump shows indexed and direct-strided reach, with no native scatter record. It does not
establish dynamic hotness. The candidate has not been applied to a full SPEC
build, run through QEMU, or measured on FireSim. It is retained only as a
combined category sensitivity ablation, not an indexed-only proposal. The candidate manifest applies
to a clean pinned-source worktree and all eight postimage hashes validate; the
structural-patch suite passes. Do not dispatch it before full-workload local
correctness and review of the exact width-only cost baseline. Preserve V1 as
the neutral control.

Patch and manifest: `nonunit-memory-v2.patch` and
`nonunit-memory-v2.json`. The manifest binds the patch to the pinned GCC
revision and marks this coefficient exploratory; it is not calibrated or
hardware-approved.

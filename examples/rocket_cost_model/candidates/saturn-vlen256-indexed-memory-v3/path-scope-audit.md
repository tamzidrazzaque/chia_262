# V3 path-scope audit

Date: 2026-12-01

## Purpose

Check whether V3's Saturn gather/scatter category reaches masked indexed
operations, direct-strided operations, or grouped/segmented operations. This is
a local GCC costing/codegen check; it does not qualify V3 for FireSim.

## Reproduction

The synthetic source is [`path-scope-probe.c`](path-scope-probe.c) (SHA-256
`cd3638907e199dfed779907a5ed536ba9d18ba673e54a3d4508b5c4ffb466397`). It
contains indexed load/store loops, a runtime-stride load, and two-field
interleaved load/store loops. Filtered cost records and V3 assembly are
preserved under [`path-scope-results/`](path-scope-results/); full vectorizer
dumps are generated locally rather than checked in. Both compilers used:

```text
-O3 -S -march=rv64gcv_zvbb -mabi=lp64d
-mtune=saturn-refv256d128 -mrvv-vector-bits=scalable
-fdump-tree-vect-details
```

V3 compiler SHA-256:
`cf81e3d308deff136eca6a774fc2662df128e95cdbbbe9cedc35bf1836398906`.
Width-only compiler SHA-256:
`75b8c7996abb97818220f316978f43996fc7b62c10d6ab20c2933943505fa7a3`.
The two assembly outputs are byte-identical (SHA-256
`8377c75a4a23d0cb2359f2c84ca574ae33b6277133922003d6d30d822ca31796`).
To regenerate both full dumps and confirm the assembly comparison, run
`run-path-scope-audit.sh V3_COMPILER WIDTH_ONLY_COMPILER OUTPUT_DIR` with the
same compiler binaries; the script prints input and output hashes.

## Results

| Access | GCC cost path / dump | Emitted operation | V3 scope result |
|---|---|---|---|
| Indexed load, variable trip count | `MASK_LEN_GATHER_LOAD`; V3 records `vector_gather_load` at 2x category price | `vluxei64.v` | Included; tail is represented by mask/length IFN |
| Indexed store, variable trip count | `MASK_LEN_SCATTER_STORE`; V3 records `vector_scatter_store` at 2x category price | `vsuxei64.v` | Included; tail is represented by mask/length IFN |
| Runtime-stride load | `MASK_LEN_STRIDED_LOAD`; remains the scalar-load lane surrogate | `vlse32.v` | Excluded from V3 multiplier by the shared direct-strided support predicate |
| Two-field interleaved load | Segment/lane load costs; no gather/scatter category | `vlseg2e32.v` | Excluded; segment handling remains separate |
| Two-field interleaved store | Scalar-store lane surrogate; no gather/scatter category | `vsse32.v` | Excluded; native strided store remains separate |

The indexed cases show the intended costing change, but the cost changes were
not large enough to change this probe's vectorization or assembly. The strided
and grouped cases remained unchanged between V3 and width-only. This is
consistent with the source: the generic `record_stmt_cost` remap only applies
when the statement is already marked gather/scatter, while direct-strided
costing and lowering share `vect_direct_strided_load_store_supported_p`.
Grouped segment operations use their own vector load/store path in this
probe.

The GCC source audit found the gather/scatter marker assigned from recognized
gather/scatter data references (`tree-vect-data-refs.cc`, around line 5103).
Explicit native gather/scatter costing and regular non-unit access costing
both route through the `VMAT_GATHER_SCATTER` analysis in
`tree-vect-stmts.cc`; supported direct-strided IFNs are tested before choosing
the gather/scatter category. The generic remap in `record_stmt_cost` also
prices a generic load/store attached to a gather-marked statement as a
gather/scatter operation. The synthetic probes found no segment or supported
direct-strided path entering that category. The saved output lets a reviewer
confirm the five probed cases directly; this is not a claim that every SLP
arrangement or target fallback has been covered.

## Limits and decision

This closes the identified local path-scope question for these five cases:
indexed tails, runtime-stride access, and simple two-field interleaving. It is not an
exhaustive proof for every SLP/grouping arrangement, every masked form, or
every GCC target fallback. Keep those cases as a limitation. No hardware run
is justified by this probe alone: the NAB codegen effect remains small and
workload runtime importance is unknown. Preserve V3 as a local structural
sensitivity result and do not claim the factor of two is calibrated.

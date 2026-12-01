# Saturn indexed versus direct-strided costing probe v3

This is a local structural experiment on top of the VLEN256 width-only model.
It keeps the exploratory factor-two cost for indexed gather/scatter, while
keeping the existing scalar-lane surrogate for direct-strided operations when
GCC supports the direct-strided IFN.

## Why the split uses the lowering predicate

In this GCC revision, `gs_info.ifn` is populated by gather/scatter analysis; it
does not say whether a regular non-unit access will lower to a direct-strided
IFN. GCC makes that choice later in `vect_get_strided_load_store_ops`, using
`direct_internal_fn_supported_p` for `IFN_MASK_LEN_STRIDED_LOAD/STORE`. Cost
analysis previously skipped that test because it only ran during transformation.

V3 factors the exact support test into
`vect_direct_strided_load_store_supported_p` and uses it both during costing
and lowering. The cost site classifies a direct-strided case only for the
non-explicit-gather `VMAT_GATHER_SCATTER` path and only when the direct IFN is
supported. If unsupported, the generated fallback uses vector offsets and the
indexed gather/scatter cost category. Explicit gather/scatter statements remain
indexed.

## Evidence and predicted effect

The target microbenchmark screen found distinct behavior: adjusted indexed
load/store cycles per operation rose approximately 6/11/16 from VL1/2/4,
while direct-strided load rose approximately 6/6/11 and direct-strided store
approximately 6/6/16. These hot single-destination measurements retain
counter/fence overhead and do not calibrate GCC's abstract cost units. V3 uses
the same factor-two sensitivity value as V2 solely to test whether separating
the paths changes vectorizer decisions. It is not a cycle-to-cost conversion.

Expected code-generation effects are limited to profitability decisions for
indexed operations on `-mtune=saturn-refv256d128`; direct-strided costs retain
the original scalar surrogate when that lowering is available. ISA legality,
scalable-vector semantics, contiguous memory, segment handling, and non-Saturn
tuning are intended to remain unchanged. Validation compares
cost dumps and emitted IFN/opcode for indexed gather, direct-strided supported,
and direct-strided fallback cases; broader masked/partial-vector coverage remains. The patch is approved only for controlled local validation. It is not approved for a full workload hardware run.

## Current status

The candidate was built incrementally with GCC 15.1.0. On NAB `molutil.c`,
the indexed gather at source line 583 remains count 4 / cost 8 (vector
inside cost 12; runtime threshold 8; static threshold 20). The direct-strided
load at line 603 returns to four scalar-load costs (vector inside cost 7;
runtime threshold 4; static threshold 15), versus V2's gather-category cost 8
(vector inside cost 11; runtime threshold 16; static threshold 64). The dump
shows the direct `MASK_LEN_STRIDED_LOAD`, and assembly emits both `vluxei64.v`
and `vlse32.v`. `molutil.s` is byte-identical to V2 at SHA-256
`6854befa373754d1affbb9982b849f592e33aa46d181ae545c8fcf45275e6ad6`; this
source file's vectorization decisions and code are unchanged. Synthetic tests
confirm indexed-load and indexed-store fallback emits `vluxei64.v` and
`vsuxei64.v`; a struct-of-two-int case emits a direct `vsse32.v` store. This
is targeted compiler evidence, not a full NAB rebuild, correctness execution,
or hardware result. V3 is a structurally split sensitivity probe, not a
calibrated or hardware-approved model.

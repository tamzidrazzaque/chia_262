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
and direct-strided fallback cases. A focused masked-tail/strided/segmented
scope audit is now recorded below; it does not cover every SLP arrangement or
target fallback. The RISC-V category price also
applies to generic gather/scatter cost records remapped by
`record_stmt_cost`, so audit all such callers/lowerings before treating V3 as a
strictly native-IFN-only hardware treatment.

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
`vsuxei64.v`; a struct-of-two-int case emits a direct `vsse32.v` store. The
focused scope comparison and retained compiler outputs are recorded in
[`path-scope-audit.md`](path-scope-audit.md).
It covers variable-trip-count masked indexed load/store, runtime-stride load,
and two-field segmented-load and strided-store cases. Only the indexed cases
receive V3's adjusted category price; assembly for these probes is unchanged
from width-only, and segmented/strided cases remain on their prior cost paths.

A full private NAB test-input build was then compiled with V3 and with the
existing width-only GCC package, using matching Saturn ISA/tune/vector flags.
All 20 object files were compared: 19 are byte-identical, while
`regex-alpha/regcomp.o` has exactly one instruction-stream difference. In the
inlined `p_bracket` path, V3 changes the immediate in the scalar-fallback
guard from 6 to 12 before the existing RVV indexed-load loop (the loop's
`n-1` count means the scalar path covers up to 7 versus 13 elements). Its
vectorizer dump shows the
affected `.MASK_LEN_GATHER_LOAD` cost doubling from 8 to 16 for the same
estimated vector type; the `molutil.c` indexed gather similarly changes from
4 to 8. This is an intended cost-model-driven profitability/code-generation
effect, though its runtime importance in NAB is unknown. The two complete
executables both pass the SPEC test input under QEMU/specdiff. Their ELF hashes
differ; do not interpret this as an application performance result.

This is local full-workload correctness and code-generation evidence, not a
target timing result. The focused path audit closes the identified masked-tail,
runtime-stride, and simple grouped/interleaved checks, but is not exhaustive
for every SLP arrangement or target fallback. The factor-two value remains
exploratory and is not calibrated to GCC cost units. V3 remains unapproved for
FireSim because the NAB codegen effect is limited to one guard immediate and
its dynamic importance is unknown; there is no compelling workload-level
candidate yet. An independent review recommended no NAB pilot: it would
primarily measure unknown hotness for one parser guard, while the indexed loop
itself is unchanged and the microbenchmark did not compare the scalar fallback.
The next memory proposal should test an indexed vector-versus-scalar crossover
with explicit setup and active-element request demand. Its source-grounded
hypothesis, evidence hashes, reasoning
history, validation gates, and hardware deferral are captured in
[`structural-proposal.json`](structural-proposal.json). The repository-local
standard-library validator is `examples/rocket_cost_model/saturn_structural_proposal.py`;
the numeric CHIA proposer remains unchanged.

# Current-profile GCC DIV mode-selection diagnosis

## Finding

At `N=64`, the matched current-profile Rocket and Saturn builds both
auto-vectorize the `uint64_t` array-division loop and both emit `vdivu.vv`
with `e64,m1`. The generated loop shape differs:

- Rocket chooses the scalable `RVVM1DI` path. It sets AVL from the 64
  remaining elements, advances pointers using the returned VL, and loops.
  For VLEN256/e64/m1 this is VL4, or 16 full vector iterations.
- Saturn chooses fixed-length `V16QI` (128-bit) costing mode. Lowering emits
  `vsetivli zero,2,e64,m1`, 16-byte pointer advances, and a loop, so the
  workload executes 32 vector iterations at VL2.

This is a real compiler code-generation difference, not a hardware result.
QEMU 8.2.2 on `rv64,v=true,vlen=256,elen=64` reports
`arithmetic-boundary: pass N=64` for scalar, Rocket and Saturn. The output is
functional validation only; there is no target timing for these ELFs.

## GCC decision trace

The source loop is `bench.c:48`, with 64 unsigned 64-bit divisions. In the
scalable candidate, both profiles report vector-body cost 5, prologue cost 1,
vector-outside cost 1, scalar-iteration cost 4, and profitability thresholds
2. The final mode comparison estimates scalable VF2 for Rocket but VF4 for
Saturn. Each also has a VLS `V16QI` candidate at fixed VF2 with body cost 4,
no prologue/outside cost, scalar-iteration cost 4, and threshold 2.

Rocket selects `RVVM1DI`. Saturn's dump says `Preferring VLS loop because it
can be unrolled`, reports 64 estimated statements for that unrolled VLS
case, and selects `V16QI`. The generated Saturn assembly remains a loop; the
trace's unrolling estimate must not be mistaken for a fully unrolled binary.

The profile's Saturn width-estimation hook returns
`val.coeffs[0] + val.coeffs[1]` for the likely scalable cost estimate, while
the default estimate returns `val.coeffs[0]`. For the scalable VF polynomial
in this comparison, that changes the estimate from 2 to 4. GCC's
`record_potential_vls_unrolling` and `better_main_loop_than_p` use this cost
estimate in their VLS-versus-VLA choice. This is consistent with the observed
mode-selection path. The experiment does not isolate the width hook from
every other Saturn-tune property, so the attribution is strong but not a
separate hook-ablation result.

A one-parameter diagnostic confirms the VLS-selection threshold. GCC's
`max-completely-peel-times` default is 16. With the Saturn profile and
`--param=max-completely-peel-times=15`, the trace chooses scalable `RVVM1DI`
instead of VLS, QEMU passes, and the complete ELF is byte-identical to the
Rocket N=64 ELF (`3e2e7699…`). With the default 16, Saturn's estimated VLA VF4
makes `64/4 = 16`, so the VLS-unrolling heuristic is eligible; Rocket's VF2
makes `64/2 = 32`, so it is not. Source inspection shows the heuristic uses
the likely VF of the scalable candidate to estimate VLS iteration count,
although the fixed VLS candidate here is VF2. Thus the Saturn hook appears to
make GCC undercount the fixed-width VLS iterations (16 estimated versus 32
at AVL2), causing an optimistic unroll preference. The final Saturn binary
is still looped rather than fully unrolled. This is a concrete mode-selection
and estimate-consistency concern; it is not evidence that the chosen code is
slower.

The arithmetic operation itself is not modeled specially here: GCC records
`_1 / _2` as one generic `vector_stmt` with cost 1 in both profiles. The
hardware characterization in [`README.md`](README.md) is consistent with
vector DIV/REM lane service through the iterative shared unit, but its
single-sample data does not justify a GCC cost-unit conversion or a numeric
coefficient. This trace therefore identifies two distinct research questions:

1. Does the expected-width estimate lead to a useful VLS/VLA decision on the
   fixed VLEN256 Saturn target?
2. Does generic unit costing for vector DIV/REM misstate its profitability
   relative to scalar code on this iterative execution path?

Neither is answered by QEMU correctness or this compile-only comparison.

## Matched trip-count screen

I rebuilt scalar, Rocket and Saturn roles for N=2, 4, 8, 16, 32 and 64 with
the same compiler, flags, source and link environment. All 18 passed the same
QEMU correctness check. N=128 remains held out. For `int_div`, both vector
profiles use fixed AVL2 through N=32; those known-trip-count bodies contain
N/2 static `vdivu.vv` instructions and no loop branch. At N=64 the code shapes
diverge: Rocket uses one scalable `vdivu.vv` in a loop, Saturn one fixed-AVL2
`vdivu.vv` in a loop. Thus the width/VLS choice appears only at the largest
screened trip count; the screen does not show which form is faster.

| N | Rocket `int_div` | Saturn `int_div` | Scalar/Rocket/Saturn QEMU |
|---:|---|---|---|
| 2 | Fixed AVL2, 1 `vdivu.vv`, no branch | Same | Pass / pass / pass |
| 4 | Fixed AVL2, 2 `vdivu.vv`, no branch | Same mode | Pass / pass / pass |
| 8 | Fixed AVL2, 4 `vdivu.vv`, no branch | Same mode | Pass / pass / pass |
| 16 | Fixed AVL2, 8 `vdivu.vv`, no branch | Same mode | Pass / pass / pass |
| 32 | Fixed AVL2, 16 `vdivu.vv`, no branch | Same mode | Pass / pass / pass |
| 64 | Scalable AVL from remaining count, one `vdivu.vv` loop | Fixed AVL2, one `vdivu.vv` loop | Pass / pass / pass |

Pinned source trail for the mode decision:

- The Saturn likely-width override is in `gcc/config/riscv/riscv.cc:11853–11865`.
- `vect_vf_for_cost` delegates to the target estimate hook in
  `gcc/tree-vectorizer.h:2234–2260`.
- The VLS unroll estimate uses that cost VF at
  `gcc/config/riscv/riscv-vector-costs.cc:953–984`; the mode chooser honors it
  at `:1014–1040`.
- The default peeling bound of 16 is `gcc/params.opt:515–517`.

The trip-count artifacts and per-ELF hashes are recorded in
[`current-profile-tripcount-sweep-20261202.json`](current-profile-tripcount-sweep-20261202.json).

## Reproduction and provenance

The builds were reproduced into private scratch storage using the same
compiler, source and flags. All three reproduced ELF hashes match the earlier
current-profile artifacts exactly. The canonical source is
[`arithmetic_autovec_boundary_v1/bench.c`](../../../microbench/arithmetic_autovec_boundary_v1/bench.c).

- GCC package version: `g1b306039a` (GCC 15.1.0).
- `xgcc` SHA-256: `db7a73f2d023831dd5d6f3661a2a3104aaa2be473266e90df59d0ad72334b9a8`.
- `cc1` SHA-256: `89211d35b499bf2f43af609b7ad75c4b6135690579a8244572ef27c4e72879b0`.
- Benchmark source SHA-256: `22e2eca775739536ef2ec855a3ba9607272d28f111dce2d2d4631612764b789f`.
- GCC `riscv.cc` SHA-256: `92921ee00d1f9e45e77d03945509db90c777c5e2516ddcdd05546b68652daa38`.
- GCC `params.opt` SHA-256: `92687fb5684dc9f4b383c747564d52c0a5c1c4a0dcb559d47264c1363716b8dc`.
- Common compile flags: `-O3 -static -march=rv64gcv -mabi=lp64d -mrvv-vector-bits=scalable -DN=64 -fopt-info-vec-all -fdump-tree-vect-details`.
- Scalar additionally used `-mtune=rocket -fno-tree-vectorize -fno-tree-slp-vectorize`.
- Rocket used `-mtune=rocket`; Saturn used `-mtune=saturn-refv256d128`.
- QEMU: 8.2.2, CPU `rv64,v=true,vlen=256,elen=64`.

ELF SHA-256:

| Role | SHA-256 |
|---|---|
| Scalar | `2ef38e4e64b29dbc38846d183c5046d147d3f1750f5aeb94e0ea93634200eda9` |
| Rocket | `3e2e7699a28c39abae737a956c24829ce666a90f2eff279f9a1e3289ba00d5fe` |
| Saturn | `d9bf75e36aa60e180660474515b9b2818587195c2a281761c3523a82d0f2e4fd` |

Exact command files, full dumps, disassembly and QEMU outputs remain outside
Git at `/scratch/trazzaque/Corey/intdiv-current-profile-repro-20261202/`.
They contain only this generic C microbenchmark, not licensed SPEC material.

## Next experiment

Keep the hardware image and worker state unchanged. First prototype a narrow
mode-aware correction so the VLS-unrolling estimate uses the selected fixed
VLS VF, while preserving a separate VLEN256 estimate for scalable VLA costs.
Screen the candidate locally on N=2–64 and held-out N=128 without changing ISA
legality or runtime VL semantics. Then test an isolated DIV/REM-specific
vector-cost representation against the current generic `vector_stmt` charge,
keeping integer add/multiply and scalar DIV controls. Use existing hardware
data only to motivate the second hypothesis; do not translate its cycles
directly into GCC units.

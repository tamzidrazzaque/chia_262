# s114 vector-sequence isolation

This is a correctness-only diagnostic for the bounded s114 vector mismatch.
It does not measure performance and is not a retry of a consumed TSVC stage.

The test uses explicit RVV intrinsics so the instruction classes are fixed and
auditable. It keeps the 256-float (1024-byte) row stride and tests, separately:

1. `vlse32.v` plus contiguous `vse32.v` (`strided-copy`)
2. `vle32.v` plus `vse32.v` (`contiguous-copy`)
3. simultaneous strided and contiguous loads, without FP, with two stores and
   the same in-place address pattern (`dual-load-no-fp`)
4. two contiguous loads, `vfadd.vv`, and a contiguous store (`contiguous-fp-add`)
5. the same in-place two-load/two-store pattern as case 3, adding `vfadd.vv`
   and storing its result to the original destination (`s114-combined-in-place-matched`)
6. the exact one-store s114 instruction sequence (`s114-combined-in-place`)

Every case has a scalar full-matrix oracle. Case 3 and case 5 use matched
loads, stores, and in-place addresses; the added vector arithmetic is the
intended instruction-class difference. Case 6 preserves the exact original
single-store sequence. The harness runs every case even after a failed oracle,
then reports each outcome and the final failure count. Exit status zero means
the diagnostic completed; it does not mean every case passed. This prevents an
early strided-memory failure from hiding the independent contiguous-FP control.
The markers are written to stdout and `/dev/console`, so a future bounded guest
run can distinguish actual case completion from simulator heartbeat. A failure
of case 1 while case 2 passes implicates the
strided-load/store path; a failure of case 3 implicates the two-load case; a
failure of case 4 implicates the contiguous FP path; case 3 passing while case
5 fails implicates FP or its interaction with these memory operations; case 5
passing while case 6 fails implicates the original store shape. These outcomes
narrow hypotheses but do not by themselves identify an RTL cause.

## Local validation

Build from the already available GCC 15.1 Saturn-enabled tree using the
existing RISC-V sysroot/binutils and QEMU. Run under both VLEN=128 and
VLEN=256. The audited code uses `e8,mf4` with EEW32 memory operations in the
copy and dual-load paths; RVV effective EMUL is 1 for these operations. The FP
paths use `e32,m1`. Disassembly confirms the 1024-byte `vlse32.v` stride and
expected `vle32.v`, `vfadd.vv`, and `vse32.v` sites. QEMU establishes
functional correctness only. Do not use QEMU cycle output.

Any target execution requires a new fixed generic-C contract, a fresh
platform-bound worker preflight, guarded guest construction, and correctness
validation. It must be a new correctness-only task with no timing rows; do not
reuse the failed s114 timing bundle or interpret this diagnostic as an
explanation for old TSVC timeouts.

These are explicit-intrinsic sequence probes, not GCC-generated loop variants.
The matched cases localize only the tested instruction/footprint combination:
case 3 versus case 5 adds `vfadd.vv` while retaining the two loads, two stores,
and same-allocation access pattern. At this fixed bound, source column
`src[0..47][48]` and destination row `dst[48][0..47]` are disjoint; they do not
overlap at `[48][48]`. Case 5 versus case 6 also changes the auxiliary-store
shape. A failure therefore does not by itself establish a general aliasing,
memory-ordering, or Saturn RTL defect.
The diagnostic must preserve per-case output and UART markers. If an oracle
fails, the process may still exit zero to preserve later cases; the adapter
must mark correctness false and emit no timing rows.

The local validation receipt, including final source/manifest/ELF identities,
QEMU version and output hashes, and audited instruction sequences, is
[`validation.json`](../../hardware_review/characterization/s114-sequence-isolation-qemu-20261204/validation.json).
It records only QEMU correctness; no Saturn target task has been staged or run
for this revised diagnostic.

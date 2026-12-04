# Bounded s114-shaped C kernel

This probe isolates the cost-model decision seen in TSVC-RVV s114 without
running the full suite. Its inner loop preserves the relevant operation and
layout: a strided FP32 load `aa[j][i]`, a contiguous FP32 load `bb[i][j]`, an
addition, and a contiguous FP32 store `aa[i][j]`. The arrays retain a
256-element leading dimension (1024-byte row stride), while the outer bound
limits total work.

The loop shape is independently transcribed from TSVC-RVV revision
`70718d5eaf03e8112be95d1f7439f81278f13881`, `src/tsvc.c` s114. The source is
not copied from TSVC; the original expression and upstream file hash are
recorded with the private build receipt. The bounded probe tests outer limits
16, 32, and 64. The current s114 profitability trace predicts different
vector/scalar code at its issue-cost boundary, so inspect emitted assembly and
the actual vectorizer decision for every profile rather than assuming the
smaller loop retains the same treatment.

Each binary runs a CSR scale sanity gate and five raw `rdcycle` samples per
limit. The timed region contains repeated calls to only the kernel; array
initialization and bytewise checksum are outside the boundary. The program
uses `fence iorw,iorw` around cycle reads and checksums the full array after
each trial. It writes role-bound main-entry, counter-gate, case-start and
case-complete markers directly to guest `/dev/console`; the case-complete
checksum is checked against the captured result row. This differentiates
actual kernel completion from simulator heartbeat. Counter validity is still
an experimental gate, not a claim that the counter protocol has been formally
certified. Keep the fixed-trip 32 case for calibration and 64 as a held-out
case; do not tune and validate on both.

Roles to compare are scalar, stock Rocket auto-vectorization, Saturn
request=3/issue=3, and Saturn request=3/issue=4. This is a focused test of the
previously observed s114 issue-cost boundary, not a substitute for TSVC or an
application-level result. Build outputs, raw timing binaries and QEMU
transcripts remain outside Git. The fixed admission/collection contract is
[`s114-bounded-cycle-v1.json`](../generic_c_lane_v1/s114-bounded-cycle-v1.json);
the local-only codegen and QEMU validation record is in the adjacent
`hardware_review/characterization` directory.

# TSVC fixed validation batch attempt (2026-12-04)

## Identity and setup

- Canonical code commit: `7ec33188ca35ac9998a69db3f1f4737649598723`.
- Workload: `tsvc-validation-batch-v1`, sample `2`; manifest SHA-256
  `818422c588f421923910445c919c172e898712108a2a7c796148e80295c0b1ee`.
- The private bundle contains scalar, stock-GCC, Saturn-tuned, and profitability-
  bypass ELFs, all built from the pinned TSVC-RVV source and same marker patch.
  QEMU completed all twelve invocations; its saved progress streams show only
  the requested primary/reference pair for each invocation. QEMU is correctness
  screening only.
- The guest was staged on worker 2 against the accepted AGFI, driver, VLEN=256
  and DLEN=128. Stage plan SHA-256:
  `0abf098ffa4ad1892703ac8fa9d97eeb4a85740254c3577c46ede3227a4c9ac7`; installed
  rootfs SHA-256:
  `049d04821f034c58e5ba4ec4b2e06b750829e3fad11e30e3814a6edb246b8f95`.
  The base rootfs, boot binary, trigger helpers, driver, and FPGA image were not
  rebuilt or changed. FireMarshal skipped existing base-image targets and its
  inherited host-init reported `make: Nothing to be done for 'all'.`

## Outcome: no performance sample

The exact guarded FireSim task entered Linux and reached the generic-C runner.
Guest markers show scalar `s112` and `s122` completed their main routines.
Scalar `s000` exited with status 139 while the marker stream reported
`s4115_ref`; the trap was a user-mode load page fault (cause 13, bad address
`0x95d1c0`). In addition, scalar `s112` emitted markers for loops outside the
manifest's requested `s112` and `s112_ref` pair. This violates the fixed
per-kernel selector contract, so the apparent completions are not accepted as
isolated-kernel validation.

The stock `s000` role began, but the UART stopped partway through its
`main-entry` progress marker. It produced no complete `init-complete`,
`kernel-start`, or `kernel-complete` marker over more than eleven minutes. The
FireSim status heartbeat continued; that is not evidence of guest or benchmark
progress. The 900-second manager invocation timed out. The exact driver was
then stopped with the reviewed hash-bound diagnostic cleanup, preserving the
UART. No role produced a valid cycle result, and no CHIA performance feedback
was issued.

The marker mismatch and scalar fault point first to a hardware-versus-QEMU
execution discrepancy or a workload-selection/correctness problem that must be
understood before measuring this batch. This “scalar” executable also runs the
suite's explicit `_ref` functions, including RVV intrinsics, so the role is not
a pure scalar-only process. The trace does not prove which preceding operation
corrupted state. It does not explain historical s114, s2102, or s31111 timeouts,
and does not establish an RTL cause. The stock initialization stall also
remains unexplained. Do not retry this sample or interpret simulator runtime as
kernel progress.

## Evidence and worker state

Raw, private evidence is under
`/scratch/trazzaque/Corey/tsvc-validation-batch-v1-20261204/raw/worker2-sample002/`:

- UART SHA-256 `fb1d1595b0df09e50701c709d1f141fa6a990a31d0f3e23d6b4667389e60278d`.
- Exact-driver stop receipt SHA-256
  `40279f0d11ad2900d2b1e9a7dfd17ed8a93dcc17d611fb5fc10fecf53a856306`.
- Strict idle postflight SHA-256
  `6785ad6d6eb18bf875e1706afcdb6047df86385832790ab3a0f81bd5ae38c390`.

Worker 2 passed read-only postflight and is idle with about 5.54 GB free. Worker
1 passed fresh read-only preflight and is idle with about 3.89 GB free; no image
or task was staged there. Both retain the accepted platform configuration. No
other worker task was touched.

The subagent persistence endpoint failed during this checkpoint; the two
available review agents could not inspect files because their execution host
was unavailable. No independent subagent analysis is claimed. Failure-analysis
work remains open.

## Next steps

1. Explain the mismatch between manifest selectors and actual TSVC loop markers
   from the exact generated runner/ELF, and fix the selection path before any
   new measurement. Add an integration test that rejects extra or missing
   selected-loop markers.
2. Inspect why scalar s000 reaches `s4115_ref`, and why stock stalls before
   `init-complete`. Use the saved UART and exact private binaries; do not presume
   the cause is Saturn or the earlier vector RTL issue.
3. Build a smaller batch with exact selector behavior, bounded deterministic
   initialization, and progress-marker completeness verified on QEMU. Preserve
   original kernel bodies and seed semantics for any reported TSVC result.
4. Reclaim worker 1 storage only from identified, inactive, replaceable staging
   files after verified archival; do not delete accepted artifacts or unique
   results. Reuse worker 2 only after fresh admission and a corrected bundle.
5. Resume target cycles only after exact role/selector and correctness gates
   pass. Keep the cycle-boundary limitations in `generic_c_lane_v1/README.md`
   attached to exploratory results.

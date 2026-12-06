# Boot failure causal audit

The earlier statement that guest layout normalization fixed MCF's boot problem
was stronger than the experiment supported. Layout and the image were changed
together. A subsequent successful run establishes a working image, not the
cause of the earlier failure.

## Checked evidence

| Case | Kernel symbol | Reported EPC | Containing 32-bit instruction begins | Trap value |
|---|---|---|---|---|
| Original MCF role 3.2 and exact symptom retry | `kobject_get` | `0xffffffff8078cc5a` | `0xffffffff8078cc58` | `0x60e20207` |
| NAB stock-vector control | `vfs_statx` | `0xffffffff801c4e50` | `0xffffffff801c4e4e` | `0x67110007` |

Both failures report instruction exceptions at a branch's second halfword. The
printed bytes agree with the corresponding kernel disassembly. This is a
shared symptom, not yet a root-cause attribution to Saturn, Rocket, Linux,
FireSim or the packaging code.

Read-only filesystem checks passed for the retained failed MCF images, the
layout-matched MCF image, and the passed/failed NAB images. All use the same
accepted boot binary. Passed and failed NAB source images still match their
receipts; BusyBox, inittab, rcS, S99run, mdev/network startup, hostname and the
benchmark executable compare identically. The workload fingerprint also
matches. Their 37-line runner scripts differ only in the run-identity JSON
line. Thus no filename/invocation mismatch analogous to the earlier producer
change was found in the NAB control.

A relevant historical [Chipyard clock-crossing issue](https://github.com/ucb-bar/chipyard/issues/2103)
was checked rather than assumed applicable. Its linked [Rocket fix](https://github.com/chipsalliance/rocket-chip/pull/3693)
is already an ancestor of the pinned source. The deployed Saturn configuration
uses `WithFireSimConfigTweaks`, not the test-chip variant discussed there.
That report is not evidence that our image has the same fault.

## Controlled next test

Use preserved failed image A and preserved successful image B on the same
admitted worker, kernel, driver, FPGA image and memory model:

1. Replay A without tracing.
2. Replay B without tracing.
3. Replay A again without tracing.
4. Replay A with PC-triggered TracerV around the failing kernel function.

Do not rebuild the guest or change filenames between these attempts. Each
replay gets a separate guarded audit directory, fresh preflight and worker
lease. A diagnostic host-time limit bounds the boot test. Changing only a diagnostic
suffix is common to untraced controls. Tracing is
introduced separately so its effect is observable.

`saturn_boot_replay.py` reuses the accepted native adapter and execution guard.
It rechecks immutable image bytes on the manager and worker, preserves original
attempt records, and writes explicitly diagnostic completion records that the
performance collector rejects. Raw traces remain private. This test can
separate reproducible image-sensitive failure from changing initialization or
launch state; the first divergent instruction still requires trace analysis.

The existing MCF campaign continues because its latest candidate completed
correctly. NAB's current scalar/vector qualification continues, while candidate
auto-start is held for this diagnosis. Its fresh scalar qualification already
passed at exactly 36,937,795,127 cycles, matching its earlier pilot. Successful
qualification alone will not be described as a repair of the kernel fault.

## Rejected initial replay setup and separate correctness failure

The first four replay attempts stopped before the relevant boot interval.
The accepted FireSim scheduler parses `+max-cycles` using 32-bit `atoi`.
The requested 6,000,000,000 wrapped to 1,705,032,704, and UART reports timeout
after 1,705,032,705 cycles. Those attempts and the header-only trace are retained
but provide no A/B boot conclusion. Replay now leaves target plusargs unchanged
and uses an explicit 300-second host budget with guarded evidence capture.
Normal performance runs do not use that diagnostic deadline.

The fresh NAB vector qualification completed but failed output validation.
The installed official SPEC comparator independently rejected it using
`--reltol 0.01 --skipreltol 2` (without missing-line relaxation). Five numeric
values differ; four exceed 1%, with a maximum relative difference of about
7.68%. This is separate from the kernel panic and is not merely the stricter
local validator rejecting an official pass. Its raw output remains private.

MCF's completed manager records were recovered after its local controller
ceased running. Archive, bundle, executable and receipt bindings were rechecked
and paired feedback recomputed before restoring the result. Candidates 3.3016
and 3.3017 regressed approximately 1.78% and 1.89%, respectively. Their hardware
runs were not repeated. The resumed user-service controller retains these
results and starts at 3.3018; its current model remains GPT-5.6 Sol/high.

## Completed exact-image comparisons and current hold

With the corrected host-time bound, untraced A/B/A attempts reproduced the
original kernel panic twice on failed image A; preserved image B reached the
workload. Traced image A also reproduced the panic. The images were not rebuilt.
This establishes an image-sensitive, repeatable trigger, not a filesystem or
hardware root cause.

A further raw-trace comparison reproduced A's panic. Its B control exhausted
the diagnostic host budget without a boot conclusion. Raw trace beats contain
sparse valid PC records and many zero records, while the captured PCs skip
intervening instructions. Checking the full eight-word beats did not recover
those missing instructions. The pinned F2 driver drains streams with 32-bit
BAR4 reads, while the generated CPU-managed AXI interface is 512 bits and its
queue reads are destructive. That is a concrete trace-transport concern to
investigate; these traces do not yet establish the first divergent instruction
or prove that transport caused the Linux or numerical failure.

The bounded NAB output-repeat diagnostic has now run twice in one guest using
the unchanged role-2 ELF. Both runs passed official output comparison, despite
different executable mappings. This does not revisit the pre-workload kernel
panic and does not explain its cause; see `NAB_OUTPUT_DIAGNOSIS.md` for the
separate workload evidence. No RTL fix, cost-model candidate, or performance
result follows from the repeat diagnostic. Further NAB hardware work remains
held while the MCF campaign continues.

## New generic-C repeat evidence (2026-12-03)

A new DIV/REM v2 sample on worker 2 reproduced the `S10mdev` illegal-instruction
signature before the benchmark runner started. The bound UART again reports
cause 2 at `kernfs_get_inode+0xa8`, instruction word `0x85260207`, VS Off, and
the saved `a4=0` branch context. It has no workload correctness or cycle data.
The current image, prior successful worker-2 image, and prior failed worker-1
image have matching logical rootfs contents except for generated run/stage
identities. Consequently, differing benchmark payload/startup files do not
explain this run's outcome, though ext4 layout and boot/runtime state remain
uncontrolled. This repeats the trap signature, not an RTL diagnosis or proof of
intrinsic nondeterminism. The exact attempt and file-level comparison are recorded in
[`int-divrem-v2-repeat-20261203.md`](hardware_review/int-divrem-v2-repeat-20261203.md).

## Recovered VLS sample-1 evidence (2026-12-03)

The consumed mode-aware VLS sample 1 did reach Linux, then panicked before
workload dispatch. Its accepted-bootbinary-bound kernel dump records PID 51
(`mkdir`) at `vfs_statx+0x4e` (`EPC=ffffffff801c4e50`), cause 2,
`stval=0x67110007`, and VS Off. At `vfs_statx+0x4c`, the bound bytes decode
to 32-bit `bge a4,zero,+8`. Saved `a4=ffffffffd8814f2800` is negative, so if
that branch is the dynamic predecessor, the normal not-taken next PC is
`+0x50`, while the observed EPC is the second halfword at `+0x4e`; the taken
target is `+0x54`. The word at `+0x4e` matches the reported trap value and is
an indexed segmented vector-load encoding if fetched there. VS Off explains
the exception once at that PC, not how the PC was reached.

This is a separate kernel site from the repeated `kernfs_get_inode+0xa8`
signature. Together they support a branch-interior / instruction-length or
redirect-state hypothesis more strongly than either alone, but both lack
dynamic predecessor and frontend/fetch evidence. The TraceRV transport smoke
failed its strict expected-PC sequence, so it cannot resolve that gap. Do not
claim an RTL cause or use this failed guest as cost-model evidence. Exact
identities, hashes and caveats are in
[`SATURN_GUEST_PANIC_INVESTIGATION.md`](SATURN_GUEST_PANIC_INVESTIGATION.md)
and the sanitized
[`vls-v2-boot-panic-20261202.json`](characterization/vls-v2-boot-panic-20261202.json).

## Cross-worker repeat with the same DIV/REM N=12 bundle (2026-12-06)

The parent/element3 N=12 pilot was staged separately on both workers with
opposite role order. Both guests reproduced the same fatal instruction
exception in `S10mdev` at guest uptime 1.033294 s, before the `S99run`
dispatch marker. The saved register state and trap fields match: EPC
`0xffffffff80060004` (`do_raw_spin_unlock+0x88/0x11e`), cause 2,
`stval/badaddr=0x00000000000f0007`, `sstatus=0x0000000200000120`, and
`a4=0`. The two 16,646-byte UART captures are identical after normalizing the
outer FireSim script-start line. The accepted bootbinary, AGFI, and driver
hashes match across both runs.

The ext4 rootfs hashes differ because each is a distinct staged image, but
read-only `debugfs` extraction found identical bytes for `/etc/inittab`,
`rcS`, `S10mdev`, `S99run`, BusyBox, and `/firemarshal.sh`. The expected
sample-specific `run.sh` role order and stage identity differ; neither ran.
Both workers passed fresh read-only postflight and are idle. The guarded
fatal-evidence helper archived the worker-2 UART and terminated only its
matched driver after confirming the exact job and accepted driver hash.

This materially weakens worker-specific, ELF-payload, and init-script-content
explanations for these two attempts. It supports a common early-boot trigger
under the accepted image/driver configuration, but does not explain why older
guests sometimes booted successfully or identify an RTL, CPU, Linux, FireSim,
or storage cause. No workload started, so these are failures, not DIV/REM
correctness or performance results. Exact sanitized identities and hashes are
in [`divrem-element3-n12-boot-outcome-20261206.json`](hardware_review/characterization/divrem-element3-n12-boot-outcome-20261206.json);
raw UART and manager receipts remain private.

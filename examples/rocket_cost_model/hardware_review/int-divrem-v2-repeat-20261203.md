# DIV/REM v2 repeat: pre-workload panic (2026-12-03)

## Outcome

A fresh sample-002 guest was built from the exact already-validated DIV/REM v2
bundle and run once on worker 2. Linux panicked during `S10mdev`, before the
generic-C runner launched. This attempt produced **no workload correctness
rows and no target-cycle rows**. It is a boot failure, not a DIV/REM compiler
result. Do not include it in timing summaries or use it to change coefficients.

The run was explicitly stopped after panic evidence appeared. The existing
job-bound cleanup helper verified the one matching `FireSim-f2` process, the
exact accepted driver hash, the workload ID and a kernel-panic marker; it saved
the UART before sending SIGTERM. FireSim then returned from its manager task
with code 0, but its output collection reported rsync exit 23 because the
guest never created the expected result directory. The manager return code is
not evidence of a successful guest run. No retry was made.

## Bound identities and evidence

The stage, image, bundle, kernel signature, task receipts, complete ELF map and
private evidence-manifest hash are recorded in the adjacent
[machine-readable record](characterization/int-divrem-v2-worker2-repeat-20261203.json).
The frozen bundle manifest is SHA-256
`089455fceb5c62f000c89250b286e72b784e2dba140b73d3ecadc9e15a07308f`; no ELF
was rebuilt. The workload image used the accepted bootbinary
`dbdf30cae7e8c88d3242c24a97591582686a0dbcc985b8b9cf34a72739673eb8`, and its
rootfs SHA-256 is
`18431c33638a3ea2566d6deddb3582591481cb9c2f2eb8a6c8609efc6f26e49a`.
FireMarshal's host-init ran, but the trigger-helper make reported
`Nothing to be done for all`; all four protected trigger hashes matched their
pre-build values after the run. The accepted AGFI and driver were unchanged.

UART reports `scause=2`, `sepc=0xffffffff80232224`
(`kernfs_get_inode+0xa8`), `stval=0x85260207`, and
`sstatus=0x0000000200000120` (VS Off). It happened at guest uptime 0.897294 s
in PID 80 (`mdev`) during `S10mdev`. The bound instruction bytes and prior
kernel analysis identify `0x85260207` as an RVV indexed segmented-load
encoding. With VS Off in S-mode, that instruction is illegal if fetched and
decoded at this PC. The saved `a4=0` means that if the static `blt` at `+0xa6` was the dynamic
predecessor, it was not taken and should continue at `+0xaa`, not `+0xa8`. The
dynamic predecessor is not captured, so the trap identifies a mismatch with
that conditional static path but not how the PC reached `+0xa8`. It does not
establish an RTL bug or tie the event to the DIV/REM binaries.

## Rootfs comparison

A read-only `debugfs` extraction compared canonical file manifests from the
new failed image, the previous successful worker-2 DIV/REM image, and the
previous failed worker-1 DIV/REM image. Each contained 2,141 logical entries.
Only `/root/saturn-generic-c/run.sh` and
`/root/saturn-generic-c/stage-identity.json` differed. After excluding the
generated identity line, all three `run.sh` files have SHA-256
`efd54dc1d3cd69ad98382393f0a054b500f191afcc533839c664f2d5b6cb0637`. The
bundle manifest, `inittab`, `rcS`, `S10mdev`, `S99run`, and BusyBox also match.
The full per-path manifests are private; their combined evidence file hash is
`c36e4551cb4a00f50e711522faa5c81598c456c367a0ebd22c3d9e3e34f96526`.

Thus the hashed startup and payload file contents do not explain the different
outcomes among these three images. Ext4 metadata/block layout, boot-time state,
and the physical execution sequence remain uncontrolled. Worker 2 completed
one attempt and panicked in another; worker 1 panicked in its attempt. The
outcomes vary across the three attempts, but this does not prove intrinsic
nondeterminism, a worker-only cause, or the fault trigger.

Both workers passed fresh idle postflight after cleanup. Their receipts and
the full raw UART/manager evidence remain private; no credentials or raw logs
are committed. The exact worker 1/2 postflight identities and hashes are in
the machine-readable record.

## Research consequence

Keep the prior successful sample's N=8 measurements as a separate, exploratory
result. This repeat contributes no new timing evidence and neither confirms
nor refutes those cycles. Do not continue DIV/REM hardware repetitions until a
specific boot experiment can hold the image/runtime variable fixed and
distinguish an actionable hypothesis. TraceRV's failed retired-PC transport
check remains separate and cannot currently supply the missing first-divergent
PC. Continue local compiler/CHIA work and other correctness-ready research;
do not broaden this into RTL changes or protected hardware rebuilds.

The measurement-only CHIA proposal remains **untested**, not falsified: this
attempt failed before the candidate ELFs ran. The evidence-informed manual
feedback record is
[`sample-002-evaluation.json`](characterization/int-divrem-element4-followup-20261202/sample-002-evaluation.json).
It tells the next proposer to preserve the original N=8 result, make no
coefficient update, and account for this repeated boot signature and the
unresolved startup/trace limitations.

# Guest construction comparison for pre-workload panics (2026-12-02)

Status: bounded, read-only comparison by the designated hardware agent. No
worker, task, descriptor, accepted image, or driver was modified. No retry or
RTL investigation was performed.

## Result

The failed VLS and TSVC s116 guests use the same recorded FireMarshal base
rootfs, accepted `br-base-bin`, Linux configuration, BusyBox configuration,
initramfs and Saturn AGFI as the compiler-generated generic-C guests. The
common base rootfs SHA-256 begins `593aacae`; accepted bootbinary begins
`dbdf30ca`; the base FireMarshal descriptor is the same. All records specify a
1-GiB rootfs, which is disk capacity; the inventory found no 2-GiB guest RAM
setting. These common boot artifacts do not explain the observed difference.

The generated 1-GiB rootfs hashes differ because each task overlays a different
workload payload. The VLS guest rootfs begins `10ddb2af` and panicked before
the workload-dispatch marker. Both s116 overlays also panicked before dispatch.
In contrast, the s2102 guest used the same accepted base artifacts and reached
the guest init dispatch marker; its inspected record lacks a complete
correctness/performance receipt. The generic-C stride-176 guest reached and
ran compiler-built kernels and has a capture manifest: scalar and Saturn-x1
roles returned success, while the Rocket role returned status 2. This is
partial execution evidence, not a fully successful three-role comparison.

The current VLS and s2102 stages used separate pinned FireSim roots and
stage-specific deploy makefrags; stride-176 and s116 used the shared Chipyard
FireSim root. VLS and s2102 nevertheless used the same worker, AGFI and
accepted driver and had different guest outcomes. The records show a guest
payload/rootfs or task-specific difference, but they do not isolate which
payload detail caused the panic. There is no evidence here to attribute the
panic to compiler code, RAM size, bootbinary, or the FPGA image.

## Reusable path

For future compiler-generated kernels, reuse the previously exercised generic-C
FireMarshal path: the existing `br-base.json` and accepted `br-base-bin`, the
1-GiB disk-rootfs setting, and the `sh /root/saturn-generic-c/run.sh`
entrypoint. Keep the guest overlays and entrypoint as close as practical to the
captured generic-C run that reached and executed its kernels. TSVC can be
introduced as selected compiler-generated kernels through that path instead of
requiring a full TSVC guest composition. Bind each new payload and executable
to a fresh manifest and validate the guest-dispatch marker and output capture.
This recommendation reuses an observed execution path; it does not prove that
all guest overlays will boot.

Evidence inventory (private raw manager logs remain outside Git):

- VLS failed stage: rootfs `10ddb2af…`; accepted bootbinary `dbdf30ca…`;
  UART receipt `ee265808…`; no dispatch marker or workload rows.
- TSVC s116 sample/retry: base rootfs `593aacae…`, accepted bootbinary
  `dbdf30ca…`; two distinct overlays (`1c908cb4…`, `680a172e…`); both panic
  before dispatch.
- TSVC s2102 sample 003: rootfs `76a93c3e…`, accepted bootbinary
  `dbdf30ca…`; dispatch marker present, run command returned 0; full capture
  receipt not found in the bounded review.
- Generic-C stride-176 capture: rootfs `823de701…`, accepted bootbinary
  `dbdf30ca…`; capture manifest present; scalar and Saturn-x1 status 0,
  Rocket status 2.
- Shared base artifacts across these records include initramfs
  `fd56b4cf…`, initramfs fragment `525070b9…`, Linux config `b2e153cf…`, and
  BusyBox config `15afc520…`.

The agent inspected exact private stage records and hashes but did not copy raw
UART/manager logs into this repository. Treat the panic cause as unresolved.

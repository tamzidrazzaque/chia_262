# Guest construction comparison for pre-workload panics (2026-12-02)

Status: bounded comparison by the designated hardware agent. No accepted
image, driver, trigger, or base rootfs was modified; no RTL investigation or
VLS/TSVC retry was performed. One distinct DIV/REM generic-C guest image was
constructed; FireSim infrasetup then failed before worker dispatch.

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

## Fresh DIV/REM generic-C path check

The distinct DIV/REM pilot reused the same `br-base.json`, accepted bootbinary,
1-GiB rootfs setting and generic-C `run.sh` entrypoint. Its manager-verified
five-ELF bundle passed intake; the guest image was constructed through the
guarded named-image path and passed exact overlay and accepted-bootbinary
hash verification. The host-init trigger check was a no-op, and all six
protected trigger/host-init hashes were unchanged. This confirms the existing
path can construct a new compiler-kernel guest without rebuilding the base.

The run did not reach the worker. After a stage-specific descriptor path
correction passed the exact imported adapter's resolver, guarded infrasetup
failed while loading FireSim manager configuration because
`config_build_recipes.yaml` was absent from the pinned isolated `deploy`
checkout. There was no FPGA dispatch or guest boot. Worker 1 passed read-only
postflight idle/no-reservation checks. The stage is consumed and was not
retried. This is a FireSim deploy-source completeness problem, distinct from
the earlier Linux guest panic; it neither confirms nor disproves the panic
hypothesis. A future experiment needs a hash-pinned deploy source that already
contains this config file. Do not copy an unverified file or rebuild the base
to work around it.

Sanitized private-receipt identities: plan `34291165…`, image receipt
`d34e8da4…`, final descriptor correction `6d9957c2…`, manager failure log
`1ebd66c4…`, completion `f91c1a22…`, and idle postflight `323c9f4e…`.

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

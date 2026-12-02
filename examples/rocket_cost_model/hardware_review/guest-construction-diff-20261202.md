# Guest construction comparison for pre-workload panics (2026-12-02)

Status: bounded comparison by the designated hardware agent. No accepted
image, driver, trigger, or base rootfs was modified; no RTL investigation or
VLS/TSVC retry was performed. The first DIV/REM stage hit a FireSim deploy-source
mismatch before dispatch; a later fresh generic-C stage completed both setup and
workload execution successfully.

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

The VLS attempts had two different source-root outcomes. Sample 0 installed
the descriptor under the pinned worker-2 tree, but its FireSim task used the
shared deploy checkout; that mixed-root setup failed before guest launch because
the workload-specific bootbinary path did not resolve. Sample 1 explicitly used
the pinned FireSim tree consistently, completed infrasetup, then panicked in the
guest before workload dispatch. The successful DIV/REM task instead used the
shared root consistently, with its descriptor binder resolving both rootfs and
bootbinary from that same root. Thus, the consistent-root path addresses the
sample-0 missing-bootbinary class of failure. It does not explain or fix the
sample-1 guest panic. The s2102 record used the same worker, AGFI and accepted
driver as VLS but reached its guest dispatch marker. These different outcomes
show that platform/boot artifacts alone do not explain the failures, but do not
isolate which payload or task detail caused the VLS/s116 panics. There is no
evidence here to attribute those panics to compiler code, RAM size, bootbinary,
or FPGA image.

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

## Earlier DIV/REM stage-source mismatch (failed before dispatch)

An earlier distinct DIV/REM stage reused the same base, bootbinary, rootfs size,
and generic-C entrypoint. Image construction and verification passed, but its
pinned isolated `deploy` checkout lacked `config_build_recipes.yaml`; guarded
infrasetup failed before FPGA dispatch. This was a deploy-source completeness
problem, separate from the Linux guest panic. Its stage was consumed and not
retried. Preserve its receipts: plan `34291165…`, image receipt `d34e8da4…`,
descriptor correction `6d9957c2…`, failure log `1ebd66c4…`, completion
`f91c1a22…`, and idle postflight `323c9f4e…`.

## Successful DIV/REM generic-C path validation

A later fresh stage used the shared FireSim root, the exact five-ELF
manager-verified bundle, the same generic-C `run.sh` entrypoint and accepted
base artifacts. Its stage/image IDs are `saturn-generic-c-b9264b47f13dd6f61a9f8f00`
and `b9264b47f13dd6f61a9f8f0081c377b1760c2209f135a35f5ee0c4bdc4d3cb07`;
rootfs SHA-256 is `c9336fcdaad01a0b0644898f319daf4b756b9f2320781efce3cd1d20dfb479ff`.
The descriptor explicitly points at the shared `.../sims/firesim` tree, and
its descriptor artifact-path receipt binds the accepted bootbinary and rootfs
from that same deploy/workloads root. The guarded `infrasetup` and `runworkload`
both completed successfully. All five roles passed their pre/post correctness
oracles and yielded all 40 expected timing rows per role. UART confirms the
workload collection completed and the guest shut down cleanly; read-only
postflight found worker 2 idle. This proves that the generic-C path can build
and execute these new compiler-generated kernels on the accepted platform.
It does not explain or clear the distinct VLS/s116 panic, and it does not
validate arbitrary future payloads without the same gates.

The host-init trigger check was a no-op; all six protected trigger/host-init
hashes were unchanged. Raw UART, manager logs, guest outputs and detailed
receipts remain private outside Git. The sanitized workload result and
methodological limitations are recorded in
[`int-divrem-target-feedback-20261202.md`](int-divrem-target-feedback-20261202.md).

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

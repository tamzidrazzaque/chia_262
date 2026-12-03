# TracerV retired-PC transport smoke

This is a fixed, single-ELF smoke for the **retired-PC collection path**. It
does not measure performance and does not diagnose fetch, redirect, replay,
RVC-decode, or kill behavior. The accepted TracerV bridge exports retired PCs
and cycle counters only.

## Fixed probe and build identity

`tracerv_transport_smoke_v1/trace_probe.S` is a static RV64 Linux process with
one assembly probe. The probe contains explicit 16-bit compressed instructions,
two taken compressed branches whose fallthrough PCs must not retire, and two
not-taken compressed branches whose fallthrough instructions must retire. It
returns to a labeled caller PC before printing `TRACERV_TRANSPORT_SMOKE=PASS`
and exiting. The source and linked ELF are fixed by
[`generic_c_lane_v1/tracerv-transport-smoke-v1.json`](generic_c_lane_v1/tracerv-transport-smoke-v1.json):

- Assembly SHA-256: `8a534d0bf205249354f266d0fa5c632f71f03c1645960a0c716e36932a7ae84e`
- ELF SHA-256: `63db2d1f5e6f3ee21890529911f8b9a0c6aa619fa0de87e67fec4099491e1787`
- The manifest records the linked symbols and exact 16-bit instruction bytes.
  Bundle intake verifies the binary SHA, symbol addresses, executable segment,
  RVC encodings, and local assembly source hash before staging.

Rebuild the private bundle with the matching GCC 15.1 cross compiler:

```sh
set -eu
: "${RISCV_GCC:?set RISCV_GCC to the pinned GCC 15.1 cross compiler}"
: "${OUT:?set OUT to a new private directory outside the repository}"
mkdir -p "$OUT/programs"
"$RISCV_GCC" -nostdlib -static -no-pie -march=rv64gc -mabi=lp64d \
  -Wl,-e,_start -Wl,--build-id=none \
  -o "$OUT/programs/trace_probe" \
  examples/rocket_cost_model/microbench/tracerv_transport_smoke_v1/trace_probe.S
cp examples/rocket_cost_model/microbench/generic_c_lane_v1/tracerv-transport-smoke-v1.json \
  "$OUT/manifest.json"
```

The bundle contains exactly `manifest.json` and `programs/trace_probe`. The
fixed generic-C adapter's `verify_bundle()` performs the authoritative hash,
static-ELF, source, symbol, and instruction checks.

## Stage-local TracerV settings

Only this workload ID enables TracerV. The generated stage-local
`config_runtime.yaml` binds `enable=true`, PC selector `2`, the symbol-derived
start/end addresses, output format `0`, and `+trace-test-output`. The runtime
config hash is in the stage plan/image receipt; other generic-C stages reject
this plusarg or enabled tracing. Selector 2 is a PC equality-trigger sequence.
The start trigger is the caller's `jal` at `trace_call` (0x100b0), not the
first probe instruction (0x100e4): in the reviewed bridge RTL, the trigger
state is registered and enqueue is gated by the previous state, so the `jal`
arms capture but is omitted, and the first probe instruction is captured on
the following cycle. The end trigger is the return site (0x100b4); its beat is
captured before the registered state disables. Thus the start address may be
numerically lower than the end and the return address is included. The
accepted FireMarshal topology has one core, so the expected host file is
`TRACEFILE-C0` (the first TracerV bridge ordinal). Selector `2` is PC-trigger
mode, not a core selector. The pinned binder creates one bridge per
`TracePort`; the stage receipt does not independently bind bridge ordinal C0
to a particular elaborated hart.

The register-latency interpretation was reviewed in FireSim snapshot
`b2211da3` under Chipyard `f503763b`. Its `TracerVBridge.scala` SHA-256
`302a23c5873d1f21889e799b2578c7d6285a1db510467989b8a8881c5137db70` matches
the same file in both accepted `b7927ea` manager-side pinned FireSim roots.
That establishes file-level identity for this trigger behavior, though the
full AGFI build is not independently reconstructed.

Pinned `tracerv.cc` format-0 test output consists of one ClockInfo header and
then one 128-hex-character line per 512-bit token. Each line prints the eight
64-bit words in reverse order; the collector reverses them back to cycle plus
seven valid/PC slots. The parser rejects malformed/truncated beats, backwards
cycle values, missing or duplicate expected PCs, interrupted order, and either
taken branch's forbidden fallthrough. Invalid PC slots are skipped only when
their valid bit is clear. It requires the exact expected retired-PC subsequence
through the caller return PC. The byte-level trace remains private; the result
receipt stores its hash and parsed summary.

## Collection, correctness, and limits

After a successful guarded run and idle postflight, call
`collect_tracerv_capture(stage, private_output_path)` from the generic adapter.
It verifies the exact stage/image/task receipts, acquires the existing worker
runtime lock read-only, refuses an active FireSim process, and reads only the
fixed `sim_slot_0/TRACEFILE-C0` path with a bounded size and freshness window.
The raw capture and adjacent receipt must remain outside Git. Copy the captured
text to the private guest-result collection as `trace-test-output.txt` before
calling `validate_execution`; its trace SHA must be supplied as the
`trace_capture` entry alongside the guest-result and UART hashes. No raw trace
or manager hostname belongs in repository output.

The exact workload ID is `tracerv-transport-smoke-v1`. Its reviewed stage
generated descriptor `saturn-generic-c-2b6e21c4a28fc84a30102c2d`, which was
installed as the exact stage's descriptor/README pair. The descriptor was
bound to the verified image artifacts; no wildcard or persistent manager
allowlist change was made.

## First hardware pilot (December 3, 2026)

One worker-2 run used the accepted AGFI/driver, the byte-verified accepted
base rootfs and bootbinary, and a named workload image built through the
reviewed guard. No FPGA, driver, compiler, base-image, or trigger-helper rebuild
occurred. FireMarshal setup and the guest run returned successfully; UART
reported `TRACERV_TRANSPORT_SMOKE=PASS`, then a clean power-down. The whole-boot
counter was 3,793,015,382 cycles; this is not an application timing result.
The run-ID-bound manager log and UART confirm the runtime trigger was enabled
for the expected PC range. Their hashes are preserved in the sanitized report.
In the pinned bridge source, selector `2` selects PC-trigger mode and `C0`
labels the first TracerV bridge. This is not a core selector; the stage does
not bind the bridge ordinal to an elaborated hart, although the accepted
topology is single-core.

The raw capture contains 6,144 beats (792,688 bytes), including 5,715 fully
zero-filled tail beats. Of 429 valid retired-PC records, only one expected
probe PC (`0x100ea`) appeared; the other 12 PCs in the required trigger-bounded
sequence were absent. The two forbidden taken-branch fallthrough PCs were not
observed. The strict parser therefore rejects the trace. This is a failed
transport-validation result even though the guest itself passed correctness
and shut down cleanly. The sanitized result and hash-bound stage/platform
identities are in
[`tracerv-transport-smoke-20261203.json`](../hardware_review/characterization/tracerv-transport-smoke-20261203.json).
The raw trace remains private at
`/scratch/trazzaque/Corey/research-tracerv-smoke-20261203/TRACEFILE-C0`
(SHA-256 `ad4117f8c695c1971fc005ae622d730fec8cb4dd12c66c6dedbba873e049a7b2`).

The real capture exposed two parser assumptions, now corrected locally:
FireSim's `ClockInfo::file_header()` can emit comma-joined clock-domain names,
and the stream can contain zero-filled beats after the valid queue drains. The
parser now accepts the actual header form and ignores only entirely zero beats
for cycle monotonicity. It still requires the exact PC path and fails this
capture for the missing sequence. All 32 generic-C lane tests pass with these
changes. Do not retry based only on this result. First inspect how the first
bridge ordinal is bound in the elaborated single-core design and how the
collector drains queued beats; then state one falsifiable follow-up.

## Offline check of captured kernel PCs

The accepted Rocket Sv39 path carries a 40-bit effective virtual PC. The
manager Chipyard snapshot computes `vaddrBitsExtended=40`; `CSR.scala` stores
that `io.pc` in retired `iaddr`, `TracePort` preserves its width, and
`TracerVBridge` zero-pads the value in the 64-bit trace slot. Therefore the
captured high-half values require sign extension from bit 39 before matching
64-bit Linux symbols. Using the debug ELF previously section-bound to the
accepted bootbinary (SHA-256
`101183a5d06b1768b81aa9cd288b45f120c02e5d5d0ac98893b98fff1ea49fbf`) and the
pinned RISC-V objdump (SHA-256
`5e73c29f00343ca94f5f68e7e5617946545a2dc8d4bf1d62647babb315a0f73b`), all 349
unique high-half kernel PCs match decoded instruction starts. The private
address-to-disassembly audit is
`/scratch/trazzaque/Corey/research-tracerv-smoke-20261203/kernel-pc-alignment.json`
(SHA-256 `447f549a055aa504bb0bdb351880fb79f57aaebe34ccf9bae439559359e2db16`).

This supports coherent PC values for the captured kernel records and makes
simple random word corruption less likely. It does not explain why those
kernel records appear in a PC-triggered capture or why 12 expected probe PCs
are missing. Treat stale/pre-trigger data, trigger application, and dropped
records as separate open possibilities; do not claim the narrow-read path is
the cause without a discriminating check.

The source-level collector audit gives a concrete but unproven concern. At
FireSim `b7927ea504c501194eaec3e993c415f2270170f8`, `simif_f2.cc` implements a
64-byte PCIS read as `size/4` 32-bit `fpga_pci_peek` calls, with the code
commented as replacing XDMA for the 512-bit beat. The pinned F2 SDK implements
`fpga_pci_peek` as a 32-bit dereference from mapped BAR memory. This proves the
software access width and count, but not the PCIe/AXI ARSIZE or whether each
peek dequeues a full stream token. The accepted AGFI's complete source/build
provenance and the deployed transaction behavior are not established. Do not
attribute the missing PCs to this path until a bounded bus/collector test
discriminates that hypothesis from a bridge mapping or output-drain issue.

This smoke was intended to establish that the collector preserves the known
committed-PC sequence, including 16-bit instruction address increments and
the return PC; the first target capture did not satisfy that contract. It
cannot identify the initiating cause of the prior interior-halfword panic;
the captured stream contains neither fetch PC nor instruction bits, branch
resolution, redirects, kills, or replay state. It also does not prove that a
32-bit BAR peek maps to a particular PCIS ARSIZE. Hardware dispatch requires
separate review of the exact generated stage ID, fresh preflight, image guard,
and private trace-capture path.

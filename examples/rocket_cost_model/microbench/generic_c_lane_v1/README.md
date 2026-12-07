# Generic C workload intake and evaluation lane

The fixed contracts now also include the bounded s114-shaped C probe,
`s114-bounded-cycle-v1`. It binds scalar, stock GCC, Saturn issue=3 and
issue=4 ELFs; validates the per-case full-array checksums and counter gate;
and requires role-bound UART markers for main entry, gate outcome, case start
and case completion. Those markers let us distinguish actual benchmark work
from simulator heartbeat. See [the probe description](../s114_bounded_v1/README.md)
and [the local compiler/QEMU screen](../../hardware_review/characterization/s114-bounded-local-screen-20261203.json).

This lane admits only exact static ELF files from fixed contracts: `reduction-cycle-v1` and `reduction-cycle-v2`, `memory-stride176-cycle-v1`, the single-role `memory-stride176-smoke-v1`, `direct-strided-boundary-v1`, arithmetic boundary v2, integer DIV/REM timing v1/v2 and the N12 element-cost candidate, bounded s114 C, isolated original portable-C TSVC s000, supplemental TSVC-2 s000, TSVC-RVV `s114`, `s116`, `s2102`, and `s31111` diagnostic pilots, the TraceRV retired-PC transport smoke, and the held-out direct-strided entry-cost comparison at N=24/48. The smoke contract reuses only the historical scalar stride-176 ELF to validate guest execution, target-cycle collection, and clean shutdown before comparative runs; it is not a performance comparison. The direct-strided boundary contract contains five unique binaries; its issue=1/request=1 screening profile is byte-identical to stock and is recorded as an alias rather than run twice. The reduction and stride probes bind three unique ELFs; stride's issue-only/Rocket and x2/scalar binaries are exact aliases. The TSVC `s116` and `s31111` contracts each bind five role invocations to four unique ELFs, with the intrinsic selector aliasing the Saturn ELF. Every bundle must contain only `manifest.json` and its manifest-listed program files; every ELF is SHA-256 checked before staging.

The fixed `integer-divrem-element3-n12-v1` contract binds only the exact N=12
parent and CHIA element-cost=3 timed ELFs. The sibling
`integer-divrem-element4-n12-v1` contract binds parent and element-cost=4 ELFs
for the same four kernels. Both use the DIV/REM v2 correctness, ordered-cycle,
result-readback and counter-scale protocol, with sample 1 parent-first and
sample 2 candidate-first. A failed target scale gate is retained as
correctness-only with zero timing rows. QEMU passes the functional oracles but
fails the target-cycle scale gate, as expected; its counter values are not
performance evidence. Element-cost=4 was previously evaluated on N=8, so the
N=12 experiment extends an existing coefficient to new compiler-generated
loop shapes; it is not a new coefficient proposal, held-out result, or
coefficient promotion.

The `integer-divrem-cost-sensitivity-n64-v1` fixed contract adds one N=64
mode-crosswalk using five unique binaries: Rocket scalar, Saturn scalar,
Saturn parent, element-cost=3, and element-cost=4. Rocket-tune vector equals
the Saturn-parent ELF byte-for-byte in this patched GCC build, so it is
recorded as an alias and not run twice; it is not an independent upstream GCC
build. The two input modes have matched N=64 full-array checksums across roles.
All five ELFs pass QEMU correctness, but all fail the global QEMU counter-work
scale gate and emit no timing rows. This v2 wrapper has per-kernel fence and
result-readback boundaries but only a whole-process scale gate; target timing
would remain exploratory pending per-kernel scaling and repeat validation.

The fixed `tsvc-original-s000-v1`, `tsvc-original-s111-v1`, and
`tsvc-original-s112-v1` diagnostics
extract one original portable-C TSVC kernel at a time from the archived 2013
`TSVC.tar.gz`; they contain no TSVC-RVV intrinsics or runtime selector. Each
compares a genuinely scalar-only ELF with GCC auto-vectorization. When
Saturn-tuned output is byte-identical to stock, it is recorded as an alias and
not executed twice. Archive, extracted function, sources, build, ELF and QEMU
identities are hash-bound in each fixed manifest. QEMU is only a
correctness/codegen check. These bounded extractions are not standardized
full-suite results and do not by themselves explain TSVC-RVV failures.

The `tsvc-original-s2102-store-split-v1` contract is a separate matched
parent/store-request-zero experiment using the isolated portable s2102 source.
It binds the current compiler build, the new store-only cost parameter patch,
both profile files and both exact ELFs. The parent uses the new parameter's
default value of 1; its ELF was byte-identical to the previous compiler build
under the same inputs. Store-request=0 changes the GCC trace from body cost 9
at VF 8 (rejected) to 1 (selected) and emits `vsse32.v` for the 1024-byte
stride. Both roles pass the full-array QEMU oracle. QEMU cycles are discarded;
the two-role target pilot remains exploratory until repeated and scale-checked.

`tsvc-original-s2102-store-split-reverse-v1` is a fresh independent-boot
repeat contract for that exact ELF pair. It changes only manifest identity and
role execution order (store-request0, then parent) so the earlier parent-first
order can be checked for order sensitivity. It does not add a counter scaling
gate; cycle output remains exploratory until scaling and completion are
validated. Do not reuse a stage from either order.

The fixed single-role `tracerv-transport-smoke-v1` contract checks a known retired-PC path through explicit compressed instructions, taken/not-taken branches and a return PC. It alone enables the stage-local TracerV test-output plusarg. Its raw trace is captured under the existing worker lease, hash-bound, and validated against fixed beat framing and ELF-derived symbol/opcode evidence. It is a collector transport check, not performance data or fetch/redirect diagnosis. See [`TRACERV_TRANSPORT_SMOKE.md`](../TRACERV_TRANSPORT_SMOKE.md).

The `direct-strided-boundary-v1` contract is a short C comparison of 1024-byte direct stores and 176-byte load/add/store operations at N=8/16/32. It exists to create distinct GCC vectorization decisions while retaining a small, correctness-checkable batch. Local QEMU validation passed at VLEN=128 and VLEN=256; QEMU cycles are ignored. A sanitized codegen record is in [`direct-strided-boundary-v1-local-codegen-20261203.json`](../../hardware_review/characterization/direct-strided-boundary-v1-local-codegen-20261203.json). Its first FireSim pilot completed correctly on worker1 with all five unique ELF roles and 30 rows per role; worker2 panicked before guest-runner entry and yielded no workload data. The result is one valid hot-cache boot with uncertified `rdcycle` semantics, not a performance claim. See [`direct-strided-boundary-v1-hardware-results-20261203.json`](../../hardware_review/characterization/direct-strided-boundary-v1-hardware-results-20261203.json).

The `direct-strided-entry-holdout-v1` contract isolates the entry-cost=8 boundary on two previously unused trip counts (N=24/48), with 1024-byte direct stores and 176-byte load/add/store operations. Parent, stock, entry=2, and entry=4 were byte-identical in the local screen; the bundle therefore contains only scalar, parent, and entry=8. Entry=8 changes the N=24 loop from vector strided load/add/store to scalar load/add/store, while N=48 remains vectorized. All four kernels pass QEMU at VLEN=128/256. QEMU cycles are ignored; hardware timing and target-cycle semantics remain pending. See [`direct-strided-entry-holdout-v1-local-screen-20261204.json`](../../hardware_review/characterization/direct-strided-entry-holdout-v1-local-screen-20261204.json).

The new `direct-strided-entry16-eval-v1` contract tests the entry=8→16 coefficient boundary on N=24/32/48. It retains Saturn-parent entry=0 and entry=8 roles, and includes 1024-byte direct-store controls plus 176-byte load/add/store kernels. All six kernels pass the full touched/untouched output oracle under QEMU at VLEN=128 and VLEN=256 for all three ELFs. QEMU `rdcycle` fails the pre-timing 1×/2×/4× scale gate in every role/configuration, so the parser preserves correctness and suppresses timing rows; QEMU cycle values are not performance evidence. The fixed contract and local-only result are `direct-strided-entry16-eval-v1.json` and [`direct-strided-entry16-eval-v1-local-validation-20261204.json`](../../hardware_review/characterization/direct-strided-entry16-eval-v1-local-validation-20261204.json). This is a coefficient-sensitivity candidate, not yet admitted or run on FireSim.

`adapter.py` provides offline bundle validation, stage generation, stage integrity verification, image admission (`verify_image` checks every overlay byte plus the accepted bootbinary), and result validation. Its generic native guard validates this lane’s plan/image/preflight and holds the accepted worker lease; it does not call the SPEC-only stage verifier. `stage()` writes a private FireMarshal workload/config descriptor and a guarded native manager adapter. It does **not** invoke FireMarshal, create an image, dispatch a worker task, or change manager/worker state. Output must be outside the source checkout. The accepted native adapter is hash-checked, then its copied FireSim root is rebound to the platform lock's pinned `chipyard_root/sims/firesim`. The binder accepts the prior `FIRESIM_DIR`/`DEPLOY_DIR` constant layout and the manager-verified `root = Path(.../sims/firesim/deploy)` layout; the production platform verifier still requires the exact accepted source-adapter hash. An unknown layout fails before stage creation. The generated wrapper and root are hash-bound in the stage plan; the accepted source adapter itself is unchanged. Local tests cover both layouts. The generic-C lane has passed manager preflight and completed guarded hardware execution for the single-role smoke and DIV/REM v2 pilot. That does not validate every fixed manifest: each new workload still requires its own current intake, fresh preflight, image verification, and guarded execution result.

For the fixed original portable TSVC contracts already admitted by this lane, and
the fixed `direct-strided-shorttrip-request-v1` comparison,
`stage(...,
image_build_mode="locked-rootfs-overlay-v1")` selects
`locked_rootfs_image.py`. It lets FireMarshal's `ConfigManager` resolve the
normal `br-base` configuration and distro run-script builder, then removes
inherited host-init, kernel, firmware, and base trigger-file inputs. The
platform-locked `br-base.img` is bound as the leaf's input-only base, while its
new image and mount directory are directed into the private stage. Before
invoking FireMarshal's existing `makeImage` action, it requires the workload
image task to have no task dependencies, an exact overlay file-scan dependency,
and no protected base-image target. The builder hashes the accepted rootfs
before and after the copy/overlay, then verifies the output image and
bootbinary. The build mode and builder-source hash are bound into the stage
identity. This avoids the normal inherited `br-base` task when FireMarshal's
historical dependency database marks the accepted base image stale. The mode
is admitted through an exact workload-ID allowlist and remains unavailable to
other workloads. The generated action graph must still be reviewed before
use.

After the canonical package has been copied to the manager's isolated reviewed
package root and the pinned FireSim manager environment is sourced, invoke the
fixed builder as:

```sh
# First inspect the exact FireMarshal action graph without running it.
PYTHONPATH=/path/to/reviewed/package-root python3 -m \
  examples.rocket_cost_model.microbench.generic_c_lane_v1.locked_rootfs_image \
  --stage /path/to/fresh/private-stage --plan-only

# Only after reviewing that receipt, construct the workload-only image.
PYTHONPATH=/path/to/reviewed/package-root python3 -m \
  examples.rocket_cost_model.microbench.generic_c_lane_v1.locked_rootfs_image \
  --stage /path/to/fresh/private-stage
```

The plan-only receipt must name exactly one output target, FireMarshal
`makeImage`, no task dependencies, and the accepted rootfs as an input-only
file. It performs no build action. The second invocation writes only the fresh
stage's workload image and `image-receipt.json`; a missing or changed base
hash, unexpected FireMarshal target/dependency, or existing output fails
before any image mutation.

After FireMarshal constructs a workload image and `verify_image()` admits its
rootfs/bootbinary, call `bind_installed_generic_descriptor(stage_dir)` before
preflight. It computes the two common artifact paths relative to the exact
workload-directory base used by `generic_guard`, verifies both file hashes,
changes only those descriptor fields, and writes a stage-local receipt binding
the prior/final descriptor hashes to the plan and image receipt. Do not hand
edit a fixed count of `../` components; the original and pinned manager roots
can differ in directory depth.

## Fixed admission and measurement contract

- Workloads: fixed reduction, memory, arithmetic, DIV/REM, TSVC, TraceRV, `direct-strided-boundary-v1`, and `direct-strided-entry-holdout-v1` contracts listed in `MANIFEST_PATHS`.
- Variants: exact scalar, Rocket-tuned RVV, and Saturn-tuned RVV ELF hashes in `reduction-cycle-v1.json`.
- Target: accepted AGFI/driver, RV64GCV, VLEN 256, DLEN 128.
- Protocol: 2,048 calls per sample, seven trials per kernel and binary.
- Correctness: exact fixed stdout checksum/header and all 14 CSV rows per binary; cycle arithmetic, row order, repetition count and per-call values are checked.
- Clean completion: per-variant status, collection/job status, one FireMarshal successful-completion UART line, and idle postflight are required.
- `rdcycle` hardware semantics are not yet independently certified. Raw cycle records are preliminary observations only; adjusted cycles remain diagnostic and the result validator explicitly disallows a performance claim. The stride-176 protocol validates five compile-time trip counts (1/2/4/8/16), seven alternating-order trials each, 4,096 calls per sample, the exact pass banner and all 35 CSV rows. The direct-strided boundary batch measures six kernels at N=8/16/32, 256 calls and five alternating raw/control trials per kernel and ELF. It contains five unique ELFs because issue1 is byte-identical to stock. Raw cycles are primary; control subtraction is diagnostic only. The contract does not certify target `rdcycle` semantics or represent cold/large-memory performance.
- DIV/REM v1 is historical and retains its original `fence rw,rw` timing wrapper; do not treat it as the final counter-boundary validation. DIV/REM v2 adds CSR/memory-ordered fences, an observable result-stream readback before the stop timestamp, and a separate known-work scaling check. Its contract compares the five roles (Rocket scalar, same-target scalar, neutral parent, element3, element4) at N=8 and N=256, each with small and full-width unsigned inputs. The N=256 binary uses a shorter fixed batch to bound run time. Its target counter-scaling receipt must pass before cycles are interpreted; QEMU counter output is ignored as performance evidence.
- DIV/REM v2 records each fixed role independently. A correctness-passing role whose target counter gate fails is retained with zero timing rows; other roles with passing gates can still form a matched subgroup if their row schedules and oracle checksums match. Group metadata identifies complete, partial, or unusable trip-count comparisons. Do not use the failed role's timing or imply the whole five-role matrix completed.
- TSVC invokes fixed selectors/seed in fresh processes. The `s116` pilot validates a positive cycle row plus a full-array hash per role. The `s2102` pilot checks its full-matrix sum and hash. The `s31111` reduction diagnostic requires one positive timing row and exactly two matching post-benchmark oracle records per role, covering the PREFAULT warm-up and measured invocation. QEMU correctness is functional evidence only; its emulated cycles are not performance data.
- Guest UART includes exact runner-entry, RVV-probe-pass, role-entry (bound to the staged ELF hash), role-exit/status, and collection markers. Runner-entry is emitted as the first shell action, before guest filesystem setup. This distinguishes command entry from S99run's FireMarshal-launch line and makes a setup stall observable. A role-entry without role-exit means only that the ELF started; it does not establish internal progress or completion.
- For diagnosis only, `stage(..., progress_interval_seconds=N)` accepts 1–600 **simulated guest seconds** and adds periodic `/proc/<pid>/stat` user/system CPU-tick samples while the exact role ELF runs. The monitor is a second guest process and perturbs scheduling, so such stages are marked `progress-diagnostic` and are never performance candidates. Diagnostic UART also emits `SATURN_ROLE_EXEC_OK` only after `/proc/<pid>/exe` resolves to the exact copied ELF; this confirms successful exec, not `main` entry or benchmark-loop progress. `/proc` samples show process CPU time, not completed loop iterations or correctness. Simulated guest sleeps can take much longer in host wall time under FireSim: a recent run reached guest uptime 0.917 s over 156.5 s of manager-task time, a coarse ~170:1 ratio that is not a calibrated rate. The previous 60-sample interval could therefore exceed a 900-second host watchdog. Use interval 1 for bounded diagnostics and add workload-specific phase/work-unit markers inside a diagnostic-only ELF when actual kernel progress must be established. The default `0` mode emits no monitoring process and remains the only mode suitable for performance evaluation.
- FireSim source-status validation permits the 234 exact manager-observed SPEC IDs pinned in [`spec_workload_allowlist.json`](../../saturn_spec/spec_workload_allowlist.json), the exact retained generic descriptors recorded in `RETAINED_CONSUMED_GENERIC_STAGE_IDS` (source-status verification only), and exact IDs passed for a current stage. Only each descriptor JSON and its `README` are admitted; no new ID or other file in a workload tree is accepted implicitly.

The manager must retain raw task receipts, UART, and guest output privately outside Git. Only sanitized summaries and code belong in the repository. Review the generated plan and fresh read-only preflight immediately before any later dispatch; this implementation intentionally contains no dispatch command. Do not run a generic C task through the SPEC adapter.

## Offline tests

From the repository root:

```sh
python3 -m unittest discover -s examples/rocket_cost_model/microbench/generic_c_lane_v1/tests -v
```

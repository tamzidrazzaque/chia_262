# Generic C reduction-cycle intake v1

This lane admits only exact static ELF files from fixed contracts: `reduction-cycle-v1` and `reduction-cycle-v2`, `memory-stride176-cycle-v1`, the single-role `memory-stride176-smoke-v1`, arithmetic boundary v2, integer DIV/REM timing v1 and v2, TSVC-RVV `s116`, `s2102`, and `s31111` diagnostic pilots, and the TraceRV retired-PC transport smoke. The smoke contract reuses only the historical scalar stride-176 ELF to validate guest execution, target-cycle collection, and clean shutdown before comparative runs; it is not a performance comparison. The reduction and stride probes bind three unique ELFs; stride's issue-only/Rocket and x2/scalar binaries are exact aliases. The TSVC `s116` and `s31111` contracts each bind five role invocations to four unique ELFs, with the intrinsic selector aliasing the Saturn ELF. Every bundle must contain only `manifest.json` and its manifest-listed program files; every ELF is SHA-256 checked before staging.

The fixed single-role `tracerv-transport-smoke-v1` contract checks a known retired-PC path through explicit compressed instructions, taken/not-taken branches and a return PC. It alone enables the stage-local TracerV test-output plusarg. Its raw trace is captured under the existing worker lease, hash-bound, and validated against fixed beat framing and ELF-derived symbol/opcode evidence. It is a collector transport check, not performance data or fetch/redirect diagnosis. See [`TRACERV_TRANSPORT_SMOKE.md`](../TRACERV_TRANSPORT_SMOKE.md).

`adapter.py` provides offline bundle validation, stage generation, stage integrity verification, image admission (`verify_image` checks every overlay byte plus the accepted bootbinary), and result validation. Its generic native guard validates this lane’s plan/image/preflight and holds the accepted worker lease; it does not call the SPEC-only stage verifier. `stage()` writes a private FireMarshal workload/config descriptor and a guarded native manager adapter. It does **not** invoke FireMarshal, create an image, dispatch a worker task, or change manager/worker state. Output must be outside the source checkout. The accepted native adapter is hash-checked, then its copied FireSim root is rebound to the platform lock's pinned `chipyard_root/sims/firesim`. The binder accepts the prior `FIRESIM_DIR`/`DEPLOY_DIR` constant layout and the manager-verified `root = Path(.../sims/firesim/deploy)` layout; the production platform verifier still requires the exact accepted source-adapter hash. An unknown layout fails before stage creation. The generated wrapper and root are hash-bound in the stage plan; the accepted source adapter itself is unchanged. Local tests cover both layouts. The generic-C lane has passed manager preflight and completed guarded hardware execution for the single-role smoke and DIV/REM v2 pilot. That does not validate every fixed manifest: each new workload still requires its own current intake, fresh preflight, image verification, and guarded execution result.

After FireMarshal constructs a workload image and `verify_image()` admits its
rootfs/bootbinary, call `bind_installed_generic_descriptor(stage_dir)` before
preflight. It computes the two common artifact paths relative to the exact
workload-directory base used by `generic_guard`, verifies both file hashes,
changes only those descriptor fields, and writes a stage-local receipt binding
the prior/final descriptor hashes to the plan and image receipt. Do not hand
edit a fixed count of `../` components; the original and pinned manager roots
can differ in directory depth.

## Fixed admission and measurement contract

- Workloads: `reduction-cycle-v1`; kernels `reduce_sum` and `scalar_transfer_sum`; `memory-stride176-cycle-v1`; and the selected TSVC `s116` pilot.
- Variants: exact scalar, Rocket-tuned RVV, and Saturn-tuned RVV ELF hashes in `reduction-cycle-v1.json`.
- Target: accepted AGFI/driver, RV64GCV, VLEN 256, DLEN 128.
- Protocol: 2,048 calls per sample, seven trials per kernel and binary.
- Correctness: exact fixed stdout checksum/header and all 14 CSV rows per binary; cycle arithmetic, row order, repetition count and per-call values are checked.
- Clean completion: per-variant status, collection/job status, one FireMarshal successful-completion UART line, and idle postflight are required.
- `rdcycle` hardware semantics are not yet independently certified. Raw cycle records are preliminary observations only; adjusted cycles remain diagnostic and the result validator explicitly disallows a performance claim. The stride-176 protocol validates five compile-time trip counts (1/2/4/8/16), seven alternating-order trials each, 4,096 calls per sample, the exact pass banner and all 35 CSV rows.
- DIV/REM v1 is historical and retains its original `fence rw,rw` timing wrapper; do not treat it as the final counter-boundary validation. DIV/REM v2 adds CSR/memory-ordered fences, an observable result-stream readback before the stop timestamp, and a separate known-work scaling check. Its contract compares the five roles (Rocket scalar, same-target scalar, neutral parent, element3, element4) at N=8 and N=256, each with small and full-width unsigned inputs. The N=256 binary uses a shorter fixed batch to bound run time. Its target counter-scaling receipt must pass before cycles are interpreted; QEMU counter output is ignored as performance evidence.
- DIV/REM v2 records each fixed role independently. A correctness-passing role whose target counter gate fails is retained with zero timing rows; other roles with passing gates can still form a matched subgroup if their row schedules and oracle checksums match. Group metadata identifies complete, partial, or unusable trip-count comparisons. Do not use the failed role's timing or imply the whole five-role matrix completed.
- TSVC invokes fixed selectors/seed in fresh processes. The `s116` pilot validates a positive cycle row plus a full-array hash per role. The `s2102` pilot checks its full-matrix sum and hash. The `s31111` reduction diagnostic requires one positive timing row and exactly two matching post-benchmark oracle records per role, covering the PREFAULT warm-up and measured invocation. QEMU correctness is functional evidence only; its emulated cycles are not performance data.
- Guest UART includes exact runner-entry, RVV-probe-pass, role-entry (bound to the staged ELF hash), role-exit/status, and collection markers. These distinguish guest workload execution from a FireSim heartbeat. A role-entry without role-exit means only that the ELF started; it does not establish internal progress or completion.
- For diagnosis only, `stage(..., progress_interval_seconds=60)` adds periodic `/proc/<pid>/stat` user/system CPU-tick samples while the exact role ELF runs. The monitor is a second guest process and perturbs scheduling, so such stages are marked `progress-diagnostic` and are never performance candidates. `/proc` samples show process CPU time, not completed loop iterations or benchmark correctness; the validator reports whether ticks were observed and whether they increased between samples. The default `0` mode emits only entry/exit markers and does not add a monitoring process.
- FireSim source-status validation permits the 234 exact manager-observed SPEC IDs pinned in [`spec_workload_allowlist.json`](../../saturn_spec/spec_workload_allowlist.json), the exact retained generic descriptors recorded in `RETAINED_CONSUMED_GENERIC_STAGE_IDS` (source-status verification only), and exact IDs passed for a current stage. Only each descriptor JSON and its `README` are admitted; no new ID or other file in a workload tree is accepted implicitly.

The manager must retain raw task receipts, UART, and guest output privately outside Git. Only sanitized summaries and code belong in the repository. Review the generated plan and fresh read-only preflight immediately before any later dispatch; this implementation intentionally contains no dispatch command. Do not run a generic C task through the SPEC adapter.

## Offline tests

From the repository root:

```sh
python3 -m unittest discover -s examples/rocket_cost_model/microbench/generic_c_lane_v1/tests -v
```

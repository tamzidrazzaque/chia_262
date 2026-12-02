# Generic C reduction-cycle intake v1

This lane admits only exact static ELF files from fixed contracts: `reduction-cycle-v1`, `memory-stride176-cycle-v1`, and the TSVC-RVV `tsvc-s116-cycle-v1` pilot. The reduction and stride probes bind three unique ELFs; stride's issue-only/Rocket and x2/scalar binaries are exact aliases. TSVC binds five role invocations to four unique ELFs, with its intrinsic selector aliasing the Saturn ELF. Every bundle must contain only `manifest.json` and its manifest-listed program files; every ELF is SHA-256 checked before staging.

`adapter.py` provides offline bundle validation, stage generation, stage integrity verification, image admission (`verify_image` checks every overlay byte plus the accepted bootbinary), and result validation. Its generic native guard validates this lane’s plan/image/preflight and holds the accepted worker lease; it does not call the SPEC-only stage verifier. `stage()` writes a private FireMarshal workload/config descriptor and a guarded native manager adapter. It does **not** invoke FireMarshal, create an image, dispatch a worker task, or change manager/worker state. Output must be outside the source checkout. The existing accepted Saturn platform lock and native manager adapter are reused.

## Fixed admission and measurement contract

- Workloads: `reduction-cycle-v1`; kernels `reduce_sum` and `scalar_transfer_sum`; `memory-stride176-cycle-v1`; and the selected TSVC `s116` pilot.
- Variants: exact scalar, Rocket-tuned RVV, and Saturn-tuned RVV ELF hashes in `reduction-cycle-v1.json`.
- Target: accepted AGFI/driver, RV64GCV, VLEN 256, DLEN 128.
- Protocol: 2,048 calls per sample, seven trials per kernel and binary.
- Correctness: exact fixed stdout checksum/header and all 14 CSV rows per binary; cycle arithmetic, row order, repetition count and per-call values are checked.
- Clean completion: per-variant status, collection/job status, one FireMarshal successful-completion UART line, and idle postflight are required.
- `rdcycle` hardware semantics are not yet independently certified. Raw cycle records are preliminary observations only; adjusted cycles remain diagnostic and the result validator explicitly disallows a performance claim. The stride-176 protocol validates five compile-time trip counts (1/2/4/8/16), seven alternating-order trials each, 4,096 calls per sample, the exact pass banner and all 35 CSV rows.
- TSVC invokes fixed selectors/seed in fresh processes and validates one positive cycle row plus a full-array hash for each role; all five hashes must match. This pilot is not runtime-verified and is not yet stage-admitted.
- FireSim source-status validation permits the 234 exact manager-observed SPEC IDs pinned in [`spec_workload_allowlist.json`](../../saturn_spec/spec_workload_allowlist.json), the exact retained generic descriptor `saturn-generic-c-cb34220b7c28cc2da0fd893c`, and exact IDs passed for a current stage. Only each descriptor JSON and its `README` are admitted; no new ID or other file in a workload tree is accepted implicitly.

The manager must retain raw task receipts, UART, and guest output privately outside Git. Only sanitized summaries and code belong in the repository. Review the generated plan and fresh read-only preflight immediately before any later dispatch; this implementation intentionally contains no dispatch command. Do not run a generic C task through the SPEC adapter.

## Offline tests

From the repository root:

```sh
python3 -m unittest discover -s examples/rocket_cost_model/microbench/generic_c_lane_v1/tests -v
```

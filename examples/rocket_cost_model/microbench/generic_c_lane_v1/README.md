# Generic C reduction-cycle intake v1

This lane admits only the exact static ELF files in one of two fixed contracts: `reduction-cycle-v1` or `memory-stride176-cycle-v1`. The reduction probe binds three ELFs; the stride-176 screen binds scalar, Rocket, and Saturn x1 ELFs. Identical issue-only/Rocket and x2/scalar binaries are recorded as aliases and are not redundantly admitted. It is separate from the SPEC intake and does not modify SPEC admission rules. Each bundle must contain only `manifest.json` and its three manifest-listed programs; every ELF is SHA-256 checked before staging.

`adapter.py` provides offline bundle validation, stage generation, stage integrity verification, image admission (`verify_image` checks every overlay byte plus the accepted bootbinary), and result validation. Its generic native guard validates this lane’s plan/image/preflight and holds the accepted worker lease; it does not call the SPEC-only stage verifier. `stage()` writes a private FireMarshal workload/config descriptor and a guarded native manager adapter. It does **not** invoke FireMarshal, create an image, dispatch a worker task, or change manager/worker state. Output must be outside the source checkout. The existing accepted Saturn platform lock and native manager adapter are reused.

## Fixed admission and measurement contract

- Workload: `reduction-cycle-v1`; kernels `reduce_sum` and `scalar_transfer_sum`.
- Variants: exact scalar, Rocket-tuned RVV, and Saturn-tuned RVV ELF hashes in `reduction-cycle-v1.json`.
- Target: accepted AGFI/driver, RV64GCV, VLEN 256, DLEN 128.
- Protocol: 2,048 calls per sample, seven trials per kernel and binary.
- Correctness: exact fixed stdout checksum/header and all 14 CSV rows per binary; cycle arithmetic, row order, repetition count and per-call values are checked.
- Clean completion: per-variant status, collection/job status, one FireMarshal successful-completion UART line, and idle postflight are required.
- `rdcycle` hardware semantics are not yet independently certified. Raw cycle records are preliminary observations only; adjusted cycles remain diagnostic and the result validator explicitly disallows a performance claim. The stride-176 protocol validates five compile-time trip counts (1/2/4/8/16), seven alternating-order trials each, 4,096 calls per sample, the exact pass banner and all 35 CSV rows.

The manager must retain raw task receipts, UART, and guest output privately outside Git. Only sanitized summaries and code belong in the repository. Review the generated plan and fresh read-only preflight immediately before any later dispatch; this implementation intentionally contains no dispatch command. Do not run a generic C task through the SPEC adapter.

## Offline tests

From the repository root:

```sh
python3 -m unittest discover -s examples/rocket_cost_model/microbench/generic_c_lane_v1/tests -v
```

# Direct-strided request-cost N=24 pilot, sample 001

This is an independent-worker, reversed-role-order repeat of sample 000 using the same manifest and byte-identical ELFs. All three roles passed full-array correctness, the guest shut down cleanly, and postflight found worker1 idle. It still does **not** provide an admitted parent-versus-request2 timing comparison.

The image ID is `5721604f4b4c86fe9645c0dead5ed931c73a92504d9832a6405b653fbcfe0810`; the plan SHA-256 is `bd9784cd970045951f7d5880d2751e294bb838cdd172889aca84051828cb4b74`. The manifest SHA and parent/request2/scalar ELF hashes are identical to sample 000. The target reported `4,189,958,852` whole-boot cycles; this is boot context, not a workload timing.

## Scale-gate outcome

| Role | Failed scale case | 2x ratio | 4x ratio | Timing rows |
|---|---|---:|---:|---:|
| Parent/request=1 | stride64-one-N24 | 1.5084 | 2.9906 | 0 |
| Request=2 | stride512-two-N24 | 1.9162 | 4.9298 | 0 |
| Scalar | none | all pass | all pass | 20 |

The parent repeats the same `stride64-one` failure observed on worker2 in sample 000 (1.4614/2.9021). This makes a systematic interaction with the current scale protocol more plausible than a one-off boot disturbance, but does not identify the cause. Request=2's worker1 failure is different: its 4x count is 239,544 cycles versus 93,112 at 2x, above the fixed maximum ratio 4.8. Preserve this as a scale failure/outlier; do not discard or reinterpret it. Since a role-wide gate suppresses every timing row when any kernel fails, neither sample gives matched parent/request2 rows.

The scalar role's scale checks passed and its exploratory rows are retained in the JSON record. They cannot establish candidate performance. `rdcycle` semantics and independent repeated timing remain unverified, and no performance claim is allowed.

## Validation correction

The first offline `validate_execution` attempt rejected this UART because the validator checked role-entry markers in manifest order even though sample 001 intentionally ran `scalar, request2, parent`. The role order was already fixed in the manifest and used by the guest runner. The validator now applies that exact sample-specific order and rejects a mismatched order; a focused regression test covers both the admitted reversed order and the wrong order. The execution then validated as `correct-clean-shutdown`. The malformed preflight JSON from a pre-dispatch receipt-writing attempt is retained in the private archive; it caused no task start and no worker mutation.

## Next measurement change

Do not widen scale thresholds. Change a future contract to warm each kernel, repeat the 64/128/256 scale measurements, and admit rows independently per kernel. Report every failed scale attempt and preserve exact role order. This is needed before another N=24 timing attempt; continue other cost-model work meanwhile.

Machine-readable per-role raw gate values and scalar timing rows are in [`direct-strided-request-n24-sample001-20261206.json`](direct-strided-request-n24-sample001-20261206.json). Raw task receipts, UART, variant outputs, and manager log remain private in a verified scratch archive with SHA-256 `682deac76919396f9737476a797de97f33a89cba56838e9f0a441d91516d1489`.

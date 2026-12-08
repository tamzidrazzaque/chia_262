# Poster evaluation status

Updated 2026-12-08. This is a status snapshot, not a claim that the final
stock-versus-CHIA evaluation is complete.

## Collected stock versus Integrated V2 batch

The best current broad comparison is the two-worker
[`comprehensive-v2-mixed-cycle-v1` sanitized summary](characterization/poster-stock-integrated-v2-exploratory-summary-20261208.json),
which binds the private full result JSON by SHA-256.
Each role passed the full-array correctness checks and the global 1x/2x/4x
counter-scale gate. The run used balanced role order across workers, five
trials per kernel except one TSVC s112 trial, and target `rdcycle`.
Independent counter semantics and vector-completion certification remain
unresolved, so all timings below are exploratory.

| Kernel | Worker | Stock raw median cycles | Integrated V2 raw median cycles | Stock/V2 |
|---|---:|---:|---:|---:|
| Contiguous add/store N32 | 1 | 1653 | 1614 | 1.0242x |
| Contiguous add/store N32 | 2 | 1623 | 1638 | 0.9908x |
| Direct-strided store stride 176 N24 | 1 | 5139 | 5118 | 1.0041x |
| Direct-strided store stride 176 N24 | 2 | 5141 | 5128 | 1.0025x |
| FP32 division N257 | 1 | 237007 | 236984 | 1.0001x |
| FP32 division N257 | 2 | 237006 | 236978 | 1.0001x |
| FP32 reduction N64 | 1 | 2872 | 2860 | 1.0042x |
| FP32 reduction N64 | 2 | 2855 | 2844 | 1.0039x |
| Indexed gather/add N64 | 1 | 20231 | 20183 | 1.0024x |
| Indexed gather/add N64 | 2 | 20192 | 20204 | 0.9994x |
| Original portable TSVC s112 | 1 | 3994706 | 3973949 | 1.0052x |
| Original portable TSVC s112 | 2 | 3973599 | 3973605 | 1.0000x |

The per-worker exploratory geometric means are 1.0067x and 0.9995x. A
descriptive geometric mean across the two worker-level means is 1.0031x; it is
**not a certified performance result**. There are no defensible counts of
improved, unchanged, or regressed model decisions from this table: disassembly
shows that the tested primary-V2 and stock kernel bodies are identical in all
six kernels. Treat their small cycle deltas as run variation/layout effects,
not a cost-model gain. V2 generated no distinct code in this fixed batch. The
exploratory category geometric means (worker1 / worker2) are memory 1.0102x /
0.9976x, FP division 1.0001x / 1.0001x, reduction 1.0042x / 1.0039x, and TSVC
s112 1.0052x / 1.0000x. Each category contains only one to three kernels, and
none should be shown as a validated benefit.

For the primary roles, external stock GCC is SHA-256
`e46d71073c10417353a0718bff6bfadb818757b887da2622d353926a26700b0c`; V2
`xgcc`/`cc1` are `c2dbafb98defa206b34a1d6dff9745f4f230bb47e8acdb338e716dd83dc3caa4`
and `db59dbb6b8d984e0c6d23db43fc99a0468ddb9e7ea1cbd4a0f34566a2c09e0b6`.
The full manifest binds target, flags, compiler roles, ELF hashes, source,
correctness oracle, and measurement contract.

## Other roles and candidate outcomes

The same batch contains Saturn-parent-settings and Integrated-V1-settings
replayed on the V2 compiler, an all-mechanisms diagnostic profile, contiguous
store-extra-beat=4, and FP-DIV-element=8. The replay roles are not the exact
historical compiler builds. The diagnostic profile is not the conservative
primary model.

- Store-extra-beat=4 changes the contiguous N32 code to a narrower mode with
  roughly twice as many vector memory/arithmetic instructions. It is about
  2.1x slower on both workers; reject it for the primary profile.
- FP-DIV-element=8 scalarizes FP32 division N257 and is about 1.27x slower;
  reject it for the primary profile.
- The remaining selected kernels are useful unchanged controls. No improvement
  from the full V2 primary profile over stock has been established here.

## Four-way N12 DIV/REM comparison: excluded

The fixed contract includes exact external stock GCC, historical numerical-only
28-parameter, Saturn parent, and Integrated V2 ELFs. Their SHA-256 values and
compiler identities are preserved in the
[`N12 failed-collection summary`](characterization/poster-n12-divrem-four-way-failed-collection-20261208.json),
which binds the fixed contract and local compiler screen by hash.
All four full-array QEMU correctness oracles pass; QEMU timing is suppressed.

Worker1's target guest entered and completed all four roles with status 0, but
Linux hit an ext4 writeback Oops during shutdown and FireMarshal result rsync
returned 23. No timing CSV was collected. Worker2 crossed the worker free-space
safety floor during infrasetup and was stopped before workload dispatch. Thus
this experiment contributes no target cycles, no stock-versus-numerical
comparison, and no DIV/REM promotion evidence. Preserve the run as a failed
collection and capacity failure, not as a performance regression or success.

## Final comparison coverage and next steps

| Required comparison | Current status |
|---|---|
| External stock GCC vs Integrated V2 on broad mixed batch | Six kernels collected; correctness and broad scale gates pass; kernel code identical; timing exploratory only |
| External stock vs original numerical-only CHIA | Exact N12 bundle prepared, but no target rows collected; not established |
| External stock vs Integrated V2 on a changed-code DIV/REM case | N12 local codegen differs and QEMU correctness passes; target collection failed; not established |
| Original Saturn parent attribution | Historical N12 role prepared but target result missing; mixed-batch parent role is a V2-settings replay |
| Held-out suite, valid aggregate and application-level validation | Not complete |

Before calling the poster evaluation complete, obtain a reproducible result for
at least one changed-code workload against stock GCC and the numerical-only
baseline; preserve target output independently of FireMarshal's end-of-run
rsync; resolve per-kernel timing/completion validity; then evaluate the same
frozen Integrated V2 configuration across the selected suite. Any final
geometric mean must use only predeclared, correctness-passing, measurement-
valid matched workloads, and must report coverage and exclusions.

## Additional N12 capture-v1 sample003: partial and excluded

A second, distinct worker1 N=12 four-way stage used the UART-mirroring runner.
It recovered complete timing rows for Integrated V2 and the historical Saturn
parent: 80 rows per role, with target scale gates, full-array oracles, and
status-0 role completion. Across the 16 mode/kernel medians, parent/V2 raw
cycle ratios have a descriptive geometric mean of 4.57x (range 1.86x–9.79x).
This is one boot and the guest later panicked, so it remains exploratory and is
excluded from poster aggregates; it is parent-relative evidence, not a stock
GCC result.

The numerical-only role produced 79 rows and passed its scale/oracle markers,
but the guest kernel panicked before role-end status and one row was torn by
UART interleaving. Stock never launched. No full four-way comparison is
available. The complete sanitized record is
[`sample003 partial capture`](characterization/integrated-v2-n12-four-way-capture-sample003-partial-20261208.json); raw UART, parsed rows, and manager receipts remain in the verified private scratch evidence directory. The exact stage was stopped using the hash-bound failure helper and worker1 idle postflight passed. Do not retry or reuse the consumed stage. A later stock-versus-Integrated V2 comparison requires a new fixed contract, fresh stage, and independent boot.

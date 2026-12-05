# CHIA review: s2102 sample002 follow-up

## Decision

Defer implementation and hardware evaluation. Keep this as a concrete, testable
proposal, not an accepted model change.

## What CHIA learned

The input packet included the worker2 sample001 correctness failure, the earlier
worker1 pass, the new worker1 candidate-first pass, the GCC cost algebra audit,
and CHIA's previous correctness-only recommendation. CHIA updated its
hypothesis: it no longer treats candidate-first order as a repeatable failure
trigger and now proposes changing the exact-zero-savings profitability boundary
for a narrowly described direct-strided-store case.

The new proposal is
[`saturn-proposal-20261205t215417z-a3477b92.json`](saturn-proposal-20261205t215417z-a3477b92.json), SHA-256
`394dee29b678ed6300e257a7b216680f6b153280cbd29721be6fa5875d0b9b45`.
Its hash-bound evidence manifest is
[`proposal-evidence-sample002.json`](proposal-evidence-sample002.json), SHA-256
`375ec7e48781fda824850430ef9522c06a0d0a375c5c61f913250791a9ae3c6b`.

## Review

Pinned GCC source confirms that `vect_estimate_min_profitable_iters` computes
`scalar_single_iter_cost * assumed_vf - vec_inside_cost` and exits as
unprofitable when that value is `<= 0` (`tree-vect-loop.cc:5109-5124` in the
pinned compiler snapshot). For the reported s2102 trace, the expression is
`1 * 8 - 8 = 0`; a special equality rule would therefore change a reachable
compiler decision.

That reachability does not establish that preferring vector code at equality is
correct. An exact cost tie means the existing model predicts no body-cost
saving; the observed cycle contrast cannot justify the tie-break while
`timing_valid=false`. The same candidate has a preserved worker2 post-kernel
correctness failure. The latest worker1 candidate-first run passed, so order
alone does not reproduce it, but the cross-worker/rootfs/runtime cause remains
unresolved.

The scope condition “one direct-strided store” is also not yet grounded in a
GCC loop-level classifier or a general hardware relation. A special tie break
could be a benchmark-specific preference and could affect any matching loop,
not only s2102.

## Source-level implementation feasibility

The inspected GCC snapshot shows why this is not a one-line target parameter.
`tree-vect-stmts.cc:9491-9508` sends the supported direct-strided store through
three distinct cost records: one entry in the prologue, one issue in the body,
and `cnunits` request records in the body, each retaining `stmt_info` at the
recording point. `tree-vect-loop.cc:5052-5056` then calls `finish_cost()` and
reduces vector costs to aggregate prologue/body/epilogue values;
`tree-vect-loop.cc:5109-5126` makes the equality decision from those aggregates.
The base `vector_costs` API in `tree-vectorizer.h:1633-1721` exposes aggregate
cost accessors but no query for the number or type of memory records. A scoped
tie rule therefore needs explicit, tested metadata (for example a narrow
cost-kind counter/query carried through `add_stmt_cost`) or a separate target
hook. Scanning for “one store” after costs have been aggregated would lose the
distinction between the intended record and other loop work.

There is already a useful exact-tie negative control: the saved
[`s114 compiler screen`](../../tsvc-rvv-pilot/s114-issue-request-sensitivity-20261202.json) at
request=3/issue=4 reports vector body cost 32, scalar iteration cost 4, and
candidate VF 8 (`32/4 >= 8`). That loop uses a direct-strided **load** plus
contiguous load/store operations; it has no direct-strided-store record. A
global change from `saving_per_viter <= 0` to `< 0` would therefore select a
different s114 implementation too, while a correctly implemented
store-specific classifier should leave it scalar. This makes s114 an important
local control for the proposed s2102 rule, even though its own correctness and
hardware timing evidence are not suitable for a performance claim.

The source files used for this review have hashes: `tree-vect-loop.cc`
`ae3a7cc9fbed23ae1adb39dc92409cd9b49d777cfc9a2964a1a59e40f1f7c86c`,
`tree-vect-stmts.cc`
`8b81b993abf6e86a8cab073ecbda119ea831cfb9e126925a722f4d46605ea9de`,
`tree-vectorizer.h`
`84ef2588c5564dbe085ce9058993926acbd34c8215aec240d8f5c7d36d4781ba`, and
`riscv.cc`
`f1cebaa50a73088dc285036c053cfe9b339778bcce5a18db7366bcd7b74afa3f`.
They are a local source snapshot labeled with GCC revision
`5b023ff21179a8ea5e6bd639cc58653fddd513f3`; the snapshot is not itself a
tracked Git worktree, and no receipt currently binds these exact source-file
hashes to the reported `cc1` binary. Treat the line-level design reading as
source evidence, not proof of the exact built compiler implementation.

## Required local screen before reconsidering

1. Identify every reachable loop in the pinned TSVC set whose savings are
   exactly zero, and prove the proposed direct-strided-store predicate is
   precise at the profitability consumer.
2. Apply a temporary, isolated implementation and show the exact cost dump,
   decision, disassembly, and ELF changes for s2102 plus distinct direct-strided
   store, direct-strided load, indexed-memory, and non-tie controls.
3. Require full-array correctness for each changed kernel in QEMU/host oracle
   paths; do not treat the prior cycle contrast as the prediction.
4. Before target evaluation, resolve the counter-boundary validity gate and
   establish reliable correctness for the exact emitted ELF. If code is
   byte-identical to the request-zero candidate, do not spend a duplicate run.

Until these gates are met, keep the proposal at `proposed`, with no coefficient
or compiler decision change. The target measurements remain exploratory
observations only.

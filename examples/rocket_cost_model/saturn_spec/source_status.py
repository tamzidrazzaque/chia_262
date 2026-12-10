"""Exact generic-C descriptors retained in pinned FireSim source checkouts.

These IDs permit only each listed descriptor JSON and README during source
status checks. They never authorize image construction or workload execution.
"""

# Prior generic-C staging descriptors remain in the manager's generated
# FireMarshal workload directory. Admit only these exact IDs alongside the
# current stage; do not broaden source-status checks to arbitrary names.
RETAINED_GENERIC_WORKLOAD = "saturn-generic-c-cb34220b7c28cc2da0fd893c"
# Exact generated descriptors from consumed or superseded generic-C stages.
# This list permits only their descriptor and README during source-status
# checks; it does not authorize rebuilding or retrying any listed stage.
RETAINED_CONSUMED_GENERIC_STAGE_IDS = (
    # Original portable TSVC s000 worker1 sample007 completed image staging,
    # but infrasetup was interrupted while copying the stale worker cache;
    # no guest or benchmark launched. Retain its descriptor for exact source
    # status checks only. The consumed stage must never be retried.
    "saturn-generic-c-61be19f05b8e392806833173",
    # Completed comprehensive V2 mixed-batch sample000 on worker1; retain its
    # exact descriptor and README for source-status checks only.
    "saturn-generic-c-63871856bd6125d89a48c17f",
    # Completed comprehensive V2 mixed-batch sample001 on worker2; retain its
    # exact descriptor and README for source-status checks only.
    "saturn-generic-c-174c31e0a6e16b201bc0557b",
    # Completed comprehensive V2 round20 load-request sample001 on worker1;
    # retain its exact descriptor/README for source checks, never stage reuse.
    "saturn-generic-c-37b60f3d12524ce60419432a",
    # Completed the balanced three-way comprehensive V2 sample001 on worker1;
    # retain only its exact descriptor/README for source checks, never reuse.
    "saturn-generic-c-6d573b0e1fae3a3e3bb0ec4f",
    "saturn-generic-c-9741dba80fa4fdfcdbbeca50",
    # Arithmetic boundary guest panicked before its workload launch; no timing.
    "saturn-generic-c-5f675ed8800c27c3e965e14e",
    # Prior stride-176 partial aggregate; scalar rows passed, vector roles failed.
    "saturn-generic-c-91817da2a7e5c6fca5ba6d56",
    # Superseded isolated-root smoke descriptor; never dispatch it.
    "saturn-generic-c-5d058af58fd5fb4d803d8d07",
    # Consumed DIV/REM v2 worker1 attempt; guest panicked before workload.
    "saturn-generic-c-8683e46b79d8082b76edc1a6",
    # Consumed DIV/REM v2 worker2 attempt; preserve evidence, never retry.
    "saturn-generic-c-807dc455f3013da5f0877579",
    # Historical generated descriptor retained only to permit strict source audit.
    "saturn-generic-c-7e6b0f440c39a6208ee4a8d0",
    # Completed, single-role smoke; retain its result but do not rerun this ID.
    "saturn-generic-c-547734ff66c56414eef017f8",
    # Completed DIV/REM hardware sample; preserve its installed descriptor for
    # source-status verification only, never as permission to retry the task.
    "saturn-generic-c-b9264b47f13dd6f61a9f8f00",
    # Preserved VLS sample-002 boot panic; source-status retention only.
    "saturn-generic-c-41c2bd930941bbe1db87e39f",
    # Original portable s122 worker1 sample002 correctness failure. The
    # generated descriptor resolves to the exact recorded rootfs and accepted
    # bootbinary hashes; retain only this descriptor/README for source-status
    # checks, never as permission to reuse or retry the consumed stage.
    "saturn-generic-c-55bb08e39f19c3913e4026bc",
    # Poster N12 three-role sample002 completed on worker1; retain the exact
    # descriptor/README for audit, never as permission to reuse that stage.
    "saturn-generic-c-25ea125514060d5385dd99b7",
    # Completed DIV/REM v2 worker2 sample-003; retention only, never retry.
    "saturn-generic-c-cebc5beb6320ca6aaa1a6547",
    # N12 three-role sample002 on worker2 stopped after infrasetup when the
    # worker cache had only 1.83 GB free; no workload process was launched.
    # Retain this exact descriptor/README for source audit only; it does not
    # authorize reusing the consumed stage or retrying the transfer.
    "saturn-generic-c-6edd86b270806240fb4ea096",
    # Completed TraceRV transport smoke (trace contract failed); source-status
    # retention only, never permission to reuse its stage or dispatch again.
    "saturn-generic-c-2b6e21c4a28fc84a30102c2d",
    # Direct-strided pilot sample 001 panicked before runner entry on worker2;
    # source-status retention only, never permission to reuse or retry it.
    "saturn-generic-c-ea03ea63c82b9723586aa870",
    # Direct-strided worker1 sample001 and worker2 sample002 completed; retain
    # only their exact descriptors so fresh stages pass strict source audit.
    "saturn-generic-c-cbc7f977ff2ccc75dbc92a13",
    "saturn-generic-c-85dae049f225a52b9dcecee5",
    # s31111 sample 001 reached S99run but timed out without workload rows;
    # retain the exact descriptor for source-status verification only.
    "saturn-generic-c-056e8a376589f9758de2aa6b",
    # s114 sample 002 timed out in S99run without workload rows; retain only
    # its exact descriptor for source-status verification, never retry it.
    "saturn-generic-c-8ae1b947693c86065abfa095",
    # s2102 sample 002 timed out in S99run without workload rows; retain only
    # its exact descriptor for source-status verification, never retry it.
    "saturn-generic-c-cbac8d4ce38bf3c276b99b37",
    # s114 progress-diagnostic sample 003 reached the scalar role launch point,
    # then was stopped by its bounded watchdog without workload rows. Retain
    # its exact descriptor for source-status verification only.
    "saturn-generic-c-b0f208cc2b9e89ec78df5576",
    # Reduction-v2 worker1 sample 002 completed and was collected; retain its
    # exact descriptor so future strict preflights accept the pinned source.
    "saturn-generic-c-8bebdfa8a26d4a169c4bbf9a",
    # Reduction-cycle-v2 worker1 guest panic during ext4 writeback; preserve
    # this exact stage for source-status verification only.
    "saturn-generic-c-78857345b9dcec862744ebfc",
    # Reduction-cycle-v2 worker2 completed exploratory N=8 measurements;
    # preserve this exact completed stage, never reuse it for another run.
    "saturn-generic-c-fa4f492a78432a418de70fbb",
    # Completed direct-strided generalization worker1 sample 001; retain only
    # its descriptor/README for strict pinned-source checks, never reuse it.
    "saturn-generic-c-c9cdea5aa0e9b320e3a07e25",
    # Completed direct-strided generalization worker2 sample 002 with all four
    # roles correct and clean shutdown; source-status retention only. This
    # consumed descriptor must not authorize stage reuse or another run.
    "saturn-generic-c-6bf9d97d673056d06b83cc77",
    # Completed s114 explicit-sequence isolation worker2 sample 001; its
    # correctness-only result is preserved, but the stage is consumed.
    "saturn-generic-c-8329f51c622dea98d1a7a85a",
    # Completed direct-strided-entry worker1 sample 001; preserve the exact
    # descriptor for source-status validation only, never as retry permission.
    "saturn-generic-c-1e3c71426ec7ae615d12a399",
    # Direct-strided holdout worker1 sample 001 completed the benchmark roles
    # but panicked during guest shutdown, so no result bundle was collected.
    # Retain only this exact generated descriptor/README for source audits.
    "saturn-generic-c-feab2b5b1cc50f1516f1d06c",
    # Completed s114 tail-sweep-v2 worker2 sample 001; source-status retention
    # only. The new stride/tail intersection uses a fresh stage ID.
    "saturn-generic-c-ff55ae150604d05b44131a90",
    # Direct-strided-entry worker1 sample002 boot panic; receipt and UART are
    # preserved under the exact sample path. Retention only, never retry.
    "saturn-generic-c-aa53f0081401062ec37b07bd",
    # Direct-strided-entry worker2 sample001 completed all benchmark cases;
    # retain only its exact descriptor/README for source-status validation.
    "saturn-generic-c-636d7a86c617a96d7fc3043c",
    # s114-bounded worker2 sample001 completed with cross-role oracle failure;
    # preserve its exact descriptor for source checks, never retry.
    "saturn-generic-c-22b649a939e797a150548900",
    # Direct-strided-entry16 worker2 sample001 was staged but never built or
    # dispatched. Retain only its exact descriptor/README for source audit;
    # this does not admit or authorize that old stage.
    "saturn-generic-c-158f9a1c962acc63a048b18e",
    # s114-tail-sweep-v3 completed correctness-only with no timing rows.
    "saturn-generic-c-cc26638b9c5e3cadf01ed4ad",
    # DIV/REM v2 worker-2 sample 002; the guest failed before producing a
    # valid workload result. Retain only its exact descriptor/README for
    # source-status validation, never as permission to retry it.
    "saturn-generic-c-10af739a1d5cf74fe2bdc868",
    # Superseded s114 direct-strided worker-2 stage; retain only its exact
    # descriptor/README for source-status validation, never as retry permission.
    "saturn-generic-c-938d98e82ad7b6d4016a3ffd",
    # Completed direct-strided entry16 worker1 sample000; retain only its
    # exact descriptor/README for source status, never reuse the stage.
    "saturn-generic-c-8a5d13f1a35ed1177e8ece7f",
    # Completed s2102 cycle-v1 worker2 sample003; exact plan, successful
    # infrasetup/run receipts, and image identity were verified on 2026-12-05.
    # Retain only this descriptor/README for pinned source-status checks;
    # the stage is consumed and must not be reused or retried.
    "saturn-generic-c-79643177d82437e7adefa9c4",
    # Original portable TSVC s000 worker1 sample001 has a bound stage plan
    # marked staged-only-not-constructed, with no image or run receipts.
    # Preserve only its exact descriptor/README for source-status checks; the
    # old stage is not admitted for construction or execution.
    "saturn-generic-c-6f9b355b17e28802e3246f1f",
    # Original portable TSVC s000 worker2 sample001 completed as a bounded
    # diagnostic; retain its exact descriptor for source status only.
    "saturn-generic-c-fd9d4e093c51ecdefe1fe0b8",
    # Original portable TSVC s111 worker2 sample001 panicked in Linux before
    # workload entry; retain only its exact descriptor/README for source
    # status checks, never as permission to retry the consumed stage.
    "saturn-generic-c-50f57e52e6c356ef50169011",
    # Original portable TSVC s000 worker1 sample008 panicked before workload
    # entry; retain only its exact descriptor/README for source status checks.
    "saturn-generic-c-328bd805f400015874d70df9",
    # Original portable TSVC s112 worker1 sample002 panicked before workload
    # entry; retain only its exact descriptor/README for source status checks.
    "saturn-generic-c-abd1901bcbce33e380de25b0",
    # Original portable TSVC s000 worker1 sample009 image-only stage was
    # superseded by the multi-kernel batch before infrasetup/dispatch; retain
    # only its exact descriptor/README so the new batch can pass source audit.
    "saturn-generic-c-fb999621d8aa9d2274091116",
    # TSVC validation batch sample002 was stopped after bounded lack of guest
    # progress; its exact descriptor remains for source audit only.
    "saturn-generic-c-97ca2750939a0941f9927508",
    # Original portable TSVC seven-ELF sample002 completed correctness on
    # worker2; retain only its exact descriptor/README for source audit.
    "saturn-generic-c-2f988c458dcef7ccb287ec41",
    # Original portable TSVC batch worker1 sample001 ended before C main;
    # retain only its exact descriptor/README, never as retry authorization.
    "saturn-generic-c-861e198b60c3c40e2436cdce",
    # Original portable TSVC s112 worker2 sample001 reached the guest but
    # Linux panicked with an illegal instruction before workload entry. Keep
    # this exact generated descriptor for source-status checks only; the stage
    # is consumed and this does not authorize a retry.
    "saturn-generic-c-3ec5ec50fd64a8dfada27e8a",
    # Original portable TSVC s31111 worker1 sample003 completed its fixed
    # correctness/cycle pilot; retain only its exact descriptor and README for
    # strict source-status checks. The stage is consumed and never retryable.
    "saturn-generic-c-b9fcc7f23efb963da530cb77",
    # Original portable TSVC v2 worker1 sample001 panicked during Linux init
    # before runner_main or any benchmark role. The exact attempt and private
    # evidence are recorded in original-portable-batch-v2-worker1-sample001-
    # boot-failure-20261205.json; retain only its descriptor/README for source
    # audits, never as permission to reuse or retry the stage.
    "saturn-generic-c-076c6e62b68c8af9e421caf7",
    # Original portable TSVC v2 worker2 sample002 also panicked before runner
    # entry. Its failure receipt is original-portable-batch-v2-worker2-
    # sample002-boot-failure-20261205.json. Source-status retention only.
    "saturn-generic-c-6d5d7f9d471c43ed4fa1bfd3",
    # Successful s2102 store-request0 sample001. The exact plan, image receipt,
    # full-array oracle, clean shutdown, and idle postflight are preserved in
    # the s2102 pilot archive. Retain its descriptor for source audit only;
    # this consumed stage must never be reused or retried.
    "saturn-generic-c-4106e61a876b4a8b21dba40c",
    # s2102 reverse-order sample001 entered S99run but the generated runner
    # aborted before starting its first ELF. Preserve only this exact descriptor
    # for source-status checks; the stage is consumed and must not be retried.
    "saturn-generic-c-0cff649596e0fec5e62184aa",
    # s2102 reverse-order sample002 completed both workload roles and clean
    # postflight. Retain only its exact descriptor/README for source audits;
    # the stage is consumed and must not be reused or retried.
    "saturn-generic-c-1a8e9dfdc796caba512ccdfe",
    # s2102 scale-gate sample000 reported parent oracles but stalled before
    # role-end/candidate launch; source-status retention only, never retry.
    "saturn-generic-c-f895ea59de64824ebe3d1583",
    # Historical s2102 request0 worker2 sample003 completed with full-array
    # correctness. Retain only its descriptor/README for source audits; do not
    # reuse the consumed stage or interpret this as retry authorization.
    "saturn-generic-c-cf3ebfc39727e1b7ccfa30a5",
    # s2102 scale-gate worker1 sample001 completed its full-array correctness
    # checks and is recorded in s2102-scale-sample001-20261205.json. Retain
    # only its exact descriptor/README for source-status checks; its stage is
    # consumed and must never be reused or retried.
    "saturn-generic-c-f3f12c1f9e0628989e2b7723",
    # s2102 reverse-order worker1 sample002 completed candidate-first and
    # parent execution with full-array checks and clean shutdown. Retain only
    # its exact descriptor/README for source-status checks; the stage is
    # consumed and must not be reused or retried.
    "saturn-generic-c-eab6dae9d944f343c6645690",
    # s2102 scale/reverse worker2 sample001 ran the parent scale check, then
    # store-request0 exited with SIGSEGV (139); job/collection status is 1.
    # Retain only this exact descriptor/README for source audit, never retry.
    "saturn-generic-c-725d620c5b5da38728d69e0f",
    # Completed short-trip direct-strided request pilot on worker2 sample001.
    # Correctness passed, but timing is exploratory (no counter-scale gate);
    # retain only this descriptor/README for source status, never reuse it.
    "saturn-generic-c-192445009803306214fd17c0",
    # N=24 direct-strided request-cost sample000 completed correctness and
    # shutdown, but the parent counter-scale gate failed and admitted no
    # parent timing rows. Retain this exact descriptor/README for source audit
    # only; the consumed stage is not retry permission.
    "saturn-generic-c-2894bff0fda822e803ffb330",
    # N=24 reversed-order sample001 completed correctness and shutdown, but
    # parent and request2 did not pass the fixed scale gate. Retain only this
    # exact descriptor/README for source audit; never retry the consumed stage.
    "saturn-generic-c-5721604f4b4c86fe9645c0de",
    # DIV/REM element3 N=12 worker1 sample001 panicked before workload entry;
    # retain this exact descriptor/README for source-status checks only.
    "saturn-generic-c-e9e912623834046ec4f0f6d2",
    # Completed s2102 scalar-IV boundary sample001 on worker1; its plan,
    # image/run receipts, full-array checks, and idle postflight are preserved.
    # Retain only this exact descriptor/README for source-status checks; never
    # reuse or retry the consumed stage.
    "saturn-generic-c-3cca39e4e3c89616af55504b",
    # Completed DIV/REM element4 N=12 worker1 sample001; the full-array oracle,
    # target scale gate, clean shutdown, and idle postflight passed. Retain
    # only this exact descriptor/README for source-status checks; the stage is
    # consumed and must not be reused or retried.
    "saturn-generic-c-3817dd1ec5158c3016317d41",
    # DIV/REM element3 N=12 worker2 sample002 completed FireSim dispatch but
    # panicked in S10mdev before workload launch. Retain this exact descriptor
    # for source-status checks only; it is consumed and cannot be retried.
    "saturn-generic-c-332087bc2647b9585a30125f",
    # DIV/REM N=64 round35 worker1 sample001 panicked before workload entry.
    # Retain only its exact descriptor/README for source-status checks; this
    # consumed stage is never permission to retry or reuse the workload.
    "saturn-generic-c-d974489a0185ba24de0be1a6",
    # Completed DIV/REM element4 N=12 worker2 sample002. The two-boot report
    # and private receipt bind its exact descriptor/rootfs; retain only these
    # source files for strict preflight, never as stage reuse or retry access.
    "saturn-generic-c-36f42ec01f3d221a532cf5c5",
    # Original portable s122 sample003 panicked in Linux init before runner
    # entry. Retain only this exact descriptor/README for source checks, never
    # for stage reuse or retry; its hash-bound failure receipt is preserved.
    "saturn-generic-c-bc15e6850c96acd76480ccf6",
    # Integrated V1 N12 stock/parent comparison on worker2 completed with
    # correctness, per-role counter gates, and 80 timing rows per role. Retain
    # only this exact consumed descriptor/README for source-status checks.
    "saturn-generic-c-4abc1958135733625a8da552",
    # Poster N12 four-way worker1 run completed guest roles but result
    # collection failed during shutdown writeback. Retain only this exact
    # descriptor/README for source-status verification; never retry its stage.
    "saturn-generic-c-10e11d2a933dcdfe8bb10023",
    # Poster N12 four-way sample003 was interrupted by a Linux panic after
    # two roles completed. Retain only its exact descriptor/README for strict
    # source-status checks; the consumed stage is never retry permission.
    "saturn-generic-c-b1068df5de302701f98c8ef2",
    # Poster N12 three-role sample001 completed one exploratory boot. Retain
    # only its exact descriptor/README for source checks; it is consumed and
    # cannot authorize stage reuse or another run.
    "saturn-generic-c-874f855f2b71dae7aff800a0",
    # Comprehensive V2 four-role sample000 completed a correctness-checked
    # target boot; its exact report, image and private receipts are preserved.
    # Retain only this descriptor/README for source-status checks. It is not
    # stage reuse or permission to repeat the consumed sample.
    "saturn-generic-c-ff3dd26be9ad8fff6844b64a",
    # Round21 strided-memory interaction sample000 completed all four roles
    # with full-array checks. Retain only its exact descriptor/README for
    # source-status checks; this consumed stage is not retry permission.
    "saturn-generic-c-229568f6622a4b02b1c59071",
    # Round21 reversed-order sample001 completed and passed all role oracles.
    # Retain only this exact descriptor/README for source-status checks; never
    # reuse or retry this consumed stage.
    "saturn-generic-c-5aabf46554292954ab51f82c",
    # Frozen i009 evaluation workspace retains these two already-consumed i010
    # entry12 descriptors. They are source-status metadata only; neither stage
    # may be reused or dispatched as part of the frozen i009 evaluation.
    "saturn-generic-c-42096d9b6fdbdea683fae5ac",
    "saturn-generic-c-5e095a866b3cad8e136036cf",
    # Exact older generic-C descriptors still present in the pinned worker-1
    # checkout and referenced by consumed campaign stages. Source-status
    # retention only; each stage remains separately gated by its plan and lease.
    "saturn-generic-c-00ee209597d1fccf8ae46f85",
    "saturn-generic-c-3fd5b3cc15620cac3620d8f8",
    "saturn-generic-c-4299477f8fb25788f3e4a711",
    "saturn-generic-c-4dc92f3e83778f9931447f7f",
    "saturn-generic-c-5851b312935a4de88743d0eb",
    "saturn-generic-c-76185c74f9d819a17a24582b",
    "saturn-generic-c-8f9f6bd4a65e6b839b4c7fdb",
    "saturn-generic-c-b50e9ffb129fab0ebbc98f8c",
    "saturn-generic-c-b9e5e0016fdd465e079d33e6",
    "saturn-generic-c-c31ba89cbbf08e011c082dd5",
    "saturn-generic-c-d9a83f9ae6eb12dcc60cf61c",
)
TSVC_RETRY_PRIOR_STAGE_IDS = (
    "saturn-generic-c-94bde4a9e22932a054a016be",
    "saturn-generic-c-fcf973a8af3f06b85aef78c2",
    # Exact stage retained after retry-02 failed before FireSim dispatch.
    "saturn-generic-c-5db4ccb17fb7056291628f8c",
    # Preserved s2102 sample-002 descriptor; infrasetup failed and the guest
    # workload was never dispatched. Admit its source status without retrying it.
    "saturn-generic-c-e17cd238679d890cb1772dae",
)
# Exact TSVC stages remain present in the shared FireSim source checkout while
# other fixed generic-C contracts are staged. Keep these names admitted for
# every generic workload; they do not authorize execution or alter their
# consumed stage receipts.
TSVC_ACTIVE_STAGE_IDS = (
    "saturn-generic-c-c879884bcaefa91e5de3560c",
)

def retained_generic_workload_ids():
    return {RETAINED_GENERIC_WORKLOAD, *RETAINED_CONSUMED_GENERIC_STAGE_IDS,
            *TSVC_RETRY_PRIOR_STAGE_IDS, *TSVC_ACTIVE_STAGE_IDS}

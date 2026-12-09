# Rocket + Saturn integrated auto-vectorization campaign

This directory holds the recovered Integrated V2 seed, a 22-case candidate suite, proposal/code-generation checkpoints, and the status of the final evaluation. It does not claim final performance results: the current FireSim image preflight fails on a bootbinary digest mismatch, and target `rdcycle` intervals have not yet been cross-validated against an independent simulated-cycle source.

## Model seed and toolchain

`profiles/integrated-seed-v1.json` is a new campaign identity for the byte-recovered c62 comprehensive V2 model in `profiles/historical-c62-reference.json`. The source profile digest is `c62f0f497b0fbfe2ca21001928af9527daeb0f7f21763e7655275b5d6a5d6150`; its exact original object was recovered from Git object `e821589e1`. The new profile is a seed, not a selected winner. It carries the implemented integer DIV/REM, VLEN/DLEN, operation-class floating-point, contiguous and strided load/store, startup, loop-control, indexed, and segmented-memory terms. Disabled scalar/vector loop-control coefficients remain zero because previous enabled variants regressed vectorization on established workloads.

The custom compiler used for campaign code-generation screening is the Integrated V2-capable GCC 15.1 tree at `../comprehensive-v2-beat-service-build-20261207/gcc/xgcc` (binary SHA-256 `b5a44a6b3867c17e7b431dfa5456302e09cd5eb01baab4355854112d820d4022`; `cc1` SHA-256 `3e058da2e2c7b2dd48220212e7364424cdfbe260342e56e4d8f6fee417c99929`). The external stock compiler is `/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-gcc` (SHA-256 `e46d71073c10417353a0718bff6bfadb818757b887da2622d353926a26700b0c`). The matching target flags are recorded in `benchmark-suite-v1.json`; only the intended tuning/profile differs.

Print the complete candidate `--param` list with:

```sh
python3 scripts/profile.py profiles/integrated-seed-v1.json --tune saturn-refv256d128
python3 scripts/profile.py iterations/iteration-003/candidate-profile.json --tune saturn-refv256d128
```

## Iteration checkpoints

Iteration 001 proposed `direct_strided_entry=12` from 8. It compiled and passed the mixed C QEMU oracle; executable hashes were identical to the seed and it was rejected as a duplicate. Iteration 002 proposed `direct_strided_load_request=2`, which duplicates comprehensive V2 rounds 20, 21, and 23 and was rejected before build. Iteration 003 proposed `contiguous_store_beat_service=1` from 4. It compiled the full original TSVC translation unit; s122, s2102, and s31111 streams changed and matched stock streams, while s000, s111, and s112 stayed the same. The exact changed TSVC_2 functions passed bounded QEMU oracles across stock, seed, and candidate: s122's full 32,000-element output, s2102's full 256×256 identity matrix, and s31111's recorded reduction value (32) against an independent sum. The loop bodies were unchanged; `iterations` was set to 256 for bounded checking. This is a code-generation/correctness candidate only: no performance result was collected and it is not promoted. See each `iterations/iteration-NNN/` directory for proposal and build records.

Iterations 001–003 are tool-disabled CodexLLM-compatible proposal records, not outputs from a live CHIA Ray graph. Iterations 006–007 were generated through CHIA's existing `CodexLLM` backend in a temporary environment with tools disabled, then validated against the campaign V2 profile schema. They are proposal/codegen screens, not complete measured optimization iterations; no candidate performance data was available to feed back.

Iteration 004 added portable ordinary-C kernels. Iteration 005 is an evidence-informed integration screen, not a CHIA proposal: it changes `int_div_element` from 4 to 0 while retaining `contiguous_store_beat_service=1`. This restores stock-equivalent Saturn vector `vdivu.vv` selection in the four variable DIV/REM configurations where the recovered seed selected scalar `divu` loops. All DIV/REM checksums pass. The seven portable floating-point, reduction, contiguous, indexed, and segmented cases pass and stay code-identical to stock. Existing strided harnesses also pass correctness; the i005 strided function streams are unchanged from the seed and iteration 003. Full TSVC vectorizer diagnostics match iteration 003, with bounded correctness passing for s122, s2102, and s31111. These are local code-generation and correctness results only; iteration 005 is not promoted or frozen without measured FireSim feedback.

CHIA iteration 006 jointly reduced indexed setup and segmented residual costs to zero; the candidate passed the tested correctness checks but emitted identical code across all benchmark-family screens and byte-identical full TSVC assembly, so it was rejected. CHIA iteration 007 jointly raised contiguous-load service to 2 and lowered FP-compare issue cost to 0. It also passed the tested correctness checks but produced the same code as iteration 006 across DIV/REM, portable C, selected strided functions, and the full TSVC translation unit; its predicted cross-family code changes did not occur, so it was rejected. Both negative results are retained in their iteration records and must remain available to the next CHIA proposal.

## Suite and reproducibility

`benchmark-suite-v1.json` inventories 22 cases across integer DIV/REM, strided memory, portable TSVC, floating-point, reductions, and contiguous/indexed/segmented memory. It reserves cases from candidate selection and caps DIV/REM representation in the score. The source cases are drawn from existing bundles, the original portable TSVC checkout, and `benchmarks/portable_kernels.c`; explicit RVV assembly cases are excluded. A case is admitted to final measurement only after a matched-flags rebuild and correctness pass. The six portable C kernels have passed local stock/seed and stock/iteration-003 QEMU oracle checks; their kernel instruction streams are identical across those roles. The second reduction trip count is listed as a distinct suite configuration but still needs its own matched screen.

The final paired runner must use the repository's existing FireSim manager staging/admission, correctness, resource ownership, and cleanup flow. Measure five balanced pairs on the same admitted worker and inputs, reversing role order between samples. Collect instruction/ELF identity for each role. Do not calculate a speedup unless correctness, fresh hardware admission, counter-scaling, matched flags, and independent cycle-semantic validation pass. The final model must be frozen before measuring every case. `performance-results.csv` is the consolidated output location; no rows are currently certified.

The bounded correctness/codegen check for the three TSVC functions changed by iteration 003 can be reproduced with:

```sh
scripts/check_changed_tsvc.sh iterations/iteration-003/full-correctness \
  /home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-gcc \
  ../comprehensive-v2-beat-service-build-20261207/gcc/xgcc \
  profiles/integrated-seed-v1.json iterations/iteration-003/candidate-profile.json
```

The portable C kernel correctness/codegen screen can be reproduced with:

```sh
python3 scripts/screen_portable_kernels.py \
  --stock /home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-gcc \
  --xgcc ../comprehensive-v2-beat-service-build-20261207/gcc/xgcc \
  --profile profiles/integrated-seed-v1.json \
  --out iterations/iteration-004/local-build
```

The DIV/REM and strided-memory build, function-codegen, and QEMU correctness screens can be reproduced with:

```sh
python3 scripts/screen_divrem_suite.py \
  --stock /home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-gcc \
  --xgcc ../comprehensive-v2-beat-service-build-20261207/gcc/xgcc \
  --profile iterations/iteration-005-divrem-screen/candidate-profile.json \
  --out iterations/iteration-005-divrem-screen/composite-candidate

python3 scripts/screen_strided_suite.py \
  --stock /home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-gcc \
  --xgcc ../comprehensive-v2-beat-service-build-20261207/gcc/xgcc \
  --profile iterations/iteration-005-divrem-screen/candidate-profile.json \
  --out iterations/iteration-005-divrem-screen/strided-generalization
```

The strided source harnesses contain `rdcycle` loops. The screen discards their timing output and records only correctness markers and function hashes. These values are not performance measurements.

After the fixed suite CSV has all 22 valid rows, render the per-workload normalized chart and equal-family GMean with:

```sh
python3 scripts/summarize_results.py performance-results.csv \
  --suite benchmark-suite-v1.json --json summary.json --chart speedup.png
```

## Current external gates

The FireSim gate accepts `base_bootbinary` SHA-256 `dbdf30cae7e8c88d3242c24a97591582686a0dbcc985b8b9cf34a72739673eb8`, but the available local copies hash to `83f55a08277e814e86e823dedce257ff76309a989d225aeba65f41b3ff0f4e66`. A retained worker transfer manifest records the exact accepted bytes at manager-side path `/tmp/saturn-accepted-bootbinary-recovered-20261207/br-base-bin`; it also records the later cleanup check as absent and the worker idle. Read-only local preflight cannot access that manager-only path. The locked worker's host key is present locally, but a strict batch-mode no-op SSH attempt is rejected with `Permission denied (publickey)` and no SSH-agent identities are available. The retained lock's private key path and the manager's SSH configuration remain remote-only; no usable local AWS credentials or manager endpoint/configuration are available. Do not substitute the available image. The worker network route is therefore confirmed, while authorized manager/worker credentials and the exact accepted bytes remain unavailable from this workspace.

Cycle validity is separately uncertified. Existing checks show `rdcycle` advances and scales plausibly, but do not identify its clock against an independent FireSim cycle trace. The targeted certification requires a fixed scalar/vector workload with trace-identifiable interval markers, pinned RTL/platform evidence that the TracerV field is an independent cycle reference, and two runs with section order reversed. Compare each long-section `rdcycle` delta against the trace interval while documenting marker-boundary uncertainty. No performance labels should be collected during certification.

## Result status

There is no frozen final candidate, no certified stock baseline, no valid per-workload speedup, no geometric mean, and no final chart yet. Historical workload measurements from different profiles are not merged into this campaign result. Iteration 004 adds six ordinary-C kernels and an unchanged-code generalization screen; see `iterations/iteration-004/` for hashes and correctness records. The 22-case inventory still has pending source-specific matched builds and correctness checks.

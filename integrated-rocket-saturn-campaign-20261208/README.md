# Rocket + Saturn integrated auto-vectorization campaign

This directory holds the recovered Integrated V2 seed, a fixed 22-case suite, proposal/code-generation checkpoints, and the status of the final evaluation. It does not claim final performance results. The canonical manager route and AWS credentials are available again, and fresh read-only admission passed for both existing workers on 2026-12-09. The bounded cycle validation accepts source-grounded Rocket `rdcycle` semantics together with the target known-work scaling gates; the invalid TracerV transfer-count comparison is not used.

## Model seed and toolchain

`profiles/integrated-seed-v1.json` is a new campaign identity for the byte-recovered c62 comprehensive V2 model in `profiles/historical-c62-reference.json`. The source profile digest is `c62f0f497b0fbfe2ca21001928af9527daeb0f7f21763e7655275b5d6a5d6150`; its exact original object was recovered from Git object `e821589e1`. The new profile is a seed, not a selected winner. It carries the implemented integer DIV/REM, VLEN/DLEN, operation-class floating-point, contiguous and strided load/store, startup, loop-control, indexed, and segmented-memory terms. Disabled scalar/vector loop-control coefficients remain zero because previous enabled variants regressed vectorization on established workloads.

The custom compiler used for campaign code-generation screening is the Integrated V2-capable GCC 15.1 tree at `/scratch/trazzaque/Corey/comprehensive-v2-beat-service-build-20261207/gcc/xgcc` (binary SHA-256 `b5a44a6b3867c17e7b431dfa5456302e09cd5eb01baab4355854112d820d4022`; `cc1` SHA-256 `3e058da2e2c7b2dd48220212e7364424cdfbe260342e56e4d8f6fee417c99929`). The external stock compiler is `/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-gcc` (SHA-256 `e46d71073c10417353a0718bff6bfadb818757b887da2622d353926a26700b0c`). The matching target flags are recorded in `benchmark-suite-v1.json`; only the intended tuning/profile differs.

Print the complete candidate `--param` list with:

```sh
python3 scripts/profile.py profiles/integrated-seed-v1.json --tune saturn-refv256d128
python3 scripts/profile.py iterations/iteration-003/candidate-profile.json --tune saturn-refv256d128
```

## Iteration checkpoints

Iteration 001 proposed `direct_strided_entry=12` from 8. It compiled and passed the mixed C QEMU oracle; executable hashes were identical to the seed and it was rejected as a duplicate. Iteration 002 proposed `direct_strided_load_request=2`, which duplicates comprehensive V2 rounds 20, 21, and 23 and was rejected before build. Iteration 003 proposed `contiguous_store_beat_service=1` from 4. It compiled the full original TSVC translation unit; s122, s2102, and s31111 streams changed and matched stock streams, while s000, s111, and s112 stayed the same. The exact changed TSVC_2 functions passed bounded QEMU oracles across stock, seed, and candidate: s122's full 32,000-element output, s2102's full 256×256 identity matrix, and s31111's recorded reduction value (32) against an independent sum. The loop bodies were unchanged; `iterations` was set to 256 for bounded checking. This is a code-generation/correctness candidate only: no performance result was collected and it is not promoted. See each `iterations/iteration-NNN/` directory for proposal and build records.

Iterations 001–003 are tool-disabled CodexLLM-compatible proposal records, not outputs from a live CHIA Ray graph. Iterations 006–007 were generated through CHIA's existing `CodexLLM` backend in a temporary environment with tools disabled, then validated against the campaign V2 profile schema. They are proposal/codegen screens, not complete measured optimization iterations; no candidate performance data was available to feed back.

Iteration 004 added portable ordinary-C kernels. Iteration 005 is a manual negative control, not a CHIA proposal or optimization winner: it changes `int_div_element` from 4 to 0 while retaining `contiguous_store_beat_service=1`. It restores stock-equivalent Saturn vector `vdivu.vv` selection in the four variable DIV/REM configurations where the recovered seed selected scalar `divu` loops. That matching code generation is not an optimization success. The established N12 target evidence favors retaining `int_div_element=4`, which steers GCC away from Saturn's iterative vector divide; i005 has no FireSim timing and remains an experimental control. All DIV/REM checksums pass. The seven portable floating-point, reduction, contiguous, indexed, and segmented cases pass and stay code-identical to stock. Existing strided harnesses also pass correctness; the i005 strided function streams are unchanged from the seed and iteration 003. Full TSVC vectorizer diagnostics match iteration 003, with bounded correctness passing for s122, s2102, and s31111. These are local code-generation and correctness results only.

CHIA iteration 006 jointly reduced indexed setup and segmented residual costs to zero; the candidate passed the tested correctness checks but emitted identical code across all benchmark-family screens and byte-identical full TSVC assembly, so it was rejected. CHIA iteration 007 jointly raised contiguous-load service to 2 and lowered FP-compare issue cost to 0. It also passed the tested correctness checks but produced the same code as iteration 006 across DIV/REM, portable C, selected strided functions, and the full TSVC translation unit; its predicted cross-family code changes did not occur, so it was rejected. Both negative results are retained in their iteration records and must remain available to the next CHIA proposal.

## Suite and reproducibility

`benchmark-suite-v1.json` inventories 22 cases across integer DIV/REM, strided memory, portable TSVC, floating-point, reductions, and contiguous/indexed/segmented memory. It reserves cases from candidate selection and caps DIV/REM representation in the score. The source cases are drawn from existing bundles, the original portable TSVC checkout, and `benchmarks/portable_kernels.c`; explicit RVV assembly cases are excluded. All 22 cases now have matched stock/preferred-seed builds and QEMU correctness checks. They are still awaiting FireSim execution and certified cycle measurements. The portable arithmetic, reduction, contiguous, indexed, and segmented kernels pass full-array oracles; the second reduction trip count has its own matched screen.

The final paired runner must use the repository's existing FireSim manager staging/admission, correctness, resource ownership, and cleanup flow. Measure five balanced pairs on the same admitted worker and inputs, reversing role order between samples. Collect instruction/ELF identity for each role. Do not calculate a speedup unless correctness, fresh hardware admission, counter-scaling, matched flags, and independent cycle-semantic validation pass. The final model must be frozen before measuring every case. `performance-results.csv` is the consolidated output location; no rows are currently certified.

The bounded correctness/codegen check for all six selected original TSVC kernels, including the three previously pending cases, can be reproduced with:

```sh
QEMU_RISCV64=/scratch/trazzaque/Corey/gcc-saturn-divrem-clean-20261202/qemu-user/usr/bin/qemu-riscv64-static \
scripts/check_changed_tsvc.sh iterations/iteration-003/full-correctness \
  /home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-gcc \
  /scratch/trazzaque/Corey/comprehensive-v2-beat-service-build-20261207/gcc/xgcc \
  profiles/integrated-seed-v1.json iterations/iteration-003/candidate-profile.json
```

The portable C kernel correctness/codegen screen can be reproduced with:

```sh
python3 scripts/screen_portable_kernels.py \
  --stock /home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-gcc \
  --xgcc /scratch/trazzaque/Corey/comprehensive-v2-beat-service-build-20261207/gcc/xgcc \
  --profile profiles/integrated-seed-v1.json \
  --out iterations/iteration-004/local-build
```

The DIV/REM and strided-memory build, function-codegen, and QEMU correctness screens can be reproduced with:

```sh
python3 scripts/screen_divrem_suite.py \
  --stock /home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-gcc \
  --xgcc /scratch/trazzaque/Corey/comprehensive-v2-beat-service-build-20261207/gcc/xgcc \
  --profile iterations/iteration-005-divrem-screen/candidate-profile.json \
  --out iterations/iteration-005-divrem-screen/composite-candidate

python3 scripts/screen_strided_suite.py \
  --stock /home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-gcc \
  --xgcc /scratch/trazzaque/Corey/comprehensive-v2-beat-service-build-20261207/gcc/xgcc \
  --profile iterations/iteration-005-divrem-screen/candidate-profile.json \
  --out iterations/iteration-005-divrem-screen/strided-generalization
```

The strided source harnesses contain `rdcycle` loops. The screen discards their timing output and records only correctness markers and function hashes. These values are not performance measurements.

After the fixed suite CSV has all 22 valid rows, render the per-workload normalized chart and equal-family GMean with:

```sh
python3 scripts/summarize_results.py performance-results.csv \
  --suite benchmark-suite-v1.json --json summary.json --chart speedup.png
```

## FireSim access and measurement gates

The established route is strict SSH from the research host using the private manager config in `/scratch/trazzaque/spec-loop/mcf-continuous-010-config.json` to `ubuntu@34.200.34.20`, then the manager's existing Python environment, isolated Saturn manager lane, pinned Chipyard/FireSim checkout, and its guarded FireMarshal/FireSim adapter. AWS CLI and authenticated AWS identity checks pass on that manager. The current canonical 7fa57cc preflight verifier, imported temporarily without editing the manager checkout, admitted both existing workers read-only on 2026-12-09. Both report the accepted AGFI, driver, shell, and SDK; worker1 has 6.94 GB free and worker2 4.01 GB. These five-minute preflights authorize no task. The old FireMarshal lock points to a mismatched bootbinary path; a temporary lock changed only `artifacts.base_bootbinary.path` to the already-present, SHA-verified accepted copy `dbdf30ca…9673eb8`. No accepted platform artifact or worker state was changed. Check each candidate image's actual space requirement before staging.

The proposed TracerV cross-check has been audited and rejected as an independent clock reference. In the pinned accepted `TracerVBridge.scala`, the beat `cycle` word is `trace_cycle_counter`, incremented on `hPort.toHost.fire`; it counts accepted stream transfers and can be affected by host draining/backpressure. The existing transport smoke also failed its exact retired-PC path check. The bounded source-and-scale validation is documented in [cycle-counter-validation.md](cycle-counter-validation.md): pinned Rocket source identifies `rdcycle` as the active core-cycle counter, and 22 accepted-target known-work gates across two datasets pass near 2x/4x as work doubles. TracerV is not used. Campaign measurements remain eligible only when their own correctness, scaling, boundary, identity, admission, and balanced-repeat checks pass. Historical workload results remain exploratory and are not mixed into the current table.

For local reproducibility when the canonical repository lives outside the private scratch artifacts, set `SATURN_ARTIFACT_ROOT=/scratch/trazzaque/Corey` and `QEMU_RISCV64=/scratch/trazzaque/Corey/gcc-saturn-divrem-clean-20261202/qemu-user/usr/bin/qemu-riscv64-static` for the DIV/REM, strided, and portable screens. The scripts default to paths relative to the repository when these variables are unset.

## Fixed generic-C intake for iteration 009

`examples/rocket_cost_model/microbench/generic_c_lane_v1/integrated-campaign-i009-22case-v1.json` is the fixed 22-case, two-role stock-versus-iteration009 intake. It has 40 role executions across 39 unique ELF files: 38 benchmark role entries and the same known-work gate ELF at the start and end of each sample. The adapter pins every ELF, campaign source, suite, profile, and compiler identity, validates the per-case correctness oracle, and reverses each stock/integrated pair across five samples. Both target counter gates must pass in every sample before its cycles are admitted. Its status is intake/local-correctness validated; the target campaign has not yet run. QEMU `rdcycle` output is discarded.

Rebuild and locally screen the fixed roles with:

```sh
python3 scripts/build_timed_screens.py \
  --stock /home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-gcc \
  --xgcc /scratch/trazzaque/Corey/comprehensive-v2-beat-service-build-20261207/gcc/xgcc \
  --profile profiles/integrated-memory-joint-entry16-load2-store0-v1.json \
  --out /scratch/trazzaque/Corey/integrated-campaign-i009-timed-build

python3 scripts/screen_strided_suite.py \
  --stock /home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-gcc \
  --xgcc /scratch/trazzaque/Corey/comprehensive-v2-beat-service-build-20261207/gcc/xgcc \
  --profile profiles/integrated-memory-joint-entry16-load2-store0-v1.json \
  --out /scratch/trazzaque/Corey/integrated-campaign-i009-strided

python3 scripts/build_tsvc_campaign.py \
  --stock /home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-gcc \
  --xgcc /scratch/trazzaque/Corey/comprehensive-v2-beat-service-build-20261207/gcc/xgcc \
  --profile profiles/integrated-memory-joint-entry16-load2-store0-v1.json \
  --out /scratch/trazzaque/Corey/integrated-campaign-i009-tsvc

python3 scripts/package_generic_campaign.py \
  --timed /scratch/trazzaque/Corey/integrated-campaign-i009-timed-build \
  --strided /scratch/trazzaque/Corey/integrated-campaign-i009-strided \
  --tsvc /scratch/trazzaque/Corey/integrated-campaign-i009-tsvc \
  --out /scratch/trazzaque/Corey/integrated-campaign-i009-bundle
```

The packaging command emits a hash-pinned manifest. The candidate keeps `int_div_element=4` and applies the joint direct-strided entry/load/store proposal. A different profile or binary set requires a newly reviewed manifest identity.

## Result status

Iteration 009 applies the evidence-backed memory interaction to the comprehensive seed: direct-strided entry 8→16, load-request 1→2, store-request 1→0, with `int_div_element=4` unchanged. Stock, seed, and candidate pass all 22 local correctness cases. Against the seed, the only new selected-kernel decision is TSVC s2102, which moves from scalar stores to a vectorized strided-store loop (`vsse32.v`); the full-array oracle passes. See `profiles/integrated-memory-joint-entry16-load2-store0-v1.json` and `iterations/iteration-009-memory-joint-local/result.json`. This remains an experimental candidate pending FireSim results.

There is no frozen final candidate, no certified stock baseline, no valid per-workload speedup, no geometric mean, and no final chart yet. Historical workload measurements from different profiles are not merged into this campaign result. The seed and iteration 009 local screen records are separate from the final matched performance table.

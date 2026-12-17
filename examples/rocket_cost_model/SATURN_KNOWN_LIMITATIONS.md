# Known limitations and future work

- Each of 21 valid comparisons has one balanced target pair. There are no repeated-sample confidence intervals.
- TSVC s122 is excluded because stock GCC failed the target oracle. Compared kernel instructions matched and the mismatch mechanism remains undetermined.
- Cycle validation checks source semantics and known-work scaling/boundaries but has no independent clock cross-calibration.
- Several modeled terms did not change code or measured performance; FP/reduction categories were neutral and indexed/segmented coverage is limited.
- The suite is diverse but small, not broad application coverage. SPEC preparation has no target cycle results.
- Compiler binaries/build tree are not in Git. Rebuild from the pinned source/patch and verify recorded identities.
- Private FireSim manager/worker config, credentials, FPGA artifacts and exact platform checkout manifest must be restored by authorized owners.
- The full original host package lock, CHIA provider config and all raw UART/transport logs are absent. This does not authorize bypassing access controls.

Potential future work outside this completed deliverable includes repeated balanced samples, independent counter cross-calibration, resolving s122 and application-suite generalization under a newly authorized campaign.

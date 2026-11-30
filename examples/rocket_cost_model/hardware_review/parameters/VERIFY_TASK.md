# Independent verification requirements

User explicitly requested per-parameter analysis followed by other agents verifying it. Source-only review; no MCF/NAB timing justification, builds, hardware runs, worker/service/compiler edits. TASK.md gives source locations. Review assigned report group and MODEL_DRAFT.md against ORIGINAL GCC/HDL; reports are claims to challenge, not authoritative citations. Save a separate verifier report, do not overwrite specialist reports.

For each assigned field mark supported / needs qualification / incorrect / unresolved with exact source anchors and a concrete correction. Check default, active call chain, statement types, VLS/VLA reachability, body/prologue/epilogue, count/VF/LMUL accounting, actual hardware path, operation class, pipeline depth vs throughput/dependency latency, normalization and hidden additive costs.

Particular traps already identified:
- Native RVV gather/scatter IFNs charge estimated lanes times scalar_load/store, not named gather/scatter fields. Generic remapping alone is not reachability evidence.
- Per-field segment charge counts depend on conventional vs SLP path; do not generalize NF*p to all loads. Aligned kinds receive surcharge; unaligned kinds do not. Actual tuple/optab legality limits NF and EMUL; table branch alone doesn't prove VLS support.
- Segment transpose row intake/drain can be narrower than memory width. Validate batch sizes, element widths, load/store asymmetry and masks; local handshake counts are not full latency. Double-buffer overlap does not remove fill/drain startup.
- Element alignment differs from 16-byte packet alignment; strict alignment/optab legality differs from profitability.
- Transfer fields sum common + regmove, and vec_construct multiplies a sum by estimated lanes. Ordered reduction bodies can be charged as vec_to_scalar even though they contain an entire reduction. Direct .vx/.vf/.vi may absorb an estimated broadcast.
- Register-move hook includes four weights but IRA mode legality can prevent ordinary cross-file paths. Do not infer allocator effects just from existence of hook branches.
- Scalar costs can occur inside vector alternatives too; uniform scalar increases can affect both sides or reverse intended incentives.
- Resource bounds max vs summed latencies; no claims of dynamic workload bottlenecks or calibrated cycles from structure alone. A retained default is a control, not validation.

Finish with strongest defensible next compiler-model changes and any justified conditional numerical examples. Identify unsupported speculative conclusions even when every specialist agreed. No need to run tests because no code is being changed. Finalize to release slot when done.

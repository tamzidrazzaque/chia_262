# Target cycle and vector-completion audit

Status: source-backed ordering/completion analysis; per-kernel scaling and an independent FireSim counter cross-check remain open. No worker task was started.

## What the source establishes

At the recorded accepted Rocket/Saturn source pins, Rocket's `cycle` CSR maps to a 64-bit `WideCounter` clocked by `io.ungated_clock`; it increments when `!csr_stall`, except when `mcountinhibit.CY` is set. `csr_stall` is `reg_wfi || status.cease`. This is target core-cycle time, including ordinary pipeline and memory/vector stalls; it is not host elapsed time or simulator heartbeat. WFI/cease and explicit counter inhibition stop it.

The timed v2 harness orders each `rdcycle` with `fence iorw,iorw`. The RISC-V Zicsr specification classifies CSR reads as device input for FENCE and states that CSR accesses are otherwise not ordered against explicit memory accesses. Thus these fences establish the intended CSR/memory boundary.

There is also a Rocket/Saturn completion path: Rocket's `id_do_fence` stalls a FENCE while `id_vec_busy` is true; `id_vec_busy` includes vector `backend_busy` and vector trap-check busy. The accepted Saturn Rocket integration drives `backend_busy` from vector execution-unit activity, vector memory-interface inflight activity, and vector memory-unit activity. The vector backend busy signal covers outstanding sequencer/FU operations. Consequently the explicit fence at the end of each timed kernel block waits for outstanding vector arithmetic and memory work to drain before the following scalar result readback and stop-counter read. The measurement window therefore includes drain time.

The v2 benchmark then reads the last element from each result stream and consumes it through a volatile sink before reading the stop counter. Full-array oracle checks run before and after the timing block. The last-element read is not, by itself, an all-elements completion proof; the fence/vector-busy path supplies the completion wait, and the full-array oracle validates all results.

## What remains unproved

- Source correspondence to the synthesized accepted AGFI has not been independently recovered.
- The current DIV/REM scale gate measures a separate scalar `counter_work` loop, not each timed vector kernel. It cannot establish per-kernel scaling.
- No matched FireSim simulator-cycle or independent RTL cycle receipt has been compared to the same `rdcycle` interval.
- Warm-up, interrupt outliers, worker effects, and per-kernel 1x/2x/4x behavior still need direct characterization. Keep raw cycles; do not loosen the current validity rules.

The next narrow validation is a fixed, correctness-checked per-kernel scale sweep at 1x/2x/4x, with the same completion fence and full-array oracle, followed by one independent simulation-cycle cross-check if the existing runner exposes it without changing the accepted image. Retain counter-gate failures separately.

## Source records

Machine-readable identities and line references are in [`measurement-cycle-completion-audit-20261206.json`](measurement-cycle-completion-audit-20261206.json). The source is pinned to the recorded Chipyard/Rocket/Saturn revisions; this analysis does not establish netlist identity.

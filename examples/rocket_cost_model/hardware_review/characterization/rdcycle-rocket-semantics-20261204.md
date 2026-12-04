# `rdcycle` semantics and application wrapper audit — 2026-12-04

## Scope and result

This audit checks the accepted FireSim target's pinned RocketChip counter
implementation and the exact `cycle-exec` ELF used by the MCF sample-004
stages. It establishes what the counter counts. It does **not** certify the
current application timing boundary, because the wrapper ELF has no ordering
fences and the application guests panicked before producing a result.

## Pinned RocketChip source

The worker's platform lock pins `generators/rocket-chip` at
`55bcad0f59436de98ea510334121de8546b9e9d7`. The checked-out files have these
SHA-256 values:

| File | SHA-256 | Relevant lines |
| --- | --- | --- |
| `src/main/scala/rocket/CSR.scala` | `10fbf32035cf5eece8c802f16b189afbec824287cddc8b8f1218c1d8209ed61f` | 591–595, 712–732, 1162–1165 |
| `src/main/scala/tile/Core.scala` | `96ed0ad1045fdc7ddc91d963de94692006a6d3de1230d865bad5f8a6529b7882` | 148–150 |
| `src/main/scala/rocket/RocketCore.scala` | `2f88a01afa8da2a4dd9706e19a1707aeac4f1edbfc0d3659e8252de76b5ce243` | 416–419, 604–609, 704–769 |
| `src/main/scala/rocket/VectorUnit.scala` | `d272ab3bf71de5fc385bc8a17b9612e05fa3031fa3b0ae23b50efb5692b9a7d1` | interface declares backend busy, replay, and memory blocking signals |

`Core.scala` sets `enableCommitLog = false`. Accordingly, `CSR.scala` selects
`WideCounter(64, !io.csr_stall, inhibit=...)` clocked by `io.ungated_clock`,
not the `io.retire` counter used by the commit-log branch. `io.csr_stall` is
`reg_wfi || io.status.cease`; ordinary decode/scoreboard stalls, divider
stalls, data-cache misses, vector busy/replay, and vector-memory blocking do
not select the counter's `io.retire` path. The basic `cycle` CSR is read from
`reg_cycle` at line 731 (and `mcycle` at line 714). Thus, on active clocks this
is a core-cycle counter rather than an instruction-retirement counter, and
ordinary scalar/vector waiting cycles are included. The reset value of
`mcountinhibit` is zero at line 591; this source audit does not capture its
runtime value or prove that firmware never changed it.

RocketCore's vector path separately exposes backend/trap-check busy to decode,
replays a vector instruction when the execution unit is not ready, and
propagates vector memory block/replay signals through memory/writeback. This
supports that vector waits are real elapsed core cycles. It does not, by
itself, prove that an application measurement's ending CSR read is ordered
after every Saturn-side memory effect.

The RISC-V privileged architecture defines `mcycle` as counting processor
core clock cycles, distinct from `minstret` ([official privileged manual,
HPM section](https://docs.riscv.org/reference/isa/_attachments/riscv-privileged.pdf)).
The Zicsr specification classifies CSR reads as device input for `FENCE`; a
full `fence iorw,iorw` can order the CSR read with preceding and following
explicit memory/I/O operations ([official Zicsr specification](https://docs.riscv.org/reference/isa/unpriv/zicsr.html)).

## Exact application measurement wrapper

Both MCF sample-004 plans bind cycle wrapper SHA-256
`026a3c4f7abcbef4bf4b8f91f2ef263bde2572eb576a4e7a04f67d81e781dc00` and
protocol `riscv-rdcycle-process-v1`. The manager-side ELF disassembly, using
the platform-locked `riscv64-unknown-linux-gnu-objdump` (SHA-256
`f14d8a6bf541adac967a1d86365ea3d9a7ff9ee803738893825298b87c66e77a`), shows
bare `rdcycle` instructions at `0x10456` after the child's pipe close and at
`0x1050a` after `waitpid`; there is no `fence` adjacent to either read. The
checked C source `saturn_spec/cycle_exec.c` also uses `asm volatile("rdcycle")`
without a compiler `memory` clobber. Its source SHA-256 in this checkout is
`62d026e0c65dc1b485f0fb0c921c8193f473b55d4001f81ad3f9382d34ae95d8`; the
stage is bound to the ELF, not to this source hash.

The interval starts in the forked child just before `execvp` and ends in the
parent after `waitpid`. It includes process launch, system calls, Linux
scheduling and process-exit handling. It is not a pure MCF kernel interval.
The v1 ELF hash and disassembly are reproducible evidence that its boundaries
are not explicitly fenced; do not claim that the current wrapper proves
completion ordering for outstanding vector memory operations.

## Measurement decision

- The hardware counter's implementation is now source-grounded: `rdcycle`
  exposes the active Rocket cycle counter, not retired-instruction count.
- Existing kernel results remain exploratory. Their in-kernel contracts use
  their own fences/readbacks and cannot certify the separate process wrapper.
- Neither MCF sample-004 attempt produced outputs or cycle rows; no sample
  from them may enter CHIA feedback as application performance.
- Before a new application cycle stage, build a new fixed-hash wrapper
  protocol that places `fence iorw,iorw` and a compiler memory clobber around
  both CSR reads. Preserve v1 parsing for old receipts, but label new records
  distinctly. Validate the wrapper disassembly and 1x/2x/4x counter scaling
  on the accepted target before using application-cycle differences. Keep
  successful output hashes and clean shutdown as separate workload
  correctness/completion gates.

## Reproduction

The source was inspected read-only under the manager's worker-1 pinned
Chipyard root. Commands used:

```sh
git -C <worker1-chipyard>/generators/rocket-chip rev-parse HEAD
sha256sum <worker1-chipyard>/generators/rocket-chip/src/main/scala/rocket/{CSR,RocketCore,VectorUnit}.scala
sha256sum <worker1-chipyard>/generators/rocket-chip/src/main/scala/tile/Core.scala
<locked-riscv-objdump> -d <sample004-overlay>/root/saturn-spec/cycle-exec
```

No worker task, image, accepted artifact, or repository source tree was
modified for this audit.

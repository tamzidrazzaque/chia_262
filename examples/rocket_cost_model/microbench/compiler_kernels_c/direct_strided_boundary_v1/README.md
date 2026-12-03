# Direct-strided cost-boundary C probe v1

This short workload targets two compiler decisions already present in the
Saturn cost model:

- `direct_store_n8/n16/n32`: store one `uint32_t` every 1024 bytes.
- `rw176_n8/n16/n32`: load, add, and store `uint32_t` values at a 176-byte
  stride.

The profiles use the existing `riscv-saturn-direct-strided-issue-cost` and
`riscv-saturn-direct-strided-request-cost` GCC parameters. The fixed contract
and role hashes live in `../../generic_c_lane_v1/direct-strided-boundary-v1.json`.
Generated ELFs, vectorizer dumps, disassemblies, QEMU transcripts, and raw
hardware output belong outside Git.

## Local result

The matched GCC 15.1 build used one common benchmark object, `-O3`, static
linking, `-fno-lto`, scalable RVV semantics, and per-profile kernel objects.
All six profile builds passed the functional oracle under QEMU at VLEN=128 and
VLEN=256 (the probe also read back VLENB as 16 and 32 bytes respectively). QEMU `rdcycle` output is only protocol smoke data and is never
performance evidence.

The stock and `issue1` profile are byte-identical (ELF SHA-256
`6e991879…3f155d`), so `issue1` is recorded as a compile-time alias and is not a
separate hardware role. The five unique roles are scalar, stock, parent
(Saturn-tuned issue=0/request=1), request2 (issue=0/request=2), and request0
(issue=0/request=0).

Disassembly shows materially different compiler decisions:

| Kernel | Scalar | Stock / issue1 | Parent | Request2 | Request0 |
| --- | --- | --- | --- | --- | --- |
| 1024-byte store, N=8 | scalar | scalar | scalar | scalar | scalar |
| 1024-byte store, N=16,32 | scalar | scalar | scalar | scalar | `vsse32.v` vector loop |
| 176-byte load/add/store, N=8 | scalar | scalar | RVV strided load/add/store | scalar | RVV strided load/add/store |
| 176-byte load/add/store, N=16,32 | scalar | RVV strided load/add/store | RVV strided load/add/store | scalar | RVV strided load/add/store |

The N=16 and N=32 request0 store loops use VLA `vsetvli` and the 1024-byte
stride in `vsse32.v`; the 176-byte kernels use `vlse32.v`, `vadd.vv`, and
`vsse32.v`. This is a code-generation observation, not a prediction that the
new vectors are faster. The 1024-byte stores and 176-byte kernels are
sufficiently different access patterns that their measurements must remain
separate.

The private build-r4 output used for this record is
`/scratch/trazzaque/Corey/direct-strided-boundary-v1-build-r4-20261203`. Its
manifest SHA-256 is `2d504355f5816494aca82a23348276f906edc13b2c267b66006a0ca307782819`.
Each binary's identity is in the fixed JSON contract. The build script can
recreate the bundle using the existing Saturn GCC, QEMU user emulator, and
RISC-V runtime prefix; it does not access FireSim.

## Measurement protocol and limits

Each kernel receives 256 calls per raw sample and five alternating-order
raw/control trials. The `rdcycle` reads are surrounded by `fence iorw,iorw`;
return values are accumulated before the ending read, and touched and
untouched output elements are checked after every sample. Raw target cycles
are primary. Control subtraction is diagnostic only. The current fixed
contract explicitly says cycle-counter semantics are not independently
verified, so results are exploratory until compared with the existing
counter-scale control.

The benchmark reuses the same hot arrays across calls, so it measures a small,
cache-resident kernel plus call/loop overhead. It does not represent cold
memory, large working sets, or an application workload. Five samples per role
are an initial screen, not statistical confirmation. No hardware run has been
performed for this contract yet.

## Proposed hardware use

Run the five unique roles as one fixed batch only after fresh platform-bound
preflight, stage admission, and guest image verification. Use guest entry/role
markers to establish that the workload actually started and completed. If a
progress-diagnostic stage is needed, keep it separate from the timing batch;
its additional guest process perturbs execution. Do not retry a timed-out
stage unchanged.

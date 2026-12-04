# Direct-strided entry-cost 16: N=32 local check

This is the local code-generation and correctness check requested by CHIA's
Dec 4 follow-up proposal. It is not a performance measurement and does not
justify adopting coefficient 16.

The same GCC build and source family were compiled with direct-strided entry
costs 0, 8, and 16; issue stayed 0 and request stayed 1. The C corpus includes
stride-176 read-modify-write loops at N=24, 32, and 48, plus direct-store
negative controls at the same extents. The Saturn ELF was run under QEMU at
VLEN 128 and 256; all cases passed their value and touched/untouched memory
oracles for all three roles.

| Entry cost | `rw176_n24` | `rw176_n32` | `rw176_n48` | Direct-store controls |
|---:|---|---|---|---|
| 0 | Vector | Vector | Vector | Scalar |
| 8 | Scalar | Vector | Vector | Scalar |
| 16 | Scalar | Scalar | Scalar | Scalar |

The N=32 disassembly confirms the decision: entry 0 and 8 contain `vlse32.v`
and `vsse32.v`; entry 16 uses scalar `lw`/`sw` in the loop. This confirms
CHIA's local prediction that N=32 is sensitive to raising entry cost from 8
to 16. It also shows the threshold changes a meaningful compiler decision,
while the direct-store controls remain unchanged.

The exact ELF hashes, source/tool hashes, disassembly and dump hashes, and
QEMU output hashes are in the machine-readable record and its private scratch
summary. No hardware task was run. The existing target-cycle evidence is one
boot and has uncertified `rdcycle` semantics; repeatability and target scaling
remain required before any performance interpretation.

## Next experiment

Build a fixed, matched contract for parent/entry-8/entry-16 over N=24/32/48,
with scalar as a correctness/timing reference and direct-store kernels as
negative controls. Verify the candidate executables are distinct only where
expected, validate the same full oracle, and test counter scaling before using
the hardware measurements to retain or reject entry=16. Keep the coefficient
as a local proposal until that evidence exists.

# s114 long-stride / partial-tail discriminator v3

This correctness-only explicit-RVV probe covers the missing intersection in
the existing s114 diagnostics: the 1024-byte `vlse32.v` column stride together
with a partial vector tail. `DIM=256` and inner counts 40–47 make 40 the full
VLMAX8 control and exercise residual VL 1–7 at VLEN256. Each row operation is
checked against the full 256x256 scalar triangular-state oracle, and the guest
emits a marker before and after each count. No timing is collected.

The one fixed ELF passed the complete matrix under QEMU at VLEN128 and VLEN256.
This does not establish Saturn hardware correctness or explain the prior TSVC
simulation timeouts. A hardware failure here would localize the interaction
to this explicit sequence, not to a specific instruction. Only if hardware
reproduces should the next test hold the failing residue fixed and replace one
operation at a time (strided load, FP add, vector store); a fence control comes
last. The exact fixed contract is
[`s114-tail-sweep-v3.json`](../generic_c_lane_v1/s114-tail-sweep-v3.json).

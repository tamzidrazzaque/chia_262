# Integrated CHIA V1 DIV/REM cost-3 candidate

This is the first CHIA-generated numerical candidate against the explicit
Integrated CHIA V1 parent. The only profile delta is
`riscv-saturn-int-div-element-cost: 4 -> 3`; all other V1 parameters remain
unchanged. The proposal predicts a compiler profitability boundary on the
standalone N64 DIV/REM probe: vector u32, scalar u64. It does not claim a
hardware performance direction.

## Local evidence

- The standalone N64 parent and candidate ELFs reproduce prior identities:
  parent `c4c4a499…dc3128`, candidate `238596b0…4f9827`. Full pre/post QEMU
  correctness oracles pass. The QEMU counter-scale gate fails for both and
  suppresses timing, so these results provide compiler sensitivity and
  correctness only.
- A six-profile mixed kernel combines two 176-byte-stride loads, unsigned
  DIV/REM, and interleaved output. Parent and entry=8 generate the same VLA
  vector ELF; DIV-cost3, DIV-cost4, Integrated V1, and V1-div3 generate the
  same scalar ELF. The candidate lowers vector body estimates relative to V1
  but remains beyond every reported profitability boundary in this loop. The
  entry=8 charge appears in load prologue costs but does not alter emitted code
  in this case.
- All six mixed-kernel variants pass a full-array oracle built as a separate
  RV64GC object with external stock GCC and vectorization disabled. QEMU cycles
  are not used. No target timing exists.

See `profile.json`, the hash-bound proposal and evaluations in
`examples/rocket_cost_model/hardware_review/characterization/chia-integrated-v1-round1/`,
and `examples/rocket_cost_model/hardware_review/characterization/saturn-research-registry-v18.json`.
The candidate is proposed, not accepted. It is not eligible for promotion
until target correctness, valid repeated target measurements, mixed and
standalone interaction checks, and held-out evaluation pass.

# CHIA integrated proposal review (Dec 4, 2026)

## Proposal sequence

- `proposal-div-element4-20261204.json` (`saturn-proposal-20261204t072345z-9feb85bf`)
  selected `riscv-saturn-int-div-element-cost` 0→4. Its hash-bound N=8
  feedback packet assesses the prediction as inconclusive: exact parent and
  element4 codegen differ as expected, and the small-u32 DIV raw-cycle median
  falls from 536.195 to 163.148 cycles/call in one boot; a separate successful
  boot reproduces the ranking. `rdcycle` semantics remain uncertified and
  N=256 is incomplete with distribution confounding. This evidence does not
  calibrate a global element cost.
- `proposal-integrated-entry8-plus-div4-20261204.json`
  (`saturn-proposal-20261204t073559z-f3ea9b6f`) proposes entry=8 on top of the
  DIV candidate and requests four profiles.

## Review of the second proposal

The proposal correctly carries forward the DIV result's limits and cites the
local factorial. Its proposed four-profile hardware rerun is not informative:
the four local cells show that the direct-strided combined ELF is byte-
identical to entry-only, the DIV combined ELF is byte-identical to DIV-only,
and the reduction sentinel is unchanged. The target results already cover the
exact component ELFs. Since the kernels run in separate programs, comparing
these profiles again would neither reveal interaction nor provide a new
candidate measurement. Do not spend worker time on this duplicate matrix.

The proposal claims that the direct-strided term is additive with DIV, but
this is supported only as local composition across separate kernels, not as a
shared-loop hardware interaction. Its outcome expectation is also too strong:
the entry=8 timing is from one successful hot-cache boot and uses an
uncertified target cycle counter. The second entry attempt panicked before
workload entry and supplies no candidate data.

## Next discriminating experiment

Keep DIV/REM at its parent value. Add a new source identity with direct-strided
read/add/write kernels at N=24 and N=48; preserve a different stride/trip
combination as held out. For each tested entry coefficient, record exact GCC
prologue/body/scalar costs and mode-specific profitability threshold, ELF
hash, final vector/scalar decision, and QEMU oracle result. Select only
distinct, correct ELFs for a bounded target batch. The target's raw cycles
remain exploratory until `rdcycle` semantics are certified; do not subtract
control cycles to make a candidate look better or convert target cycles into
GCC units.

The new proposer feedback loader is a useful implementation milestone: it
accepts exact generic-C kernel/mode/trip selections, verifies receipt hashes,
distinct role ELFs, repeated sample IDs, passing counter-scale and post-oracle
gates, checks both roles' selected oracle checksum, recomputes median raw
cycles/call, and requires matching selected identities. It was extended for
the DIV/REM follow-up and does not yet accept the direct-entry result schema.
Focused proposer tests pass. Proposal generation still cannot edit model
profiles, build GCC, or launch hardware; a human-controlled implementation and
evaluation step remains explicit.

This is a substantive proposal-to-evaluation-feedback iteration, not yet a
successful new CHIA-derived model change. Do not mark the integrated model as
validated or the research campaign complete.

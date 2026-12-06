# DIV/REM operand-width confounder and next falsification

Date: 2026-12-02
Status: source-grounded hypothesis; not yet verified against the accepted AGFI

## Why this changes interpretation

The first generic-C DIV/REM pilot measured one successful boot. Its raw
N=8 medians showed vector DIV/REM at roughly 536 cycles per invocation, while
the existing scalar-control ELF measured about 162 cycles for the e32 single
DIV and 290 cycles for the e64 single DIV. Under element=3, several kernels
that changed from RVV DIV/REM to scalar DIV/REM moved close to the scalar
control. The e32 single and independent-pair kernels remained vectorized and
did not move. These are within-boot associations between code shape and
cycles, not confirmed speedups: the counter protocol has not been independently
validated, and the run has no between-boot replication.

A relevant configuration asymmetry exists in the available Chipyard source
snapshot, `f503763b0c702ac3c423e58d8cc9d0975796a8c2`:

- `generators/saturn/chipyard/SaturnConfigs.scala:33-37` builds
  `REFV256D128RocketConfig` with `WithNHugeCores(1)`.
- `generators/rocket-chip/src/main/scala/rocket/Configs.scala:23-29` gives
  that scalar Rocket tile `MulDivParams(..., divEarlyOut = true)`.
- `generators/saturn/src/main/scala/exu/int/IntegerDivide.scala:46-47`
  constructs Saturn's shared vector divider with
  `MulDivParams(mulUnroll = ..., ...)`; Rocket's `MulDivParams` defaults
  `divEarlyOut` to false (`generators/rocket-chip/src/main/scala/rocket/Multiplier.scala:32-37`).

This makes a plausible alternative explanation for the scalar/vector timing
gap: scalar Rocket division may use operand-dependent early termination,
while Saturn's vector DIV/REM path may perform fixed-width iterative service
per element. The test operands are narrow relative to their types: u32
dividends start near 100,000 (about 17 significant bits) and u64 dividends
near `0x100000001` (about 33 bits); divisors are small. Dependent chains also
make later dividends smaller. These inputs could disproportionately benefit
the scalar early-out path.

This is not yet a hardware fact. The source snapshot has not been proven to
be the exact RTL source used for the accepted AGFI, and the existing
`scalar-control` uses `rv64gc` with Rocket tune while the vector candidates
use `rv64gcv` with Saturn tune. The current evidence therefore does not
establish that scalar DIV is generally faster, that element=3 or 4 is
calibrated, or that a model should choose scalar code for other operand
distributions.

## Discriminating experiment

Prepare one correctness-gated generic-C batch with identical operation,
trip-count, compiler, target, and timing protocol, changing only the runtime
operand distribution:

1. **Small operands:** retain the current approximately 17-bit u32 and
   33-bit u64 dividend distribution.
2. **Full-width operands:** set high bits in the u32/u64 dividend and
   divisor while keeping all divisors nonzero. Freeze all input arrays and
   validate exact results before and after timing.

At N=8, compare parent (issue=1/element=0), element=3, element=4, and the
existing scalar reference for `u32_div_single`, `u32_rem_single`,
`u64_div_single`, and independent DIV pairs. Add an `rv64gcv` Saturn-tune
vectorization-disabled role if needed to isolate vectorizer selection from
target-option differences. Verify exact timed ELFs and disassembly. Since
input values are runtime data, kernel instruction streams should be identical
across operand distributions within each role; if not, treat that as a
confounder and explain it before comparing cycles.

Use N=256 as the new target holdout; N=128 was already included in local
compiler sensitivity screening. First screen N=256 locally for code shape and
correctness, then freeze its binaries before hardware timing. The signed
DIV/MOD GIMPLE hook is not guarded by operand signedness, so add at least a
local signed codegen/correctness screen before using this parameter as a
general compiler profile.

The early-out hypothesis predicts that moving from small to full-width
operands will increase scalar cycles more than vector cycles, narrowing or
reversing the scalar advantage. If scalar timings do not respond materially
to the wider operands, the hypothesis weakens; investigate other differences
such as mode choice, vector setup, operation completion, and counter semantics.
An element=4 scalarization that loses on full-width data would reject
distribution-independent adoption, even if it helps the original small-input
case.

## Measurement boundary and claims

The current timed wrapper surrounds `rdcycle` with `fence rw,rw`. The
[RISC-V unprivileged ISA specification](https://docs.riscv.org/reference/isa/_attachments/riscv-unprivileged.pdf#page=72)
classifies reads of the `cycle` CSR as device input for FENCE ordering and
directs software to include the applicable I/O ordering class when ordering
CSR and memory accesses. Thus the old wrapper's fences do not explicitly
order the CSR read against all memory operations. This does not prove the
existing in-order target reordered the benchmark, but counter
semantics/boundaries remain an open validation gate.

Use a corrected future wrapper that orders the cycle CSR and memory/device
accesses (for example, an appropriately scoped `fence iorw,iorw` around each
read), then verify the emitted instructions. Run an empty/control path and
known-work scaling checks in the same guest. Keep raw target cycles primary;
report control subtraction only as a diagnostic. A corrected wrapper creates
new ELF identities and must not be presented as an exact repeat of the
historical ELF run.

No coefficient should be selected from these one-boot measurements. The next
result should report whether the input-width hypothesis survives with a
validated cycle boundary, and how that outcome changes CHIA's proposal. The
current CHIA element=4 proposal is a provisional, small-operand numeric trial;
its full-width input holdout and signed-scope checks are still required.

## Dated correction: normalized MSB gap, not operand width (2026-12-06)

The prediction above that the scalar advantage should narrow on the full-width
fixture had the direction wrong. Keep it as historical reasoning; the exact
fixture and source audit support a different hypothesis.

Rocket's early-out behavior depends on the normalized dividend/divisor leading
bit gap and quotient class. The N=12 full-width fixture places dividend and
divisor at the same top-bit position, with divisor equal to or greater than
the dividend, so the quotient is generally zero or one. That is favorable to
the scalar Rocket divider's early-out. In the small fixture, the divisor has
far fewer significant bits than the dividend and the quotient has multiple
bits, leaving more recurrence work. The scalar/vector source asymmetry
therefore predicts a larger scalar advantage for this particular full-width
fixture, consistent with the two-sample raw median ratio of element-cost=4 to
parent: about 0.11 for full-width versus 0.35 for small operands.

This agreement is not proof of causality or a global coefficient: there was
one boot per worker, worker and order are confounded, source is not cryptographically
bound to the accepted AGFI, and per-kernel completion/scaling remains
uncertified. Future characterization should cross the normalized MSB gap and
quotient class directly, with width, signedness, dependency, and operation
held or varied explicitly. The corrected source audit and parameter record
are [`measurement and divider source audit`](characterization/measurement-and-divide-source-audit-20261207.md)
and [`integer statement costing`](parameters/int_stmt.md).

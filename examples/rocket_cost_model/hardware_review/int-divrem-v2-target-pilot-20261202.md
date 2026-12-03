# DIV/REM v2 target pilot (2026-12-02)

## Result

The v2 generic-C bundle ran on worker 2 and completed with clean shutdown.
All ten fixed ELF roles passed their pre/post correctness oracles and were
collected. The counter sanity gate passed for all N=8 roles and for four N=256
roles. The N=256 Saturn-tune scalar role measured only a 1.29x increase for
double the counter-work iterations, so it emitted no timing rows. Its
correctness result remains valid; its timing is absent. The complete
five-role N=256 matrix is therefore incomplete.

The other four N=256 roles (Rocket scalar, parent, element3, element4) each
passed the gate, contain 80 rows, have identical row schedules and matching
small/full-width oracle checksums. They form a valid **partial matched
subgroup** for comparisons among those roles. The adapter was updated to
preserve such a subgroup while explicitly marking the missing Saturn-scalar
control; it does not synthesize or accept rows for the failed role.

The N=8 raw per-call medians show a large within-boot difference in this
single pilot:

| Input class / operation | Parent raw cycles/call | Element3 raw cycles/call | Element4 raw cycles/call | Element4 vs parent |
|---|---:|---:|---:|---:|
| Small u32 DIV or REM | 536.2 | 536.2 | 163.1 | 3.29x faster; 69.6% fewer cycles |
| Small u64 DIV or REM | 536.2 | 291.1 | 291.1 | 1.84x faster; 45.7% fewer cycles |
| Full-width-class u32 DIV or REM | 536.2 | 536.2 | 63.1 | 8.50x faster; 88.2% fewer cycles |
| Full-width-class u64 DIV or REM | 536.2 | 63.1 | 63.1 | 8.50x faster; 88.2% fewer cycles |

These are five within-boot samples per case, each timing 512 function calls.
The same-tune scalar role is approximately equal to element4 for the audited
single-operation bodies. Element3 changes code shape and timing for u64 while
leaving the N=8 u32 loop vectorized; element4 additionally scalarizes u32.
This is evidence that the threshold has performance consequences, not merely
that vectorization reports change.

The N=256 partial matched subgroup also favors the scalarizing candidates:

| Input class / operation | Parent raw cycles/call | Element3 raw cycles/call | Element4 raw cycles/call |
|---|---:|---:|---:|
| Small u32 DIV | 17,251 | 17,393 | 6,633 |
| Small u64 DIV | 17,346 | 10,415 | 10,417 |
| Full-width-class u32 DIV | 17,251 | 17,251 | 2,842 |
| Full-width-class u64 DIV | 17,345 | 2,846 | 2,844 |

Full per-kernel raw/adjusted medians and ranges for every valid role are in
[`int-divrem-v2-worker2-pilot-20261202.json`](characterization/int-divrem-v2-worker2-pilot-20261202.json).
The exact private sample rows and UART remain on scratch, hash-bound by that
record. Control subtraction is diagnostic only: the empty-call path costs
about 6.1 cycles/call and does not change the observed ranking.

## Measurement quality and interpretation

The N=8 counter check measured 16,384 and 32,768 dependent scalar work
iterations at approximately 114,750 and 229,420 cycles, respectively. This
passes the broad 1.5–2.5x sanity band. It checks that `rdcycle` advances and
roughly follows executed work; it does not independently certify cycle
semantics or calibrate cycles per instruction. The result is still one boot
with five in-boot samples, not between-boot replication. Preserve the observed
outliers rather than dropping them; some cases had a single larger maximum.

The N=256 failed gate is not explained by compiler codegen. Independent
disassembly found both `counter_work` and its measurement wrapper
instruction-identical across all five role ELFs after address normalization,
with no vectorization or role-specific specialization. The cause of the 1.29x
ratio is unknown; it invalidates that role's rows but does not invalidate
other individually gated roles. This motivates preserving and analyzing
independently valid role groups rather than rejecting all cases when one
role's gate fails.

“Full-width-class” changes numerator and divisor ranges together, which also
changes quotient distributions. It is not an isolated dividend-width test.
The scalar/vector gap is consistent with the hypothesis that Rocket scalar
DIV/REM benefits from operand-dependent early termination while Saturn's
vector path has more fixed service demand, but the inspected Chipyard source
snapshot has not been tied to the accepted AGFI. Do not present that mechanism
as established.

The times include the function calls, timing wrapper, fences and final result
readback. They are not pure divider latency, instruction service cycles, or
GCC cost units. The target counter semantics remain marked unverified; this is
an exploratory performance result that justifies a controlled follow-up, not
a selected coefficient or confirmed general improvement.

## Compiler and CHIA feedback

The GCC cost trace and emitted code predict two different thresholds:

- At N=8, element3 retains an e32 RVV loop but scalarizes e64; element4
  scalarizes both. The measured e32 timing follows that boundary (no gain for
  element3, large gain for element4), while e64 scalarization is faster at
  element3 already.
- At N=256, element3 retains the parent's e32 loop body and scalarizes e64;
  element4 scalarizes both. The valid partial timing group follows the same
  qualitative pattern at the larger trip count.

This gives CHIA evidence for a possible width-dependent or operation-service
representation rather than blindly increasing one global element coefficient.
The next proposal must retain the failed N=256 scalar gate, the rootfs/boot
limitations, compiler/ELF identities, code-shape boundaries, all per-role raw
samples/ranges and the full-width-class confounder. It should challenge the
current element=4 proposal and propose a falsifiable follow-up. Do not use the
measurement-only proposal as an implemented `--prior-evaluation` parent, and
do not translate hardware cycles directly into GCC units.

## Concurrent guest panic evidence

The same v2 experiment produced distinct results on worker 1 and worker 2:
worker 1 panicked in Linux `S10mdev` before workload launch, while worker 2
completed. The two worker tasks used separate FireMarshal rootfs images (not
byte-identical guest images) but the same bundle and accepted bootbinary.
Worker 1's exact exception matches the older s116/MCF startup signature;
see [`SATURN_GUEST_PANIC_INVESTIGATION.md`](../SATURN_GUEST_PANIC_INVESTIGATION.md).
The failed attempt contributes no benchmark timing.

## Sample 003 repeat (2026-12-03)

The exact v2 bundle and all ten ELF hashes were reused in a fresh sample 003
stage on worker 2. The accepted AGFI, driver, bootbinary, base rootfs and
trigger helpers remained unchanged. Image verification, guest correctness,
post-timing oracles, clean shutdown and idle postflight passed. The sanitized
sample report is
[`int-divrem-v2-worker2-sample003-20261203.json`](characterization/int-divrem-v2-worker2-sample003-20261203.json);
its private UART and raw manager evidence remain outside Git.

All five N=8 roles passed the counter-scale gate and emitted 80 matched rows
each. The primary ranking reproduced the first pilot: for small u32 DIV,
parent and element3 medians are about 536.2 cycles/call, while element4 and
same-tune scalar are about 163.1; for small u64 DIV, parent is about 536.2 and
element3, element4 and scalar are about 291.1. Full-width-class input cases
also reproduce the earlier pattern. Across the selected cross-run medians,
the maximum relative difference is below 0.08%; this is useful repeatability
evidence for these exact ELFs and this harness, not a general performance
claim. Numerator, divisor and quotient distributions change together in the
full-width class.

N=256 is again partial, but this time `n256-element3` failed the independent
counter-scale gate (98,388 to 284,823 cycles for doubled work; 2.895x, outside
the broad acceptance band) and therefore emitted no timing rows. The other
four N=256 roles each have 80 valid rows and matching correctness checks.
Sample 001 had a different N=256 gate failure (`n256-saturn-scalar`); neither
failed role contributes timing. This per-role variation means the N=256 matrix
is not a stable basis for model calibration. The N=8 repeat is enough to
close the measurement-only repeatability question and move to another
mechanism, but it does not select a global DIV/REM coefficient. `rdcycle`
semantics remain unverified, and control subtraction remains diagnostic.

# Direct-strided vector-loop entry cost (candidate v1)

This experimental GCC change adds a Saturn-only, separately tunable one-time
cost per supported direct-strided load/store to GCC's existing vector prologue
bucket. It does not change the existing per-estimated-lane request or per-body
issue terms. The new parameter defaults to zero, so the compiler's default
behavior is unchanged. Ordinary Rocket's hook returns zero for this category.

## Motivation and falsifiable prediction

A one-boot, correctness-passing target screen of nine tiny FP32 C kernels found
a repeatable crossover at N=8/16 versus N=32 for both byte strides 64 and 512,
with one load and with two loads at stride 64. Saturn parent vector code was
slower than scalar at N=8/16 and faster at N=32. Raising the recurring request
coefficient to 2 made all nine kernels scalar, including N=32 where the parent
vector version won. See the sanitized record
`../../hardware_review/characterization/direct-strided-generalization-v1-worker1-sample001-20261204.json`.
Those target cycles are exploratory; `rdcycle` semantics are not certified.

## Local screening result

The matched GCC 15.1 rebuild added an independently tunable per-stream
prologue coefficient and screened values 0, 1, 2, 4, and 8 with request=1 and
issue=0 held fixed. The fixed corpus spans byte strides 64 and 512, N=8/16/32,
and one or two strided loads. Exact vectorizer traces, ELF identities,
disassembly classifications, and QEMU correctness are in
[`direct-strided-entry-v1-local-screen.json`](../../hardware_review/characterization/direct-strided-entry-v1-local-screen.json).

The final linked ELFs show a useful sensitivity curve:

| Entry coefficient | N=8 | N=16 | N=32 | Distinct ELF? |
| ---: | --- | --- | --- | --- |
| 0 (parent) | vector | vector | vector | yes |
| 1 | vector | vector | vector | no, byte-identical to parent |
| 2 | one-load kernels scalar; two-load vector | vector | vector | yes |
| 4 | one-load and two-load kernels scalar at N=8 | vector | vector | yes |
| 8 | scalar for all nine N=8/16 cases | vector for all three N=32 cases | yes |

Thus coefficient 8 is the smallest tested value that moves every N=8/16
kernel to scalar while retaining vector code for every N=32 kernel. This
matches the direction of the prior one-boot target data: scalar code won the
N=8/16 cases, while the vector parent won N=32. It is a candidate selected on
those same cases, not a held-out validation result or confirmed improvement.
The compiler's dumps report multiple candidate vector modes and therefore
multiple thresholds; the final ELF, rather than a cherry-picked threshold
line, establishes the decision. The added term is charged once per
direct-strided load/store statement in GCC's vector prologue. It is a GCC
cost-unit hypothesis and is not converted from Saturn cycles or claimed to be
a literal hardware launch latency.

The current nine cases establish that the hook is reachable and that a shared
coefficient can reproduce this particular compiler-decision boundary. They do
not establish generality. A fresh target pilot should compare scalar, stock,
parent, and distinct sensitivity candidates under the fixed manifest; raw
cycles remain primary, and the existing `rdcycle` semantics caveat applies.
Reserve new trip counts/access patterns as held-out tests. Reject or revise
the model if entry=8 harms those cases or fails to predict useful compiler
decisions. Keep the entry term independent from request and issue costs to
avoid folding per-iteration demand into startup.

## Scope and validation

The patch adds two vectorizer cost categories and the
`riscv-saturn-direct-strided-entry-cost` parameter (range 0–64, default 0).
The direct-strided gather/scatter path records one load/store entry event in
`vect_prologue`; all existing request and issue events remain in `vect_body`.
The RISC-V backend gates the entry coefficient through the existing native
Saturn gather/scatter cost predicate. ISA flags, scalable vector semantics,
Rocket costing, and generated instructions are unchanged except for decisions
made by the profitability model.

This is a proposed structural mechanism, not yet a validated performance
improvement. The source patch was developed against the configured GCC 15.1
source tree used by the Saturn profile build. A fresh matched GCC build,
cost-trace inspection, final-ELF comparison, and QEMU correctness screen are
complete for the nine-case exploratory corpus; target-cycle comparison and
held-out generalization remain outstanding before acceptance.

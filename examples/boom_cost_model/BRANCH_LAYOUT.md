# Bounded branch and layout experiments

The `branch-layout` family holds the confirmed Exchange2 ordinary-unroll
anchor's costs, move costs, pressure policy, ISA, ABI and hardware fixed. Its
nine profiles are that control and eight isolated treatments:

| Treatment | Target default |
| --- | --- |
| If-conversion instruction cap | 5 or 20 |
| Unpredictable if-conversion cost | 72 or 192 RTX cost units |
| Loop alignment | `16` or `32` |
| Function alignment | `16` or `32` |

Alignment permits at most 15 or 31 padding bytes. These are compiler policy
hypotheses, not measured hardware latencies. Initial profiles are deterministic
and are not attributed to the LLM. The existing bounded proposal validator
allows nine seeds only for this family. There are no feedback slots in this
first tranche.

The pinned GCC default noce hook uses the cost parameters only when their
explicit-option bits are set. Otherwise the unpredictable budget is
`BRANCH_COST * COSTS_N_INSNS(3)`, or 144 RTX units at branch cost 12; the
predictable budget is 24. Merely assigning the parameter's storage does not
implement a target default. The experimental BOOM hook changes only the
unpredictable case without an explicit parameter. Rocket, predictable branches
and explicit parameters retain their behavior. Historical policy fragments
and compiler identities remain unchanged. The new hook's hash participates in
its immutable compiler key.

Before SPEC preparation, each actual compiler verifies effective options,
Rocket defaults and explicit overrides. Hook variants compile probes and inspect
actual if-conversion dumps for BOOM, Rocket and explicit predictable/unpredictable
parameters. Alignment variants must emit the requested bounded assembly
directives, including explicit and disabled options in the assembly itself.
Source-level tests alone do not satisfy these checks. Compiler
modules travel to workers by value; source rendering accepts the validated
cost/scheduling text rather than requiring a locally installed experimental
module on the worker.

The example also ships its build node, image composer and artifact definitions
by value as a group. Older installed workers use an earlier output format
without permission metadata; mixing a current build method with those old
helpers fails during workload preparation. Serialization regression tests and
live worker probes verify collection and executable overlay permissions before
an inspected recovery. Failed run directories remain preserved.
Remote QEMU/FPGA stages enforce the transported loopback guard. The guard and
manager status helpers travel by value so their installed-module versions do
not determine which checks execute.

The original design proposed `16:8`/`32:8` with at most seven padding bytes.
Real compiler probes showed that the pinned RISC-V backend emits `ASM_OUTPUT_ALIGN`
without max-skip support, and a direct assembler probe with relaxation retained
14 padding bytes despite a seven-byte limit. Those settings were rejected
before hardware measurements. The supported full alignments above are the
revised treatments; padding and resulting footprint must be considered when
interpreting a timing. A fixed 4096-iteration probe keeps a hot backedge after
unrolling, so the loop alignment check actually exercises its heuristic.

Existing QEMU test execution, native SPEC validation, archive and compiler
hashes, exact executable deduplication and repeated train confirmation still
apply. Duplicate executable bytes are skipped without inventing a timing.
Held-out reference inputs never enter proposal feedback.

Set private supervisor settings `review_after_family` to `branch-layout` for
the bounded tranche. After completion, any due held-out validation finishes,
then the supervisor records `awaiting-tranche-review` and exits before planning
another round. The watchdog reports `review-required` and preserves that review
point. Choosing the next family requires interpreting the completed evidence.

The 8% throughput objective means train at most `82.11 / 1.08 = 76.0278`
seconds and reference at most `919.62 / 1.08 = 851.50` seconds against those
historical controls. Final acceptance needs fresh paired controls on both
physical workers; historical times are screening targets. This is partial-suite
research, not an official SPEC score, and the target is not a promised result.

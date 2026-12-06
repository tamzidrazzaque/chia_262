# Saturn campaign on CHIA

The repository already contains the reusable CHIA preparation graph in
[`roles_123_chia.py`](roles_123_chia.py). It uses `ChiaFunction`/Ray to run
immutable compiler construction, SPEC validation, QEMU correctness checks, and
RVV ELF audits. That graph is the preparation side of the Saturn experiment;
it should be reused rather than duplicated in shell hooks.

## Latest DIV/REM feedback (2026-12-07)

The local N64–N4096 code-generation screen is now in research-registry v10 and
must inform the next CHIA proposal. With the exact saved compiler, element
cost 0/1/2 keeps u32/u64 DIV/REM vectorized; cost 3 keeps u32 vectorized but
scalarizes u64; cost 4 scalarizes both widths at every tested trip count,
including N=4096. QEMU checks cover only the N64 and N4096 c=0/3/4 cells; there
is no target timing. This indicates the current operation penalty does not
recover vectorization with longer N in the selected C probe, but it does not
show scalar wins on hardware. A substantive next proposal should explain how
scalar and vector divider service are represented, predict width-specific
decision boundaries, and select a long-trip target comparison that can
falsify the prediction. Do not turn the local result into a global coefficient
or an arbitrary trip-count cutoff.

## Ownership boundary

CHIA should own:

* compiler-worker placement and content-addressed GCC snapshots;
* role-1/role-2/role-3 SPEC builds and independent output validation;
* QEMU correctness screening and RVV instruction audits;
* FireMarshal artifact creation and workload identity/fingerprinting;
* bounded proposal history, retries, resource locks, and resumable progress.

The only Saturn-specific adapter should be a CHIA task with the
`firesim_fpga` resource that accepts a validated `FireMarshalArtifact`, transfers
it to the already admitted Saturn manager, invokes its native manager wrapper,
and returns the sanitized cycle receipt. It must not rebuild the driver, image,
compiler, or SPEC source.

## Migration sequence

1. Run `roles_123_chia.py` inside the pinned CHIA/Ray environment and verify its
   private role artifacts for `605.mcf_s`.
2. Replace the current `saturn_prepare_hook.py` compiler/SPEC portion with that
   graph. Keep the existing manifest, ELF identity, and exact-output gates.
3. Implement the Saturn F2 task as the one CHIA resource boundary described
   above, reusing the existing manager-side `saturn_measure_hook.py` only as a
   temporary transport implementation.
4. Move the controller to the BOOM campaign pattern: one producer prepares the
   next candidate while one Saturn F2 consumer measures the current candidate.
5. Keep proposal generation separate. The existing deterministic proposer can
   be replaced by `ClaudeCodeLLM` (matching the BOOM branch) or an OpenAI
   Responses/Agents backend; neither proposal backend gets shell or manager
   access.

## Environment gate

This graph must run in the CHIA worker environment with Ray and the configured
resource labels. The repository shell Python currently lacks Ray, so running
the graph from the local research shell is intentionally rejected rather than
silently falling back to a second infrastructure implementation.

A follow-up CHIA proposal consumed the December 2 DIV/REM v2 target pilot
through a hash-bound supplemental packet. It selected a measurement-only
intervention because cycle-counter semantics remain unverified and the result
is one successful boot. The review requires comparison against both the neutral
parent and element3, and treats N=256 only as a four-role subgroup after the
Saturn-scalar counter gate failed. See
[`hardware_review/characterization/int-divrem-element4-followup-20261202/proposal-review-v3.md`](hardware_review/characterization/int-divrem-element4-followup-20261202/proposal-review-v3.md).
This is evidence-aware proposal generation, not yet an implementation or
hardware-backed optimization iteration.

The pilot does support a **conditional compiler/performance hypothesis** for
the next CHIA reasoning step: element=4 adds a code-generation change beyond
element=3 for N=8 e32 DIV/REM (it scalarizes the loop), and that code shape is
substantially faster in the one successful boot. For e64, element=3 already
scalarizes and is faster than the vector parent; at N=256 the valid partial
subgroup shows the same qualitative codegen/performance boundary. This does
not calibrate element=4 or establish a general vector-divide penalty: input
distributions change together, counter semantics are not fully validated,
N=256 lacks the Saturn-scalar timing role, and there is only one boot.

The next CHIA packet should therefore evaluate the *decision boundary* against
both parent and element=3 per exact kernel, width, trip count, and distribution.
It should compare competing explanations (vector element service is
underpriced; scalar early-out/distribution dominates; or loop/mode shape drives
the difference) and state which new measurement would distinguish them. Do
not just request a global element-cost increase, translate cycles into GCC
units, or treat the existing measurement-only proposal as an implemented
parent evaluation. This lets CHIA reason from the measured pattern without
claiming that the numerical model has already been revised.

The current shell controller remains active only as a bounded transition path
while this CHIA campaign is validated. It must not be used concurrently with a
CHIA F2 controller on the same worker.

## Implemented scheduling adapter

`saturn_chia_tasks.py` exposes preparation on `riscv_build` and manager transport
on a singleton `saturn_manager` resource, with automatic retries disabled. It
connects to an existing Ray cluster only. Workers must share the private work
directory and have worker-local SATURN environment configuration. Substitute
these commands for the controller hooks after provisioning those resources:

```text
python -m examples.rocket_cost_model.saturn_chia_tasks prepare
python -m examples.rocket_cost_model.saturn_chia_tasks measure
```

This first adapter reuses the admitted preparation/transport implementations;
it does not yet provide BOOM's producer/consumer overlap or full artifact
transport. Do not describe the migration as complete until a real Chia task
has passed on the configured workers. `chia.models.codex.CodexLLM` is already
available; the proposal-only mode below reuses it.

## Evidence-bound cost-model proposal lane

`saturn_structural_proposer.py` is a separate, proposal-only lane. It validates
the checked-in V3 record and patch/local-validation hash bindings, sends the sanitized V3
record to CHIA's existing tool-free Codex backend, restricts model citations
to evidence already present in that record, and validates the resulting
proposal with `saturn_structural_proposal.schema.json`. The proposal must state
whether its intervention is `structural` (changes the cost representation or a
reachable cost consumer), `numeric` (changes existing coefficient values), or
`measurement-only` (collects evidence without selecting model values). It
writes a private proposal record with all implementation gates set to
`not-run`. It does not edit the numeric candidate queue, build a compiler, or
dispatch a manager task.

When the proposal fails evidence-index, registry, or schema validation after
the model response has been generated, the raw parsed draft is now preserved
as a separate mode-0600 rejection record inside the mode-0700 proposal output
directory. Rejected drafts are never promoted to accepted proposal records.
This keeps duplicate and invalid CHIA behavior available for later feedback
without weakening registry validation. The rejection record binds the draft
digest, model name, validation error, and evidence hashes.

An optional `--supplemental-evidence-manifest` can add hash-pinned JSON from
the checked-in `hardware_review/characterization/` subtree to the proposal
packet. The manifest itself and each artifact are recorded by SHA-256 in the
proposal's reasoning bindings, and selected artifacts are attached to its
evidence list. The loader rejects absolute/traversal paths, symlinks, files
outside that subtree, non-JSON files, inputs over 16 KiB per manifest / 64 KiB
per artifact / 128 KiB total, and hash mismatches.
Without this option, proposal generation retains the V3-only evidence packet.
For example, the int-divrem characterization manifest is
`examples/rocket_cost_model/hardware_review/characterization/int-divrem-v1/proposal-evidence.json`.

Use `--research-registry` for subsequent proposals. The latest registry
`hardware_review/characterization/saturn-research-registry-v2.json` records
tested mechanisms, exact numeric settings, code-generation outcomes, negative
results, and SHA-256-bound evidence references. Registry-backed proposals must
classify themselves as `new`, `refinement`, `generalization`, `replication`, or
`revisit`, provide a canonical `mechanism_key`, and explain how the proposal
relates to earlier registry entries. The validator blocks a known mechanism
key or exact numeric setting from being mislabeled as new and checks curated
mechanism-specific aliases. Repeated work remains allowed when explicitly
justified and connected to new evidence. The registry digest is preserved in
the proposal's reasoning history and the classification is stored as a
structured proposal field. This is a conservative duplicate check rather than
a general semantic-understanding system; new aliases and mechanism keys still
require review.

```text
python -m examples.rocket_cost_model.saturn_structural_proposer \
  --seed-record examples/rocket_cost_model/candidates/saturn-vlen256-indexed-memory-v3/structural-proposal.json \
  --out-dir /private/path/saturn-structural-proposals \
  --supplemental-evidence-manifest examples/rocket_cost_model/hardware_review/characterization/int-divrem-v1/proposal-evidence.json \
  --research-registry examples/rocket_cost_model/hardware_review/characterization/saturn-research-registry-v2.json
```

Review the generated record and source hypothesis before any implementation;
the output directory must be dedicated, private, and named
`saturn-structural-proposals`. The adapter checks the destination before
calling Codex and rejects numeric queue markers (`.feedback.lock`,
`.feedback-journal.state`, `progress.json`) and JSON profiles with numeric
candidate fields; unreadable JSON also fails closed. It checks the supplied
reviewed record and files, including agreement of compiler hash strings across
local validation and audit evidence. It does not
independently rebuild the compiler or re-prove binary provenance. Proposal
generation does not authorize a build or hardware measurement. The existing
numeric feedback controller remains independent.

The proposal lane also accepts an optional `--prior-evaluation` JSON
packet for a reviewed proposal that already has an implementation patch. This
is a bounded follow-up path: it binds the evaluation to the exact proposal and
patch hashes, requires GCC trace and codegen evidence, correctness status,
selected baseline/candidate roles, and hash-verified cycle receipts. The model
must assess the previous prediction as confirmed, refuted, or inconclusive and
explain how that outcome motivates its next hypothesis. SPEC receipts retain
their cycle-wrapper and workload identity checks. Generic-C receipts may name
one exact kernel, mode and trip count; the loader then recomputes median raw
cycles per call from at least three unique, correctly gated rows, validates
the post-timing oracle/checksum and exact role ELF, and compares the selected
identity across baseline and candidate. A failed counter-scale gate or oracle
cannot become performance feedback. The generic schema still does not expose
input ID, platform digest, or wrapper digest, so those finer identities are
recorded as limitations rather than inferred. This remains proposal
generation only: it does not apply patches, tune coefficients, build, or
dispatch hardware, and is not an autonomous optimization loop.

One proposal-only model call has completed using the existing
Python/Ray/CHIA environment and
the hash-bound `memory-scalar-v1/proposal-evidence.json` manifest. The resulting
`gpt-6-sol` indexed setup/request proposal is preserved with a review under
`hardware_review/characterization/memory-scalar-v1/`. The review narrows
“active elements” to estimated compiler lanes (`cnunits`) and keeps direct-
strided costing separate. Proposal generation did not build, queue, or dispatch
anything. The call does not establish a repeated autonomous producer loop or a
CHIA compiler/hardware campaign; those still require their separate runtime
and task gates. Do not add an ad hoc host dependency or treat proposal
generation as build/measurement approval.

A second proposal-only Codex call used the accepted-target e32/176-byte-stride
hardware result through
`hardware_review/characterization/nab-stride176-v1/proposal-evidence.json`.
It ran with Python 3.10.19, Ray 2.54.0, Codex CLI 0.160.0, and `gpt-6-sol`
at high reasoning effort.
The generated direct-strided route-cost hypothesis and independent review are
preserved beside the machine-readable result. The review corrects the model's
runtime-VL phrasing: GCC sees compile-time estimated lanes (`cnunits`), not the
microbenchmark's actual VL1/2/4. It also distinguishes a per-vector-body
operation term from one-time loop setup. The proposal remains unimplemented;
all validation gates are `not-run`, and no queue or hardware task was changed.

A third proposal-only call used `gpt-6-sol` with the s114 issue/request
sensitivity and prior duplicate-proposal review in its evidence manifest.
CHIA proposed a cross-kernel coefficient screen, correctly avoiding a new-term
claim, but the generated record was incorrectly labeled `structural` by the
adapter. Independent review verified its cited hashes and cost arithmetic and
recommended treating it as numeric calibration with limited new information:
the stride-176 boundary is already screened and no target performance is
established. Preserve the generated record and review at
`hardware_review/characterization/tsvc-s114-followup/`; the local adapter now
requires an explicit `structural`, `numeric`, or `measurement-only` class and
stores that class rather than hardcoding it. This is not a structural
optimization or performance result. Do not repeat the proposed profile screen
until its information gain beyond existing screens is made explicit.

## Integrated proposal and evaluation feedback (Dec 4, 2026)

CHIA first evaluated the N=8 DIV element=4 change against its parent. The
hash-bound feedback record selects `u32_div_single`, small operands, N=8, and
the exact parent/element4 ELFs. Its five-sample medians are 536.195 and 163.148
raw target cycles per call. A second successful boot reproduced the main N=8
ranking. CHIA assessed its prediction as inconclusive because `rdcycle`
semantics are not certified and N=256 is incomplete; input-width and operand
distribution effects also co-vary. Do not interpret the cycle ratio as a GCC
cost-unit ratio or use it to set a global DIV coefficient.

The follow-up proposed entry=8 on top of element=4 and requested a four-profile
hardware factorial. The local factorial record shows the direct-strided
combined ELF is byte-identical to entry-only and the DIV combined ELF is
byte-identical to DIV-only; the reduction sentinel is unchanged. Since these
mechanisms are evaluated in separate kernels, the existing hardware results
already cover those exact executable variants. Repeating all four profiles
would add no interaction evidence. Record this as a CHIA experiment-design
correction: next proposals must list role ELF hashes and explain expected
information gain before allocating hardware.

The coordinator kept the integrated profile experimental and rejected a
default promotion. The next candidate should hold DIV/REM fixed, use a new
direct-strided source/trip boundary, and require a per-kernel GCC trace that
predicts which coefficient values cross profitability. Reserve a separate
stride or trip count as held-out validation. The second direct-entry attempt
panicked in Linux before workload entry; preserve it as a boot failure, not a
candidate-performance failure. This is one evidence-bound proposal/feedback
cycle, but not yet an implemented, held-out hardware-confirmed improvement or
an autonomous optimization loop.

## Direct-strided repeat feedback (Dec 3, 2026)

The `direct-strided-boundary-v1` request-cost 1→2 proposal was evaluated on
the same fixed short C batch in two independent FireSim boots. Both passed
correctness, the VLEN256 probe, all five roles, and clean shutdown. At
`rw176_n16`, the worker2 sample002 request2 median was 18,970 target cycles
per 256 calls versus 42,171 for the parent request1 vector implementation.
The two-boot report shows the same direction at N=8 and N=32, with request2
matching scalar controls. These results confirm the proposal's bounded
prediction on the tested hot-cache kernels; they do not select a global
coefficient or establish application performance. `rdcycle` semantics remain
uncertified, and cycles were not mapped into GCC cost units.

The validated prior-evaluation packet and role receipts are in
`hardware_review/characterization/direct-strided-boundary-v1/chia-followup-run-20261203/`.
The supplemental hash-bound evidence manifest is
`.../chia-followup-evidence-20261203.json`. The existing `gpt-6-sol` proposer
assessed proposal `saturn-proposal-20261203t201251z-b0561648` as confirmed and
generated
`hardware_review/characterization/direct-strided-boundary-v1/chia-followup-proposal-20261203.json`
(`saturn-proposal-20261203t205152z-b6917639`, SHA-256
`835f0f06b37c35513914b2cc3dbe09569d7e0261d64e342f134af322d795337b`). The
new proposal is measurement-only and recommends obtaining valid s114/s2102
results before broadening the memory-cost conclusion. It makes no compiler
change and queues no task. Because full TSVC runs previously consumed hours
without recorded workload results, defer that proposal until short, bounded C
screens cover a held-out stride/trip case and at least one additional
mechanism. The earlier timeouts remain unknown outcomes, not candidate
failures.

## s2102 store-request target feedback (Dec 5, 2026)

The exact parent/store-request0 portable s2102 pair completed one worker-1
boot with matching full-array oracle `acd96c78c2c8fb25`; reported cycles were
197,276,028 and 38,018,730. This is a promising 5.19x one-boot contrast, but
the pilot had no scale/completion gate, reversed order, or independent-boot
repeat. The result is exploratory and cannot calibrate a GCC cost unit or
justify a global coefficient.

The first follow-up response repeated the already tested store-only split.
After that proposal was included in the hash-bound feedback packet, CHIA
proposed a distinct structural hypothesis: represent store-request demand
common to scalar and vector alternatives while retaining the request cost in
absolute accounting. This is falsifiable and potentially reachable at the
observed GCC boundary, where the parent charges eight store-request units at
estimated VF 8 and compares vector body cost 8 against scalar iteration cost
1. However, equal request counts do not establish Saturn service rate,
latency, or queueing, and a cancellation could double-count or erase a real
path difference. Review permits only a local GCC trace/prototype with explicit
load/indexed negative controls; no patch or hardware run is authorized by this
proposal. The target result, both CHIA responses, evidence manifest, and review
are hash-bound under
`hardware_review/characterization/s2102-store-request-pilot-20261205/`.

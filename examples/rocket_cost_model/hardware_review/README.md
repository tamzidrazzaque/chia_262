# Rocket/Saturn hardware understanding trial

The [current implementation plan](../SATURN_COST_MODEL_PLAN.md) applies these
findings to one controlled compiler experiment on the existing Saturn image.

**Current goal:** optimize GCC costing for the existing accepted
`FireSimREFV256D128RocketConfig` image (one Rocket core, VLEN256/DLEN128),
keeping its image, matching driver and resolved hardware configuration fixed.
Hardware reconfiguration and new FPGA builds are outside this goal.
See [the canonical experiment goal](../VECTOR_PLAN.md).

Start with the [reviewed conclusions](parameters/CONCLUSIONS.md), [28-parameter index](parameters/README.md), and [pinned source guide](SOURCES.md). The six reports below preserve the initial hardware investigation; the later parameter review incorporates independent corrections.

Date: November 29, 2026. Six focused agent reviews, followed by primary-agent synthesis and spot checks. Read-only investigation: no builds, hardware runs, worker changes, or experiment-controller changes.

## Scope and evidence

Target: accepted FireSimREFV256D128RocketConfig, not the earlier MINV128D64 smoke configuration. Local clean Saturn and Rocket sources match the recorded revisions:

- Saturn: dfe75de2a8868d51d42c20612821431a9fcf645e.
- Rocket: 55bcad0f59436de98ea510334121de8546b9e9d7.
- Accepted Chipyard source: 19a07f6b8d4d1db81f5561d9aeceb2cdc43407fe. Local outer checkout is the later catalog publication, with modified/uninitialized dependencies. Relevant wrapper files were compared to the accepted source; this does not certify the entire local checkout.

Source root: `<chipyard-source>`.

These reports establish source-derived resource limits and testable hypotheses. They do not establish the dynamic bottleneck of MCF or NAB. The original FPGA builder archive was not independently recovered. Exact synthesized inclusive-L2 parameters and effective runtime memory timing remain incompletely verified.

## Detailed reviews

1. [Configuration and provenance](config.md)
2. [Scalar pipeline and integration](scalar.md)
3. [Vector execution units](vector-execution.md)
4. [Register file and scheduling](register-scheduling.md)
5. [Memory system](memory.md)
6. [Compiler implications and trial methodology](compiler-implications.md)

## Current structural follow-ups (Dec 2, 2026)

The current campaign continues beyond the initial 28-parameter review. The
latest evidence-grounded composition and compiler-screen proposal is
[`composition-and-open-hypotheses-20261202.md`](composition-and-open-hypotheses-20261202.md).
Independent source reviews cover [iterative DIV/REM costing](int-divrem-cost-review-20261202.md),
[reduction phases and extraction](reduction-cost-research-20261202.md), and
[segmented memory costing](memory-segmented-cost-research-20261202.md). These
reports propose local compiler experiments and their falsifiers; none claims
new target performance. The current [TSVC compiler opportunity ranking](compiler-opportunities-20261202.md)
puts correctness-ready s2102, s114, and s31111 code-shape contrasts ahead of
the likely dormant s122 tail. See the live
[coordination state](../SATURN_COORDINATION.md) for hardware availability.

## Findings that change our approach

### The resource map is more informative than widths

VLEN256, DLEN128 and ELEN64 are useful facts, but execution depends on instruction classes. Ordinary full LMUL1 operations sequence two groups. REF has separate integer and FP sequencers fed by one shared three-entry execution FIFO. Integer multiply belongs to the FP sequencing path. FP add/multiply/FMA share an FMA implementation. Vector integer divide and FP divide/sqrt are elementwise iterative operations.

Implication: associate instructions with queues, sequencers, functional units, operand ports and result paths. Distinguish pipeline depth, initiation interval, instruction occupancy and end-to-end latency.

### Dependencies and register ports constrain arithmetic

The vector register file has four banks, each with three data-read port classes, a mask-read path, and one write port. Request classes and bank mappings can create contention despite spare aggregate bandwidth. Pipelined writes reserve future bank slots. Chaining goes through the VRF at element-group granularity. A sequencer processes one instruction at a time; chaining does not provide unrestricted overlap among its own instructions.

Implication: cost proposals need generated instruction order, register grouping, dependencies, masks and spills. Larger LMUL may amortize frontend work and hide latency, but can reduce available independent register groups and cause spills.

### Scalar instruction supply and synchronization matter

Rocket is single decode/retire. Frequent vector configuration changes introduce hazards. Scalar MulDiv is iterative with early out in this configuration. Vector-produced scalar results use shared result paths and can stall dependent scalar instructions. Vector checking and ordering constrain scalar/vector overlap.

Implication: count setup/control instructions and scalar critical dependencies in relevant loops. Static RVV counts alone do not establish useful vector acceleration.

### Active memory routing differs from apparent capability

The pinned integration includes an L1 adapter but routes vector loads/stores through TileLink, bypassing scalar L1. Generic eight-port scatter-gather parameters do not imply eight active gather ports: Rocket does not instantiate the specialized SGTCM path.

Ordinary nonsegmented strided/indexed accesses advance one element per request, unlike contiguous accesses that can consume a full 16-byte group. A 32-bit element can consume four useful bytes from a 16-byte TL read; this is an interface efficiency observation, not a measured DRAM traffic or slowdown ratio. Non-unit accesses also invoke iterative frontend checking. Load/store requests share an outgoing TL path; finite request slots and response buffers impose further limits.

Implication: distinguish contiguous, strided, indexed, segmented and masked patterns, plus locality in the scalar versus vector memory hierarchy. Increasing generic load penalties cannot explain all of these mechanisms.

### Our current GCC search cannot express the complete hardware model

The wrapper exposes 28 heuristic fields. The basic GCC arithmetic cost categories collapse many distinct instructions into integer or FP statement weights. Queue ordering, actual resource mapping, operation-specific division cost, bank conflicts and context-dependent memory behavior cannot all be represented by changing those numbers.

Implication: first identify a concrete compiler decision and the hardware mechanism it affects. Use an existing weight only when it plausibly controls that decision; otherwise investigate a focused target-specific cost-hook extension. Keep scheduling, legality and profitability distinct.

## Proposed next trial

1. Select one real emitted loop from an existing MCF or NAB binary. Establish its runtime importance if possible; otherwise explicitly mark hotness unknown.
2. Bind source region identity, compiler diagnostics, relevant assembly, compiler/ELF hashes and existing paired timing. Keep licensed raw artifacts private.
3. Annotate its instructions with active hardware resources, dependency chains, VL/SEW/LMUL behavior and memory patterns.
4. Identify one plausible limit and one compiler decision that could reduce it. Record an alternative explanation and a falsifying observation.
5. Generate one candidate; verify that the predicted code change occurred before admitting another hardware measurement. An unchanged relevant function is a recorded no-op, not evidence for the proposed mechanism.
6. Validate correctness and compare fresh paired runs, then confirm any improvement with repetitions. Timing improvement alone does not prove the proposed hardware explanation.

The hardware knowledge base should retain source citations, resolved configuration, trigger conditions, unknowns, and measurement evidence. The proposer should receive the portions relevant to the selected loop, with access to supporting details. This trial does not require rebuilding the hardware.

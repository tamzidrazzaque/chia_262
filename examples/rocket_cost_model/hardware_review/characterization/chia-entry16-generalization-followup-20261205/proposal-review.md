# Review of CHIA short-trip direct-strided request proposal

Proposal: `saturn-proposal-20261205t231845z-0b6f835a` (SHA-256
`ea64ea76ab074a454cf1518db0f5d220aae8752bb9a711c0b1bc4215ea312843`).

## Disposition

Accept as a narrow compiler implementation and local-validation experiment.
Do not promote its cost rule or claim a hardware gain yet. The target basis is
two-boot exploratory `rdcycle` data, and the exact integrated compiler behavior
has not yet been built.

## Why this is a useful next test

The request=2 batch changed all nine direct-strided kernels to scalar code. In
both boots, request2/parent raw-median ratios were below one at N=8 and N=16,
and above one at N=32. The ratios repeated within 0.1 percentage point. Thus a
global request=2 model crosses both useful and harmful decisions. The proposed
trip predicate asks whether GCC can use the favorable short-trip evidence
without imposing that long-trip regression.

The new entry=16 local screen is a separate mechanism. It scalarized eight of
nine cases, including one-load N=32, while retaining vector code for only the
two-load N=32 kernel. It cautions against a global prologue surcharge; it is
not evidence for the request-cost override itself.

## GCC reachability and scope

The preserved GCC source emits `vector_strided_request_load` and
`vector_strided_request_store` only in the supported direct-strided costing
branches in `tree-vect-stmts.cc` (lines 9493–9510 and 11646–11664 in the
recorded snapshot). `costs::adjust_stmt_cost` in
`config/riscv/riscv-vector-costs.cc` receives the cost kind and `loop_vinfo`;
the current direct-strided Saturn tune predicate is available there. The
vectorizer's profitability consumer in `tree-vect-loop.cc` obtains the known
iteration count from the same loop metadata. Therefore the proposed condition
is reachable without changing ISA selection or runtime VL semantics.

The candidate patch adds an optional parameter defaulting to zero and changes
only the cost of those two request records when the exact Saturn costing gate
is active and GCC proves `NITERS <= 16`. A zero setting is intended to preserve
the parent. Unknown-trip loops, loops over 16 iterations, indexed costs, and
ordinary Rocket should retain their previous costs. The request records are
not used as a proxy for total hardware service or cycle latency.

The source snapshot hashes are recorded in
[`local-validation.json`](../../../../candidates/saturn-direct-strided-shorttrip-request-v1/local-validation.json).
They identify the inspected source files, but source-to-compiler-binary
provenance is not independently proven by those hashes.

## Risks and falsification

- The boundary 16 is inferred from a small family of fixed trip counts. Test
  the immediately adjacent values and unknown-trip loops before generalizing.
- Applying the override to both direct-strided loads and stores is supported
  by this batch's one-load and two-load cases, but not by all strides, widths,
  masks, or working-set regimes.
- Entry=16 at stride-176 N=32/N=48 reported different behavior. The proposal
  deliberately leaves those trip counts at the parent request value; do not
  claim a single trip-only rule explains every observed kernel.
- `rdcycle` semantics remain under audit. The old target data are exploratory
  and must not be converted into GCC cost units.

Before hardware admission, build this patch in an isolated compiler tree,
check default-off binary parity, collect exact cost traces, verify the
N=8/16/32 prediction and negative controls, and pass full-array correctness at
VLEN128 and VLEN256. If the default setting changes output, the override
reaches a non-direct memory record, or an unknown/>16 loop changes code, reject
the patch. A subsequent target pilot must use a fixed matched bundle and fresh
worker admission; existing request2 measurements are not a substitute for
the integrated candidate run.

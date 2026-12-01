# Saturn native vector-memory cost category v1

This candidate keeps the existing VLEN256 width-only model and adds an
explicit cost category for native indexed/strided memory IFNs on the
`-mtune=saturn-refv256d128` path. It is a neutral attribution/control patch, not
a calibrated memory-cost model.

## Hypothesis and scope

Pinned GCC records `cnunits` scalar load/store costs for the native
`gs_info.ifn != IFN_LAST` gather/strided paths. On the accepted Saturn, ordinary
indexed/strided requests progress one element per request, while unit-stride
memory can consume 128-bit beats. Scalar L1 and Saturn's vector TileLink path
are distinct. A vector-specific category lets us isolate a later per-request
weight without changing scalar-memory costs or adding a second charge.

The patch preserves `cnunits`, the statement metadata, and `vect_body`. The new
target hook defaults false and returns true only for the Saturn tune. Thus the
native IFN costing arms use GCC's existing `vector_gather_load` and
`vector_scatter_store` kinds only on Saturn. Scalar baselines, emulated paths,
contiguous memory, segment handling, and ordinary Rocket remain on their
existing cost paths.

## Expected result

The current RISC-V cost tables assign weight 1 to scalar load/store and to
vector gather/scatter. Therefore, against the *same width-only baseline*, this
neutral mapping should alter cost trace labels but preserve numeric totals,
profitability decisions, and the generated ELF. The patch also carries the
width-only baseline over pristine GCC, so it may differ from stock for reasons
already documented in `SATURN_V5_LOCAL_COMPARISON.md`.

A follow-on treatment may adjust only the native Saturn indexed/strided
request price. Its value must be justified by RTL request behavior, the direct
memory screen, and the actual GCC cost trace; it must not be equated directly
to target cycles.

## Verification state

- The structural manifest applies to a fresh pinned GCC source tree and its
  source hashes validate. A full isolated build of GCC revision
  `1b306039ac49f8ad91ca71d3de3150a3c9fa792a` completed successfully as
  `riscv64-unknown-linux-gnu-gcc 15.1.0`.
- The gather/scatter paths were compared against a control built from the same
  source with only the new target hook returning false. For a native
  gather-load loop and scatter-store loop, 143 vectorizer cost records matched
  after normalizing the expected category name; aggregate cost summaries and
  vectorization decisions matched exactly. Each case vectorized one loop.
- Generated assembly was byte-identical in each comparison: gather SHA-256
  `19952d7986e39421f31fb8a285219e0b4c20c5375a3b76a2274e29bcebb431b5`,
  scatter SHA-256
  `61918dc335be4601532f5a5fa01c4ada765d65cbd0ca5fb1ebac9a4427d3adb8`.
  The Saturn trace changes `scalar_load` to `vector_gather_load` and
  `scalar_store` to `vector_scatter_store`; each native test has the same
  count 8 and cost 8. A `-mtune=rocket` negative control retains
  `scalar_load`, confirming the hook is Saturn-tune gated.
- The gather assembly contains `vluxei64.v`; scatter assembly contains
  `vsuxei64.v`. These are local compiler tests, not SPEC/NAB workload evidence.
- Independent source review found the target gating and scope appropriate.
  Manifest, patch-validator, and microbenchmark-summary tests pass.
- Local QEMU memory functional check passed 18 cases and 126 repeats. QEMU
  cycles are not target timing.
- The first target memory screen completed on the accepted Saturn image;
  18/18 warmups and 126/126 repeats passed. Per-case target cycles and the
  stated hot-address/single-destination limits are recorded in
  `hardware_review/characterization/memory-v1/`.

The patch and manifest are `native-memory-v1.patch` and
`native-memory-v1.json`. The manifest's reviewer field records self-review;
independent review of this patch is documented separately and remains distinct
from human maintainer approval.

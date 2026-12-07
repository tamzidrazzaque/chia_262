# Comprehensive Saturn GCC cost model V2

This directory contains an executable, experimental V2 parameter profile and a
GCC source patch on top of the preserved cost-model compiler source. Integrated
CHIA V1 remains frozen. V2 is not promoted, and its profile must not be described
as validated performance improvement.

## Implemented model components

The V2 source patch keeps the existing Saturn memory and integer DIV/REM
interfaces and adds 20 explicit controls:

- A `cost_vlen_bits` parameter configures the likely scalable-width estimate
  used by the Saturn vectorizer cost hook. Zero preserves GCC's prior estimate.
- `cost_dlen_bits` supplies the physical-width denominator for operation group
  calculations.
- Integer ALU (add/subtract/bitwise/shift/unary) and multiply have independent
  issue and physical-group service controls. They are currently neutral; the
  code exposes ablations without asserting distinct integer coefficients.
- FP add/subtract, multiply, FMA, divide, square root, compare, and conversion
  each have independent issue and service parameters. Streaming classes use
  `issue + ceil(estimated vector register bits / DLEN) * group_service`;
  divide/square root use `issue + estimated elements * element_service`.
  These replace the generic `vector_stmt` record only when the class is
  non-neutral. FP reductions are excluded so their recurrence and finalization
  remain on GCC's existing reduction path. This is a structural compiler-cost
  proposal, not a cycle model.

Existing compatible controls cover indexed setup; direct-strided load/store
request, issue and entry; and integer DIV/REM issue and estimated-element
service. The V2 profile selects the frozen V1 settings and enables experimental
physical-group treatment for FP add, multiply, and FMA. The tested multiply-add
probe charged separate multiply/add vectorizer records; its final assembly
contracted to `vfmadd.vv`, so the FMA-specific cost parameter was not shown to
reach that profitability decision. FP divide/sqrt, comparison, and conversion
controls remain neutral pending operation-specific reach and cost-record
screening. The selected profile is an executable experiment, not evidence that
each enabled term affects compiler decisions. All 27 profile values are emitted explicitly;
`ablation-profiles.json` defines independent removal controls.

The current evidence does **not** justify new formulas for contiguous bytes per
beat, segmented NF transposition, indexed address-generation decomposition,
register spills, scalar/vector loop control, reduction recurrence/extraction,
permutation/transfer synchronization, or overlapping decoupled sequencers.
These remain parent behavior and each has a concrete status/blocker in
`model.json`. The store-request-zero and scalar-IV candidates are not enabled.

## Source and build provenance

`source.patch` adds operation-class controls and makes the existing likely-width hook
configurable. Its GCC base revision and per-file before/after hashes are in
`source-manifest.json`. The source is an existing integrated Saturn GCC 15.1
scratch tree, not a clean Git checkout. The exact modified-file before hashes
bind the patch base; no new full source archive was created. The existing configured build is reused at
`/scratch/trazzaque/Corey/saturn-store-request-split-v1-build-20261205/build-fullsource`.
Build and correctness status are updated in the manifest only after the actual
compiler command completes. The scratch source-before copy and private build
logs stay outside Git.

## Commands

Validate and render the complete profile:

```sh
python3 examples/rocket_cost_model/candidates/saturn-comprehensive-v2/profile.py \
  examples/rocket_cost_model/candidates/saturn-comprehensive-v2/profile.json \
  --tune saturn-refv256d128
```

Unit checks:

```sh
python3 -m unittest discover -s examples/rocket_cost_model/candidates/saturn-comprehensive-v2/tests -v
```

For all profiles, preserve identical ISA/ABI/optimization flags and source
inputs. Compare external stock, Saturn parent behavior, numerical-only-28,
Integrated V1, V2, and the explicit ablations. Build correctness controls and
inspect compiler traces/assembly before target evaluation. Never infer target
cycles from QEMU or translate cycles to GCC cost units.

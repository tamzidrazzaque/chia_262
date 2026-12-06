# N=12 DIV/REM local codegen screen

The machine-readable result is in [`divrem-n12-cost-shape-20261206.json`](divrem-n12-cost-shape-20261206.json). This is a custom C diagnostic, not a TSVC score or target performance result.

At the same compiler build and flags, changing only the existing Saturn vector integer DIV/REM `element-cost` from 0 to 4 changes all four loops from vector to scalar code. The parent vectorizes unsigned 32-bit division at the minimum-width compiler estimates (e32 VF4) and unsigned 64-bit remainder (e64 VF2). The candidate rejects vectorization at its stated GCC profitability comparisons and emits scalar `divuw`/`remu`. The independent-pair and dependent-chain cases both cross the boundary, so this screen is not limited to a single independent divide shape.

Keep three width values separate: GCC reports a vectorization factor of 4 for e32 and 2 for e64; the cost hook's scalable `vect_nunits_for_cost` estimate is 8 and 4 respectively (visible from the exact statement-cost deltas); the emitted assembly sets active VL to 4 and 2 for this N=12 loop. The chosen active VL is therefore not the same quantity as the element count used by the model hook. The rejection trace also uses its own comparison VF (8 for the e32 candidates and 4 for e64); the JSON records each value separately.

A separately compiled scalar-only driver checks every output for all 12 elements. Both parent and candidate ELFs passed that full-array oracle under QEMU 8.2.2. The exact ELF hashes, compiler source-file hashes, object/assembly/dump hashes, cost traces and limitations are bound in the JSON.

**Disposition:** this is useful evidence that the parameter reaches a broader set of compiler decisions, including an e64 REM operation. It does not show which version is faster on Saturn. The e64 case is a width/generalization screen, not a held-out coefficient test, because the same DIV/REM parameter directly changes its cost. Target evaluation still requires fresh formal worker admission and valid counter/correctness gates. Do not infer runtime VL from GCC's compile-time scalable-width estimate.

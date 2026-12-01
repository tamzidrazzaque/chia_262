# Saturn hardware characterization records

`index.json` catalogs the sanitized, machine-readable target records in this
directory. Each per-suite `summary.json` is the source of truth for its cases,
cycles, correctness counts, and provenance; the index intentionally stores only
record identity and interpretation limits. Raw CSV/UART evidence and licensed
workload artifacts remain private.

All target-cycle datasets use the accepted `FireSimREFV256D128RocketConfig`
platform identity recorded in the individual summaries. These records are
microbenchmarks, not direct GCC cost units. Read each suite's README before
using its measurements.

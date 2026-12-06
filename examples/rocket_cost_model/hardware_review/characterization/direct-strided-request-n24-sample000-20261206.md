# Direct-strided request-cost N=24 pilot, sample 000

This is a correctness-passing, clean-shutdown pilot on the accepted Rocket + Saturn F2 configuration (VLEN 256, DLEN 128). It is **not** a valid parent-versus-request2 performance comparison.

The stage/image identity is `2894bff0fda822e803ffb330c9dd7433843eac12ea68d64ccbaf97dd7eca8db7`; the private manager task completed with return code 0. The target reported 4,212,011,267 whole-boot cycles, which is context only. The run reached `S99run`, all parent/request2/scalar roles emitted status 0, full-array checks passed, and postflight found worker2 idle.

## Why timing is excluded

The fixed 1x/2x/4x gate failed for the parent `stride64-one-n24` case: ratios were 1.4614 and 2.9021, below the required 1.6 and 3.2 minima. The harness correctly suppressed every parent timing row. The other three parent scale cases passed, but no parent timings were collected for them. Do not infer a speedup from this run.

All four request2 and scalar scale gates passed. Their median raw cycles per call were nearly identical in this one boot:

| Kernel | Request2 median | Scalar median | Request2 range |
|---|---:|---:|---:|
| stride64, one load | 260.352 | 260.445 | 260.352–262.102 |
| stride512, one load | 267.266 | 267.266 | 267.164–274.242 |
| stride64, two loads | 428.414 | 428.414 | 428.336–429.422 |
| stride512, two loads | 737.680 | 737.539 | 729.828–1142.961 |

The large request2 stride512/two-load outlier is retained. Control-subtracted values are diagnostic only. The current evidence does not identify the cause of the parent scaling failure or the outlier. A fixed first-measurement cost is one possibility, not an established explanation.

## Measurement follow-up

The current batch gate suppresses all timings for a role when any kernel fails its scale gate. Improve the next contract to warm each kernel before scaling and admit scale/timing independently per kernel. This should retain valid cases without weakening the gate. Keep all failed scale records, and report per-kernel sample distributions. Cycle semantics and independent-boot repeatability are still open, so even passing scale checks are exploratory.

## Provenance

The machine-readable record contains the per-trial samples, counter gates, ELF hashes, stage/image identity, and validation status: [`direct-strided-request-n24-sample000-20261206.json`](direct-strided-request-n24-sample000-20261206.json). Raw manager output and UART remain private in a verified scratch archive, SHA-256 `1890f24ebc7a19e4b38b95e040540b5b160eb32eb5704422daddab0360573e24`.

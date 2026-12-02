# Direct-strided GCC cost sensitivity screen

This matched **compile-only** screen used the existing GCC 15.1 profile interface. It generated no executable and was not run in QEMU or FireSim. The complete machine-readable record is `result.json`; `kernels.c` is the exact private scratch source, SHA-256 `47879699f73ed4e513b27f9d7cf20ed4831843bfbacdba6c03c7464a5509cf1e`.

The four profiles are baseline issue=0/request=1, issue-only issue=1/request=1, request-only issue=0/request=2, and request=0 endpoint. Each compiled trip counts 8, 32, and 256. N=64 was reserved and not compiled; the separate existing runtime-kernel N=16384 holdout was untouched.

## Findings

- For the two-operation stride-176 load/add/store kernel, each request-cost step adds 16 GCC body-cost units, while each issue-cost step adds 2. Baseline body cost is 18 and scalar iteration cost is 3. Issue-only raises the runtime threshold from 8 to 15: N=8 becomes scalar, while N=32 and N=256 remain vector. Request=2 rejects vectorization at all three trip counts. This confirms sensitivity of the compiler decision, not that either profile improves hardware performance.
- For the single direct-strided FP32 store analogue, request +1 adds 8 body-cost units and issue +1 adds 1. The request=1/2 and issue-only profiles hit GCC's vector-body/VF rejection for all trip counts; request=0 emits RVV. This is a simplified analogue, not the exact TSVC s2102 loop; s2102 has a separate exact-source record and target pilot.
- The contiguous load/add/store negative control receives no direct-strided parameter charge and retains identical normalized instructions across profiles.

The screen supports the accounting identity that issue cost is charged per direct-strided vector operation and request cost scales by estimated lanes per direct-strided operation. It does **not** calibrate those cost units to cycles, establish correctness, or recommend request=0. The exact s2102 scalar/request0 FireSim comparison remains the immediate performance test.

The private original machine receipt hash is recorded in `result.json`. Its local absolute source path was normalized for this repository copy. Assembly, vectorizer dumps, and full compiler output were not retained with the screen, so their recorded hashes are provenance fingerprints rather than archived raw artifacts.

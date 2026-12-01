# Saturn RVV memory characterization v1

Single FireSim target boot using the accepted Saturn VLEN=256/DLEN=128 image and direct-assembly screen.

- Attempt: `memory-rvv-microbench-v1-20261201-002`; FireSim run: `2026-12-01--09-36-13-memoryrvv002`.
- AGFI: `agfi-012e92467d7d2149a`; driver SHA-256: `5d3353ea8e6bf2891555da3d7b29122b1143a2e3d8c61a2a55741f1fd0bc94bd`.
- Workload binary SHA-256: `7719a4b0da6e90154968951545ea4a6522bfb375d88fb0466328edbe1a10095e`; rootfs SHA-256: `c3c710d44bd57440549c3c096e2d33aa468d0e124203c0d74645d61c70f053b1`.
- Raw CSV SHA-256: `9fb923dea00543e493bed60230ca800756a32ae5068744fc66547189c2189827`; raw UART SHA-256: `d4bdf8b882243c26567f34fcbde63189716be28e0d4b6bc389183093276f8c3a`.
- Correctness: 18/18 warmups passed; 126/126 repeats passed; 0 failures and 0 skips.
- Guest benchmark and FireSim task exited 0; clean shutdown; whole-boot cycles: 3,903,277,457. Worker postflight idle: True.
- Excluded setup attempt `memory-rvv-microbench-v1-20261201-001`: an SSH startup banner contaminated transferred YAML, which FireSim rejected before worker contact. No simulation ran; idle postflight passed. This attempt contributed no timing data.

## Per-case target cycles

Each case ran seven correctness-checked repeats of 100,000 operations. Values show median (min–max). `adjusted` subtracts the matched loop-control run. Estimated requests/vector are a structural expectation: contiguous `ceil(VL × 8 / 16)`, strided/indexed `VL`; they are not observed transactions.

| Operation | Pattern | VL | Estimated requests/vector | Raw cycles | Adjusted cycles | Raw cycles/op | Adjusted cycles/op | Raw cycles/element | Adjusted cycles/element |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| load | contiguous | 1 | 1 | 300041.000 (300041.000–364331.000) | 100029.000 (100014.000–164319.000) | 3.000 (3.000–3.643) | 1.000 (1.000–1.643) | 3.000 (3.000–3.643) | 1.000 (1.000–1.643) |
| load | contiguous | 2 | 1 | 300041.000 (300041.000–337147.000) | 100026.000 (100023.000–137132.000) | 3.000 (3.000–3.371) | 1.000 (1.000–1.371) | 1.500 (1.500–1.686) | 0.500 (0.500–0.686) |
| load | contiguous | 4 | 2 | 300048.000 (300042.000–300057.000) | 100027.000 (80806.000–100033.000) | 3.000 (3.000–3.001) | 1.000 (0.808–1.000) | 0.750 (0.750–0.750) | 0.250 (0.202–0.250) |
| load | indexed | 1 | 1 | 800054.000 (800048.000–811076.000) | 600042.000 (600036.000–611052.000) | 8.001 (8.000–8.111) | 6.000 (6.000–6.111) | 8.001 (8.000–8.111) | 6.000 (6.000–6.111) |
| load | indexed | 2 | 2 | 1300051.000 (1300039.000–1310547.000) | 1100036.000 (1100015.000–1110532.000) | 13.001 (13.000–13.105) | 11.000 (11.000–11.105) | 6.500 (6.500–6.553) | 5.500 (5.500–5.553) |
| load | indexed | 4 | 4 | 1800054.000 (1800042.000–1810105.000) | 1600039.000 (1600027.000–1610084.000) | 18.001 (18.000–18.101) | 16.000 (16.000–16.101) | 4.500 (4.500–4.525) | 4.000 (4.000–4.025) |
| load | strided | 1 | 1 | 800039.000 (800039.000–812210.000) | 600027.000 (600024.000–612195.000) | 8.000 (8.000–8.122) | 6.000 (6.000–6.122) | 8.000 (8.000–8.122) | 6.000 (6.000–6.122) |
| load | strided | 2 | 2 | 800040.000 (800040.000–834929.000) | 600028.000 (599992.000–634917.000) | 8.000 (8.000–8.349) | 6.000 (6.000–6.349) | 4.000 (4.000–4.175) | 3.000 (3.000–3.175) |
| load | strided | 4 | 4 | 1300046.000 (1300040.000–1311847.000) | 1100025.000 (1083562.000–1111832.000) | 13.000 (13.000–13.118) | 11.000 (10.836–11.118) | 3.250 (3.250–3.280) | 2.750 (2.709–2.780) |
| store | contiguous | 1 | 1 | 425038.000 (425033.000–435021.000) | 225024.000 (225022.000–235007.000) | 4.250 (4.250–4.350) | 2.250 (2.250–2.350) | 4.250 (4.250–4.350) | 2.250 (2.250–2.350) |
| store | contiguous | 2 | 1 | 425038.000 (425033.000–440467.000) | 225022.000 (214927.000–240459.000) | 4.250 (4.250–4.405) | 2.250 (2.149–2.405) | 2.125 (2.125–2.202) | 1.125 (1.075–1.202) |
| store | contiguous | 4 | 2 | 425039.000 (425039.000–436927.000) | 225030.000 (225025.000–236910.000) | 4.250 (4.250–4.369) | 2.250 (2.250–2.369) | 1.063 (1.063–1.092) | 0.563 (0.563–0.592) |
| store | indexed | 1 | 1 | 800047.000 (800041.000–815657.000) | 600033.000 (600027.000–615649.000) | 8.000 (8.000–8.157) | 6.000 (6.000–6.156) | 8.000 (8.000–8.157) | 6.000 (6.000–6.156) |
| store | indexed | 2 | 2 | 1300046.000 (1300037.000–1312026.000) | 1100032.000 (1100026.000–1112018.000) | 13.000 (13.000–13.120) | 11.000 (11.000–11.120) | 6.500 (6.500–6.560) | 5.500 (5.500–5.560) |
| store | indexed | 4 | 4 | 1810189.000 (1800047.000–1810506.000) | 1610181.000 (1600033.000–1610498.000) | 18.102 (18.000–18.105) | 16.102 (16.000–16.105) | 4.525 (4.500–4.526) | 4.025 (4.000–4.026) |
| store | strided | 1 | 1 | 800024.000 (800021.000–811283.000) | 600013.000 (600013.000–611269.000) | 8.000 (8.000–8.113) | 6.000 (6.000–6.113) | 8.000 (8.000–8.113) | 6.000 (6.000–6.113) |
| store | strided | 2 | 2 | 800040.000 (800040.000–800052.000) | 600032.000 (589473.000–600044.000) | 8.000 (8.000–8.001) | 6.000 (5.895–6.000) | 4.000 (4.000–4.000) | 3.000 (2.947–3.000) |
| store | strided | 4 | 4 | 1810521.000 (1800023.000–1814822.000) | 1610513.000 (1600012.000–1614814.000) | 18.105 (18.000–18.148) | 16.105 (16.000–16.148) | 4.526 (4.500–4.537) | 4.026 (4.000–4.037) |

## Interpretation limits

- Repeated hot addresses keep the benchmark cache-resident; results do not measure streaming bandwidth or sustained memory traffic.
- Each case reuses a single destination vector register; results characterize this issue/dependency path, not independent-load throughput or general latency.
- Expected requests per vector are a structural estimate, not an observed transaction count.
- Adjusted cycles are diagnostic and retain fixed observation/fence overhead; do not equate them directly to GCC cost units.

Raw CSV and UART remain private; only their hashes are published. QEMU results were functional checks only and are not included as timing.

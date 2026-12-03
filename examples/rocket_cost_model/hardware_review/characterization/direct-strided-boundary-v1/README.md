# Direct-strided boundary hardware pilot

Status: exploratory single valid FireSim boot, Dec 3 2026. This is a hot-cache microbenchmark result, not application performance evidence or a cost-unit calibration. The second worker panicked before the guest runner and contributed no candidate measurements.

## Protocol and provenance

- Workload: `direct-strided-boundary-v1`, six kernels: 1024-byte direct stores and stride-176 FP32 load/add/store at N=8/16/32.
- Target: `FireSimREFV256D128RocketConfig`, VLEN=256, DLEN=128; accepted AGFI/driver/bootbinary identities are in the machine-readable result JSON.
- Worker 1 completed all five ELF roles, full output oracle, RVV probe, 30 rows per role, and clean shutdown. Five alternating raw/control trials, 256 calls per kernel/trial. Raw `rdcycle` is primary; subtraction is diagnostic. Hardware counter semantics have not been independently certified.
- Worker 2 image `ea03ea63c82b9723586aa8703f3e267b3d2c5a87e1406182ec8017b05aaed55e` failed during Linux boot before `SATURN_GENERIC_C_BEGIN`; no correctness or performance rows. Its raw UART remains private and is SHA-bound in the JSON.
- Worker 1 image `cbc7f977ff2ccc75dbc92a138aaa779db42a7708cf13e37636f77a0afba8c42c`; plan SHA `be501970888de0a02b2cd56389668e395c39da4af4281c8706bed60276596b45`; fixed manifest SHA `2d504355f5816494aca82a23348276f906edc13b2c267b66006a0ca307782819`.
- Exact ELF hashes, raw manager receipt hashes, medians and five-trial ranges: [`direct-strided-boundary-v1-hardware-results-20261203.json`](../direct-strided-boundary-v1-hardware-results-20261203.json). Raw UART and guest files remain private.

## Raw target cycles per call

Values are median [minimum–maximum] across five within-boot trials. `scalar`, `stock`, `parent` (Saturn request=1), `request2`, and `request0` are distinct binaries; issue=1 was omitted because its ELF exactly aliases stock.

| Kernel | Scalar | Stock | Saturn parent | Request=2 | Request=0 |
|---|---:|---:|---:|---:|---:|
| `direct_store_n16` | 38.07 [38.07–38.51] | 38.12 [38.07–38.32] | 38.54 [38.16–39.66] | 38.22 [38.07–38.59] | 126.07 [123.78–144.60] |
| `direct_store_n32` | 121.08 [121.07–121.39] | 121.08 [121.07–126.98] | 121.08 [121.07–122.25] | 121.08 [121.07–121.46] | 194.22 [194.20–195.06] |
| `direct_store_n8` | 26.22 [26.07–26.94] | 26.21 [26.12–26.91] | 26.23 [26.07–26.80] | 26.18 [26.12–26.74] | 26.21 [26.07–27.18] |
| `rw176_n16` | 74.10 [74.08–75.09] | 164.76 [164.26–185.24] | 165.12 [164.29–165.39] | 74.10 [74.08–74.58] | 160.12 [158.28–166.23] |
| `rw176_n32` | 216.11 [216.09–216.26] | 282.30 [282.26–283.11] | 282.28 [282.23–284.35] | 216.11 [216.09–216.29] | 282.30 [281.77–284.21] |
| `rw176_n8` | 36.28 [36.08–36.90] | 36.10 [36.08–36.72] | 104.16 [104.15–120.73] | 36.10 [36.08–36.71] | 104.18 [104.16–104.80] |

## Interpretation and next experiment

- For stride-176, GCC parent vector code is slower than scalar in this boot at all three tested trip counts. Request=2 selects scalar code and has raw medians 36.10, 74.10, and 216.11 cycles/call at N=8/16/32, versus parent vector medians 104.16, 165.12, and 282.28. This is a bounded result; it does not show that request=2 generalizes.
- Request=0 also selects vector code for the 1024-byte store at N=16/32 and stride-176 at N=8/16/32. Those vector cases are slower than scalar controls in this run. Request=0 at stride-176 N=16 is slightly faster than parent, but the five-trial ranges overlap substantially; do not interpret the 3% median difference as a win.
- The small raw/control overhead does not change the ranking. Keep adjusted cycles diagnostic only. The test uses repeatedly reused hot data and cannot predict streaming/large-memory or application behavior.
- CHIA proposal `saturn-proposal-20261203t201251z-b0561648` suggests a bounded request-cost 1→2 replication with issue fixed at 0. It remains a hypothesis. Next use a fresh worker2 stage after formal preflight, then a held-out stride/trip case; return the result to CHIA before implementing or adopting the value.
- The s114/s2102 hours-long tasks remain unknown outcomes: their UART reached S99run but lacked runner and role markers. The current marker-enabled runner separates guest entry and role start/end from simulator heartbeat. If s114 is revisited, use one role, 60-second CPU-tick diagnostic sampling, and a short watchdog; this can show guest CPU activity but not loop iterations and is not performance data.

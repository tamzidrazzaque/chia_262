# Direct-strided boundary hardware pilot

Status: exploratory results from two valid independent FireSim boots, Dec 3 2026. These hot-cache microbenchmarks are not application performance evidence or a cost-unit calibration. An earlier worker2 sample panicked before the guest runner and remains separate boot-failure evidence with no candidate measurements; a fresh worker2 sample later completed this batch.

## Protocol and provenance

- Workload: `direct-strided-boundary-v1`, six kernels: 1024-byte direct stores and stride-176 FP32 load/add/store at N=8/16/32.
- Target: `FireSimREFV256D128RocketConfig`, VLEN=256, DLEN=128; accepted AGFI/driver/bootbinary identities are in the machine-readable result JSON.
- Worker 1 sample001 and worker 2 sample002 both completed all five ELF roles, full output oracle, RVV probe, 30 rows per role, and clean shutdown. Each used five alternating raw/control trials and 256 calls per kernel/trial. Worker2's UART showed runner entry, probe pass, all role begin/end markers, and collection; its guest execution completed in about three minutes. Raw `rdcycle` is primary; subtraction is diagnostic. Counter semantics have not been independently certified.
- Worker 1 image `cbc7f977ff2ccc75dbc92a138aaa779db42a7708cf13e37636f77a0afba8c42c`; plan SHA `be501970888de0a02b2cd56389668e395c39da4af4281c8706bed60276596b45`.
- Worker 2 sample002 image `85dae049f225a52b9dcecee5198c315d33488556641655c89a33a27d673dcd60`; plan SHA `59a31e9dcdf093ce80c511593159e08c87b7138b8e79ecd03b27dde634d26deb`; manager task `8NYYYARS7X1SQRTO`. Fresh postflight confirmed idle on the accepted AGFI/driver. The five ELFs and fixed manifest match worker1 sample001.
- Earlier worker2 sample001 image `ea03ea63c82b9723586aa8703f3e267b3d2c5a87e1406182ec8017b05aaed55e` failed during Linux boot before `SATURN_GENERIC_C_BEGIN`; it remains a separate boot failure with no correctness or performance rows.
- Exact worker1 hashes/raw receipts/ranges are in [`direct-strided-boundary-v1-hardware-results-20261203.json`](../direct-strided-boundary-v1-hardware-results-20261203.json). Two-boot medians, ranges, cross-boot repeatability, and candidate-versus-parent deltas are in [`direct-strided-boundary-v1-hardware-repeat-20261203.json`](../direct-strided-boundary-v1-hardware-repeat-20261203.json). Raw UART and guest files remain private under scratch.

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

- For stride-176, GCC parent vector code is slower than scalar in both valid boots. Request=2 selects scalar code and its medians are about 36.1, 74.1, and 216.1 cycles/call at N=8/16/32, versus parent vector medians about 104.2, 164.7, and 282.3. Relative to parent, request=2 falls by 65%, 55%, and 23%; it matches scalar-control medians within about 0.5%. This supports the bounded treatment on these kernels, not a globally optimal coefficient.
- Request=0 also selects vector code for the 1024-byte store at N=16/32 and stride-176 at N=8/16/32. Those vector cases are slower than scalar controls in both valid boots. Request=0 at stride-176 N=16 is only slightly faster than parent, with overlapping within-boot ranges; do not interpret that small median difference as a win.
- The small raw/control overhead does not change the ranking. Keep adjusted cycles diagnostic only. The test uses repeatedly reused hot data and cannot predict streaming/large-memory or application behavior.
- CHIA proposal `saturn-proposal-20261203t201251z-b0561648` suggested a bounded request-cost 1→2 replication with issue fixed at 0. The two-boot result supports its predicted code-generation and timing direction on this fixed kernel set. CHIA's hash-bound follow-up assessment is `chia-followup-proposal-20261203.json`, with invocation and evaluation bindings in `chia-followup-invocation-20261203.json`. Its next proposal is measurement-only and requests longer TSVC validation; defer that step until short C screens cover a held-out stride/trip case and another mechanism.
- The s114/s2102 hours-long tasks remain unknown outcomes: their UART reached S99run but lacked runner and role markers. The current marker-enabled runner separates guest entry and role start/end from simulator heartbeat. If s114 is revisited, use one role, 60-second CPU-tick diagnostic sampling, and a short watchdog; this can show guest CPU activity but not loop iterations and is not performance data.

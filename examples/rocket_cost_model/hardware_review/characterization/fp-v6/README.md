# Saturn FP v6 characterization

Attempt `fp-rvv-microbench-v6-20261201-003`; guest `2026-12-01-08-16-22-J1HEO258QZHUE13J`. Hardware image AGFI `agfi-012e92467d7d2149a`; accepted driver SHA-256 `5d3353ea8e6bf2891555da3d7b29122b1143a2e3d8c61a2a55741f1fd0bc94bd`; benchmark binary SHA-256 `68c5da320b91e49cc37bc6f4043abca2831504779a999c1eb5ce862951d061ae`.

Correctness-gated per-case results. Failed repeats are excluded; no failing vector configurations are pooled. Cycle source is target `rdcycle`. Per-operation medians and ranges include eligible repeats only.

| Op | VL | Dependence | Chains | Warmup | Pass/fail/skip | Eligible | Raw cycles/op median [min,max] | Adjusted cycles/op median [min,max] | First exact mismatch (expected → actual bits) |
|---|---:|---|---:|---|---:|---:|---:|---:|---|
| add | scalar | dependent | 1 | passed | 7/0/0 | 7 | 6.7376 [6.0644,6.7425] | 4.4124 [3.7752,4.5043] | — |
| add | scalar | independent | 2 | passed | 7/0/0 | 7 | 3.0983 [3.0000,3.1787] | 1.9393 [1.8544,2.1786] | — |
| add | scalar | independent | 4 | passed | 7/0/0 | 7 | 1.5494 [1.5000,1.5895] | 0.9696 [0.9270,1.0894] | — |
| add | scalar | independent | 8 | passed | 7/0/0 | 7 | 1.2746 [1.2500,1.2968] | 0.9849 [0.9638,1.0467] | — |
| fma | scalar | dependent | 1 | passed | 7/0/0 | 7 | 6.1964 [6.0000,6.2892] | 3.8782 [3.6408,4.2890] | — |
| fma | scalar | independent | 2 | passed | 7/0/0 | 7 | 3.0982 [3.0001,3.1774] | 1.9396 [1.8205,2.1773] | — |
| fma | scalar | independent | 4 | passed | 7/0/0 | 7 | 1.5492 [1.5001,1.5889] | 0.9698 [0.9075,1.0888] | — |
| fma | scalar | independent | 8 | passed | 7/0/0 | 7 | 1.2728 [1.2500,1.2950] | 0.9812 [0.9638,1.0450] | — |
| mul | scalar | dependent | 1 | passed | 7/0/0 | 7 | 6.2633 [6.0000,6.3574] | 3.9445 [3.7103,4.3572] | — |
| mul | scalar | independent | 2 | passed | 7/0/0 | 7 | 3.1314 [3.0000,3.1771] | 1.9726 [1.8550,2.1771] | — |
| mul | scalar | independent | 4 | passed | 7/0/0 | 7 | 1.5660 [1.5000,1.5893] | 0.9862 [0.9262,1.0892] | — |
| mul | scalar | independent | 8 | passed | 7/0/0 | 7 | 1.2862 [1.2500,1.2947] | 0.9989 [0.9639,1.0447] | — |
| add | 1 | dependent | 1 | passed | 2/5/0 | 2 | 5.2339 [5.0001,5.4677] | 2.9390 [2.4104,3.4676] | treatment_value_mismatch_chain_0_lane_0_expected_41086a0800000000_actual_41086ad000000000 |
| add | 2 | dependent | 1 | passed | 0/7/0 | 0 | — | — | treatment_value_mismatch_chain_0_lane_0_expected_41086a0800000000_actual_41086a3800000000;value_mismatch_chain_0_lane_1_expected_41086a0800000000_actual_41086a3800000000 |
| add | 3 | dependent | 1 | passed | 0/7/0 | 0 | — | — | treatment_value_mismatch_chain_0_lane_0_expected_41086a0800000000_actual_41086af800000000;value_mismatch_chain_0_lane_1_expected_41086a0800000000_actual_41086af800000000;value_mismatch_chain_0_lane_2_expected_41086a0800000000_actual_41086af800000000 |
| add | 4 | dependent | 1 | passed | 1/6/0 | 1 | 5.5789 [5.5789,5.5789] | 3.3247 [3.3247,3.3247] | treatment_value_mismatch_chain_0_lane_0_expected_41086a0800000000_actual_41086af000000000;value_mismatch_chain_0_lane_1_expected_41086a0800000000_actual_41086af000000000;value_mismatch_chain_0_lane_2_expected_41086a0800000000_actual_41086af000000000;value_mismatch_chain_0_lane_3_expected_41086a0800000000_actual_41086af000000000 |
| add | 1 | independent | 2 | passed | 0/7/0 | 0 | — | — | treatment_value_mismatch_chain_0_lane_0_expected_41086a0800000000_actual_41086ad800000000 |
| add | 1 | independent | 4 | passed | 0/7/0 | 0 | — | — | treatment_value_mismatch_chain_0_lane_0_expected_41086a0800000000_actual_41086a4800000000;value_mismatch_chain_1_lane_0_expected_41086a0800000000_actual_41086a8000000000;value_mismatch_chain_2_lane_0_expected_41086a0800000000_actual_41086a8000000000;value_mismatch_chain_3_lane_0_expected_41086a0800000000_actual_41086a4800000000 |
| add | 1 | independent | 8 | warmup_treatment_output_failed | 0/0/7 | 0 | — | — | treatment_value_mismatch_chain_0_lane_0_expected_408f480000000000_actual_408f500000000000 |
| add | 2 | independent | 2 | passed | 0/7/0 | 0 | — | — | treatment_value_mismatch_chain_0_lane_0_expected_41086a0800000000_actual_41086a7800000000;value_mismatch_chain_0_lane_1_expected_41086a0800000000_actual_41086a7800000000;value_mismatch_chain_1_lane_0_expected_41086a0800000000_actual_41086a2000000000;value_mismatch_chain_1_lane_1_expected_41086a0800000000_actual_41086a2000000000 |
| add | 2 | independent | 4 | passed | 0/7/0 | 0 | — | — | treatment_value_mismatch_chain_0_lane_0_expected_41086a0800000000_actual_41086a9000000000;value_mismatch_chain_0_lane_1_expected_41086a0800000000_actual_41086a9000000000;value_mismatch_chain_1_lane_0_expected_41086a0800000000_actual_41086a1800000000;value_mismatch_chain_1_lane_1_expected_41086a0800000000_actual_41086a1800000000;value_mismatch_chain_2_lane_0_expected_41086a0800000000_actual_41086a1800000000;value_mismatch_chain_2_lane_1_expected_41086a0800000000_actual_41086a1800000000;value_mismatch_chain_3_lane_0_expected_41086a0800000000_actual_41086a8800000000;value_mismatch_chain_3_lane_1_expected_41086a0800000000_actual_41086a8800000000 |
| add | 2 | independent | 8 | passed | 0/7/0 | 0 | — | — | treatment_value_mismatch_chain_0_lane_0_expected_41086a0800000000_actual_41086aa000000000;value_mismatch_chain_0_lane_1_expected_41086a0800000000_actual_41086aa000000000;value_mismatch_chain_1_lane_0_expected_41086a0800000000_actual_41086a2000000000;value_mismatch_chain_1_lane_1_expected_41086a0800000000_actual_41086a2000000000;value_mismatch_chain_2_lane_0_expected_41086a0800000000_actual_41086aa000000000;value_mismatch_chain_2_lane_1_expected_41086a0800000000_actual_41086aa000000000;value_mismatch_chain_3_lane_0_expected_41086a0800000000_actual_41086a1000000000;value_mismatch_chain_3_lane_1_expected_41086a0800000000_actual_41086a1000000000;value_mismatch_chain_4_lane_0_expected_41086a0800000000_actual_41086a9000000000;value_mismatch_chain_4_lane_1_expected_41086a0800000000_actual_41086a9000000000;value_mismatch_chain_5_lane_0_expected_41086a0800000000_actual_41086a1800000000;value_mismatch_chain_5_lane_1_expected_41086a0800000000_actual_41086a1800000000;value_mismatch_chain_6_lane_0_expected_41086a0800000000_actual_41086a9000000000;value_mismatch_chain_6_lane_1_expected_41086a0800000000_actual_41086a9000000000;value_mismatch_chain_7_lane_0_expected_41086a0800000000_actual_41086a1000000000;value_mismatch_chain_7_lane_1_expected_41086a0800000000_actual_41086a1000000000 |
| add | 3 | independent | 2 | passed | 0/7/0 | 0 | — | — | treatment_value_mismatch_chain_0_lane_0_expected_41086a0800000000_actual_41086a8000000000;value_mismatch_chain_0_lane_1_expected_41086a0800000000_actual_41086a8000000000;value_mismatch_chain_0_lane_2_expected_41086a0800000000_actual_41086a8000000000;value_mismatch_chain_1_lane_0_expected_41086a0800000000_actual_41086a1800000000;value_mismatch_chain_1_lane_1_expected_41086a0800000000_actual_41086a1800000000;value_mismatch_chain_1_lane_2_expected_41086a0800000000_actual_41086a1800000000 |
| add | 3 | independent | 4 | passed | 0/7/0 | 0 | — | — | treatment_value_mismatch_chain_0_lane_0_expected_41086a0800000000_actual_41086ab000000000;value_mismatch_chain_0_lane_1_expected_41086a0800000000_actual_41086ab000000000;value_mismatch_chain_0_lane_2_expected_41086a0800000000_actual_41086ab000000000;value_mismatch_chain_1_lane_0_expected_41086a0800000000_actual_41086a5000000000;value_mismatch_chain_1_lane_1_expected_41086a0800000000_actual_41086a5000000000;value_mismatch_chain_1_lane_2_expected_41086a0800000000_actual_41086a5000000000;value_mismatch_chain_2_lane_0_expected_41086a0800000000_actual_41086a1800000000;value_mismatch_chain_2_lane_1_expected_41086a0800000000_actual_41086a1800000000;value_mismatch_chain_2_lane_2_expected_41086a0800000000_actual_41086a1800000000;value_mismatch_chain_3_lane_0_expected_41086a0800000000_actual_41086a6800000000;value_mismatch_chain_3_lane_1_expected_41086a0800000000_actual_41086a6800000000;value_mismatch_chain_3_lane_2_expected_41086a0800000000_actual_41086a6800000000 |
| add | 3 | independent | 8 | warmup_treatment_output_failed | 0/0/7 | 0 | — | — | treatment_value_mismatch_chain_2_lane_0_expected_408f480000000000_actual_408f400000000000;value_mismatch_chain_2_lane_1_expected_408f480000000000_actual_408f400000000000;value_mismatch_chain_2_lane_2_expected_408f480000000000_actual_408f400000000000 |
| add | 4 | independent | 2 | passed | 1/6/0 | 1 | 2.8080 [2.8080,2.8080] | 1.6813 [1.6813,1.6813] | treatment_value_mismatch_chain_0_lane_0_expected_41086a0800000000_actual_41086b6000000000;value_mismatch_chain_0_lane_1_expected_41086a0800000000_actual_41086b6000000000;value_mismatch_chain_0_lane_2_expected_41086a0800000000_actual_41086b6000000000;value_mismatch_chain_0_lane_3_expected_41086a0800000000_actual_41086b6000000000 |
| add | 4 | independent | 4 | passed | 0/7/0 | 0 | — | — | treatment_value_mismatch_chain_0_lane_0_expected_41086a0800000000_actual_41086a2000000000;value_mismatch_chain_0_lane_1_expected_41086a0800000000_actual_41086a2000000000;value_mismatch_chain_0_lane_2_expected_41086a0800000000_actual_41086a2000000000;value_mismatch_chain_0_lane_3_expected_41086a0800000000_actual_41086a2000000000;value_mismatch_chain_1_lane_0_expected_41086a0800000000_actual_41086a1800000000;value_mismatch_chain_1_lane_1_expected_41086a0800000000_actual_41086a1800000000;value_mismatch_chain_1_lane_2_expected_41086a0800000000_actual_41086a1800000000;value_mismatch_chain_1_lane_3_expected_41086a0800000000_actual_41086a1800000000;value_mismatch_chain_2_lane_0_expected_41086a0800000000_actual_41086a1800000000;value_mismatch_chain_2_lane_1_expected_41086a0800000000_actual_41086a1800000000;value_mismatch_chain_2_lane_2_expected_41086a0800000000_actual_41086a1800000000;value_mismatch_chain_2_lane_3_expected_41086a0800000000_actual_41086a1800000000;value_mismatch_chain_3_lane_0_expected_41086a0800000000_actual_41086a2000000000;value_mismatch_chain_3_lane_1_expected_41086a0800000000_actual_41086a2000000000;value_mismatch_chain_3_lane_2_expected_41086a0800000000_actual_41086a2000000000;value_mismatch_chain_3_lane_3_expected_41086a0800000000_actual_41086a2000000000 |
| add | 4 | independent | 8 | warmup_treatment_output_failed | 0/0/7 | 0 | — | — | treatment_value_mismatch_chain_4_lane_0_expected_408f480000000000_actual_408f500000000000;value_mismatch_chain_4_lane_1_expected_408f480000000000_actual_408f500000000000;value_mismatch_chain_4_lane_2_expected_408f480000000000_actual_408f500000000000;value_mismatch_chain_4_lane_3_expected_408f480000000000_actual_408f500000000000 |
| fma | 1 | dependent | 1 | passed | 0/7/0 | 0 | — | — | treatment_value_mismatch_chain_0_lane_0_expected_41086a0800000000_actual_41086a4800000000 |
| fma | 2 | dependent | 1 | passed | 2/5/0 | 2 | 5.3314 [5.3005,5.3622] | 3.0029 [2.9386,3.0673] | treatment_value_mismatch_chain_0_lane_0_expected_41086a0800000000_actual_41086ab000000000;value_mismatch_chain_0_lane_1_expected_41086a0800000000_actual_41086ab000000000 |
| fma | 3 | dependent | 1 | passed | 1/6/0 | 1 | 5.4498 [5.4498,5.4498] | 3.1865 [3.1865,3.1865] | treatment_value_mismatch_chain_0_lane_0_expected_41086a0800000000_actual_41086a1000000000;value_mismatch_chain_0_lane_1_expected_41086a0800000000_actual_41086a1000000000;value_mismatch_chain_0_lane_2_expected_41086a0800000000_actual_41086a1000000000 |
| fma | 4 | dependent | 1 | passed | 1/6/0 | 1 | 5.6553 [5.6553,5.6553] | 3.4031 [3.4031,3.4031] | treatment_value_mismatch_chain_0_lane_0_expected_41086a0800000000_actual_41086a1000000000;value_mismatch_chain_0_lane_1_expected_41086a0800000000_actual_41086a1000000000;value_mismatch_chain_0_lane_2_expected_41086a0800000000_actual_41086a1000000000;value_mismatch_chain_0_lane_3_expected_41086a0800000000_actual_41086a1000000000 |
| fma | 1 | independent | 2 | passed | 1/6/0 | 1 | 2.6510 [2.6510,2.6510] | 1.5052 [1.5052,1.5052] | treatment_value_mismatch_chain_0_lane_0_expected_41086a0800000000_actual_41086a6000000000;value_mismatch_chain_1_lane_0_expected_41086a0800000000_actual_41086ab000000000 |
| fma | 1 | independent | 4 | passed | 0/7/0 | 0 | — | — | treatment_value_mismatch_chain_0_lane_0_expected_41086a0800000000_actual_41086a9800000000;value_mismatch_chain_1_lane_0_expected_41086a0800000000_actual_41086a1000000000;value_mismatch_chain_2_lane_0_expected_41086a0800000000_actual_41086a1800000000;value_mismatch_chain_3_lane_0_expected_41086a0800000000_actual_41086af000000000 |
| fma | 1 | independent | 8 | passed | 0/7/0 | 0 | — | — | treatment_value_mismatch_chain_0_lane_0_expected_41086a0800000000_actual_41086a7000000000;value_mismatch_chain_1_lane_0_expected_41086a0800000000_actual_41086a3800000000;value_mismatch_chain_2_lane_0_expected_41086a0800000000_actual_41086a9000000000;value_mismatch_chain_3_lane_0_expected_41086a0800000000_actual_41086a3000000000;value_mismatch_chain_4_lane_0_expected_41086a0800000000_actual_41086a7800000000;value_mismatch_chain_5_lane_0_expected_41086a0800000000_actual_41086a3000000000;value_mismatch_chain_6_lane_0_expected_41086a0800000000_actual_41086a9800000000;value_mismatch_chain_7_lane_0_expected_41086a0800000000_actual_41086a2800000000 |
| fma | 2 | independent | 2 | passed | 0/7/0 | 0 | — | — | treatment_value_mismatch_chain_0_lane_0_expected_41086a0800000000_actual_41086a6000000000;value_mismatch_chain_0_lane_1_expected_41086a0800000000_actual_41086a6000000000 |
| fma | 2 | independent | 4 | passed | 0/7/0 | 0 | — | — | treatment_value_mismatch_chain_0_lane_0_expected_41086a0800000000_actual_41086a2800000000;value_mismatch_chain_0_lane_1_expected_41086a0800000000_actual_41086a2800000000;value_mismatch_chain_1_lane_0_expected_41086a0800000000_actual_41086a7800000000;value_mismatch_chain_1_lane_1_expected_41086a0800000000_actual_41086a7800000000;value_mismatch_chain_2_lane_0_expected_41086a0800000000_actual_41086a3800000000;value_mismatch_chain_2_lane_1_expected_41086a0800000000_actual_41086a3800000000;value_mismatch_chain_3_lane_0_expected_41086a0800000000_actual_41086a6000000000;value_mismatch_chain_3_lane_1_expected_41086a0800000000_actual_41086a6000000000 |
| fma | 2 | independent | 8 | warmup_treatment_output_failed | 0/0/7 | 0 | — | — | treatment_value_mismatch_chain_3_lane_0_expected_408f480000000000_actual_408f500000000000;value_mismatch_chain_3_lane_1_expected_408f480000000000_actual_408f500000000000 |
| fma | 3 | independent | 2 | passed | 0/7/0 | 0 | — | — | treatment_value_mismatch_chain_0_lane_0_expected_41086a0800000000_actual_41086a2000000000;value_mismatch_chain_0_lane_1_expected_41086a0800000000_actual_41086a2000000000;value_mismatch_chain_0_lane_2_expected_41086a0800000000_actual_41086a2000000000;value_mismatch_chain_1_lane_0_expected_41086a0800000000_actual_41086a3800000000;value_mismatch_chain_1_lane_1_expected_41086a0800000000_actual_41086a3800000000;value_mismatch_chain_1_lane_2_expected_41086a0800000000_actual_41086a3800000000 |
| fma | 3 | independent | 4 | passed | 0/7/0 | 0 | — | — | treatment_value_mismatch_chain_0_lane_0_expected_41086a0800000000_actual_41086a1800000000;value_mismatch_chain_0_lane_1_expected_41086a0800000000_actual_41086a1800000000;value_mismatch_chain_0_lane_2_expected_41086a0800000000_actual_41086a1800000000;value_mismatch_chain_1_lane_0_expected_41086a0800000000_actual_41086a1000000000;value_mismatch_chain_1_lane_1_expected_41086a0800000000_actual_41086a1000000000;value_mismatch_chain_1_lane_2_expected_41086a0800000000_actual_41086a1000000000;value_mismatch_chain_2_lane_0_expected_41086a0800000000_actual_41086a1800000000;value_mismatch_chain_2_lane_1_expected_41086a0800000000_actual_41086a1800000000;value_mismatch_chain_2_lane_2_expected_41086a0800000000_actual_41086a1800000000;value_mismatch_chain_3_lane_0_expected_41086a0800000000_actual_41086a1000000000;value_mismatch_chain_3_lane_1_expected_41086a0800000000_actual_41086a1000000000;value_mismatch_chain_3_lane_2_expected_41086a0800000000_actual_41086a1000000000 |
| fma | 3 | independent | 8 | passed | 0/7/0 | 0 | — | — | treatment_value_mismatch_chain_0_lane_0_expected_41086a0800000000_actual_41086b4000000000;value_mismatch_chain_0_lane_1_expected_41086a0800000000_actual_41086b4000000000;value_mismatch_chain_0_lane_2_expected_41086a0800000000_actual_41086b4000000000;value_mismatch_chain_1_lane_0_expected_41086a0800000000_actual_41086a3800000000;value_mismatch_chain_1_lane_1_expected_41086a0800000000_actual_41086a3800000000;value_mismatch_chain_1_lane_2_expected_41086a0800000000_actual_41086a3800000000;value_mismatch_chain_3_lane_0_expected_41086a0800000000_actual_410869a800000000;value_mismatch_chain_3_lane_1_expected_41086a0800000000_actual_410869a800000000;value_mismatch_chain_3_lane_2_expected_41086a0800000000_actual_410869a800000000;value_mismatch_chain_4_lane_0_expected_41086a0800000000_actual_41086a4000000000;value_mismatch_chain_4_lane_1_expected_41086a0800000000_actual_41086a4000000000;value_mismatch_chain_4_lane_2_expected_41086a0800000000_actual_41086a4000000000;value_mismatch_chain_5_lane_0_expected_41086a0800000000_actual_41086a2000000000;value_mismatch_chain_5_lane_1_expected_41086a0800000000_actual_41086a2000000000;value_mismatch_chain_5_lane_2_expected_41086a0800000000_actual_41086a2000000000;value_mismatch_chain_6_lane_0_expected_41086a0800000000_actual_410869d000000000;value_mismatch_chain_6_lane_1_expected_41086a0800000000_actual_410869d000000000;value_mismatch_chain_6_lane_2_expected_41086a0800000000_actual_410869d000000000;value_mismatch_chain_7_lane_0_expected_41086a0800000000_actual_41086a3000000000;value_mismatch_chain_7_lane_1_expected_41086a0800000000_actual_41086a3000000000;value_mismatch_chain_7_lane_2_expected_41086a0800000000_actual_41086a3000000000 |
| fma | 4 | independent | 2 | passed | 0/7/0 | 0 | — | — | treatment_value_mismatch_chain_0_lane_0_expected_41086a0800000000_actual_41086ab800000000;value_mismatch_chain_0_lane_1_expected_41086a0800000000_actual_41086ab800000000;value_mismatch_chain_0_lane_2_expected_41086a0800000000_actual_41086ab800000000;value_mismatch_chain_0_lane_3_expected_41086a0800000000_actual_41086ab800000000 |
| fma | 4 | independent | 4 | passed | 0/7/0 | 0 | — | — | treatment_value_mismatch_chain_0_lane_0_expected_41086a0800000000_actual_41086a2800000000;value_mismatch_chain_0_lane_1_expected_41086a0800000000_actual_41086a2800000000;value_mismatch_chain_0_lane_2_expected_41086a0800000000_actual_41086a2800000000;value_mismatch_chain_0_lane_3_expected_41086a0800000000_actual_41086a2800000000;value_mismatch_chain_1_lane_0_expected_41086a0800000000_actual_41086a2000000000;value_mismatch_chain_1_lane_1_expected_41086a0800000000_actual_41086a2000000000;value_mismatch_chain_1_lane_2_expected_41086a0800000000_actual_41086a2000000000;value_mismatch_chain_1_lane_3_expected_41086a0800000000_actual_41086a2000000000;value_mismatch_chain_2_lane_0_expected_41086a0800000000_actual_41086a1800000000;value_mismatch_chain_2_lane_1_expected_41086a0800000000_actual_41086a1800000000;value_mismatch_chain_2_lane_2_expected_41086a0800000000_actual_41086a1800000000;value_mismatch_chain_2_lane_3_expected_41086a0800000000_actual_41086a1800000000;value_mismatch_chain_3_lane_0_expected_41086a0800000000_actual_41086a1000000000;value_mismatch_chain_3_lane_1_expected_41086a0800000000_actual_41086a1000000000;value_mismatch_chain_3_lane_2_expected_41086a0800000000_actual_41086a1000000000;value_mismatch_chain_3_lane_3_expected_41086a0800000000_actual_41086a1000000000 |
| fma | 4 | independent | 8 | warmup_treatment_output_failed | 0/0/7 | 0 | — | — | treatment_value_mismatch_chain_6_lane_0_expected_408f480000000000_actual_408f500000000000;value_mismatch_chain_6_lane_1_expected_408f480000000000_actual_408f500000000000;value_mismatch_chain_6_lane_2_expected_408f480000000000_actual_408f500000000000;value_mismatch_chain_6_lane_3_expected_408f480000000000_actual_408f500000000000 |
| mul | 1 | dependent | 1 | passed | 7/0/0 | 7 | 5.2721 [5.0002,5.6816] | 3.2435 [2.7239,3.4862] | — |
| mul | 2 | dependent | 1 | passed | 7/0/0 | 7 | 5.2465 [5.0002,5.3381] | 2.9263 [2.6612,3.3380] | — |
| mul | 3 | dependent | 1 | passed | 7/0/0 | 7 | 5.1786 [5.0002,5.2723] | 2.8590 [2.7243,3.2719] | — |
| mul | 4 | dependent | 1 | passed | 7/0/0 | 7 | 5.1646 [5.0002,5.3367] | 2.7887 [2.7248,3.3365] | — |
| mul | 1 | independent | 2 | passed | 7/0/0 | 7 | 2.5902 [2.5001,2.6741] | 1.4296 [1.3616,1.6741] | — |
| mul | 1 | independent | 4 | passed | 7/0/0 | 7 | 1.5456 [1.5001,1.5857] | 0.9654 [0.9139,1.0856] | — |
| mul | 1 | independent | 8 | passed | 7/0/0 | 7 | 1.2793 [1.2501,1.2926] | 0.9897 [0.9657,1.0425] | — |
| mul | 2 | independent | 2 | passed | 7/0/0 | 7 | 2.6116 [2.5001,2.6371] | 1.4736 [1.3614,1.6370] | — |
| mul | 2 | independent | 4 | passed | 7/0/0 | 7 | 1.5455 [1.5001,1.5888] | 0.9653 [0.9096,1.0887] | — |
| mul | 2 | independent | 8 | passed | 7/0/0 | 7 | 1.2710 [1.2501,1.2931] | 0.9793 [0.9577,1.0431] | — |
| mul | 3 | independent | 2 | passed | 7/0/0 | 7 | 2.5824 [2.5001,2.6685] | 1.3962 [1.3624,1.6684] | — |
| mul | 3 | independent | 4 | passed | 7/0/0 | 7 | 2.0415 [2.0001,2.0855] | 1.4577 [1.4309,1.5854] | — |
| mul | 3 | independent | 8 | passed | 7/0/0 | 7 | 2.0292 [2.0076,2.0420] | 1.7394 [1.7231,1.7919] | — |
| mul | 4 | independent | 2 | passed | 7/0/0 | 7 | 2.5904 [2.5001,2.6762] | 1.4300 [1.3623,1.6761] | — |
| mul | 4 | independent | 4 | passed | 7/0/0 | 7 | 2.0417 [2.0001,2.0844] | 1.4582 [1.4310,1.5844] | — |
| mul | 4 | independent | 8 | passed | 7/0/0 | 7 | 2.0309 [2.0000,2.0429] | 1.7409 [1.7156,1.7928] | — |

## Interpretation

All scalar operation cases passed (84/84 repeats). All vector multiply cases passed (84/84). Vector add had 87 failed repeats; vector FMA had 93. Five vector warmups failed, causing 35 planned repeats to be skipped. Every attempted vector row reported actual VL equal to requested VL; observed failures were treatment-value mismatches. Partial per-case vector medians are diagnostic only and do not establish reliable vector timing or explain the fault. The complete metrics and exact mismatch strings are in `summary.json`.

## Preliminary hardware observation

The correctness-passing RVV multiply cases provide the only complete vector
operation family in this run. All 84 repeats passed. The table keeps both raw
loop cycles and empty-loop-adjusted cycles per vector instruction across
independent-chain counts:

| VL | Predicted DLEN128 groups | Adjusted cycles/op, chains 2 / 4 / 8 | Raw cycles/op, chains 2 / 4 / 8 |
|---:|---:|---:|---:|
| 1 | 1 | 1.430 / 0.965 / 0.990 | 2.590 / 1.546 / 1.279 |
| 2 | 1 | 1.474 / 0.965 / 0.979 | 2.612 / 1.545 / 1.271 |
| 3 | 2 | 1.396 / 1.458 / 1.739 | 2.582 / 2.042 / 2.029 |
| 4 | 2 | 1.430 / 1.458 / 1.741 | 2.590 / 2.042 / 2.031 |

At one predicted group, raw cycles/op fall from two to four chains and change
little at eight; this is consistent with approaching a throughput plateau by
four chains. At two groups, raw cycles/op are nearly flat from four to eight
chains, and their repeat ranges overlap. The adjusted VL3/VL4 medians rise from
about 1.46 to 1.74 cycles/op at eight chains, but the control loop has roughly
455k fixed cycles. Dividing that control by twice as many chain-operations
makes the subtraction sensitive to chain count. Therefore the adjusted rise
is not sufficient evidence of a real 4-to-8-chain throughput regression. The
empty-loop control is diagnostic, not a cycle-for-cycle shadow of the operation
loop.

There is no independent one-chain vector case in this suite: the one-chain
measurements are dependent chains and include recurrence latency. Compare the
throughput series only across independent-chain counts 2, 4, and 8. The passing
multiply medians are consistent with throughput approaching a plateau by four
chains for one predicted DLEN128 group. At two groups, raw timing does not
resolve a 4-to-8-chain penalty. These data do not support assuming that adding
independent work eliminates the extra execution-group demand, either.

The one-group versus two-group split is directionally consistent with a
DLEN128 demand effect, but is not proportional 1:2 cycle scaling. A pipelined
FP lane can overlap work from independent chains; the two 128-bit groups of a
wider instruction can also overlap with other pipeline activity. The eight
chain result could reflect issue, register-bank, scheduling, loop-body, or
control-subtraction effects; this run cannot distinguish them. Setup is
outside the timer; output stores and a completion fence are inside. These are
completed loop measurements, not isolated FU latency. The repeats are within
one guest boot, not independent-run samples. Do not map them directly to GCC
cost units.

The dependent multiply cases show a different trend and should be interpreted
as latency plus loop/observation overhead, not throughput.

The target-only add/FMA mismatches leave those two operation families
uncharacterized. No root cause is established. Do not compare their failed
rows to the passing multiply timing, and do not infer that all Saturn FP
arithmetic is incorrect from this single suite run.

## Multiply throughput interpretation

All 84 vector-multiply repeats across VL1–4 passed, with actual VL matching
requested VL. The suite's one-chain case is a dependent recurrence; independent
throughput comparisons use 2, 4, and 8 chains. Each repeat times 200,000 loop
iterations. Setup, `vsetvli`, and accumulator initialization are outside the
cycle window; result stores and a completion fence are inside it.

At four independent chains, the median adjusted rate is about 0.965 cycles per
vector instruction for the predicted one-group VL1/2 cases and 1.458 for the
two-group VL3/4 cases. At eight chains the adjusted medians are about 0.98–0.99
and 1.74, respectively. The raw medians tell a more cautious story: one-group
rates fall from about 1.546 at four chains to 1.275 at eight, while two-group
rates are nearly flat at 2.042 and 2.030. The empty-loop control's per-op
contribution falls from about 0.569 to 0.284 cycles between those chain counts,
so subtraction largely creates the apparent one-group plateau and the
adjusted two-group increase. The two-group raw repeat ranges overlap.

Thus the data are compatible with approaching a one-group throughput plateau
by four chains and show no detected 4-to-8-chain gain for two groups, but the
control subtraction is sensitive enough that neither is a firm saturation
measurement. One-group versus two-group medians are directionally higher but
not 2x: raw ratios are about 1.32 at four chains and 1.59 at eight; at two
chains the groups are similar. Pipeline overlap and fixed loop/control work
can explain sublinear scaling, but the suite does not isolate functional-unit
latency. These are repeated samples within a single guest boot, not
independent-run variation. Do not convert them to GCC cost units.

# Per-benchmark progress — December 6, 2026

These are maxima among the correct hardware measurements collected so far.
Speedup is `100 * (original guest runtime / candidate guest runtime - 1)`.
Different cells can use different compiler profiles, cores and input sizes.
They cannot be combined into one compiler's score or a full-SPEC result.

| SPEC CPU2017 benchmark | Best train screen | Train with three repeat keys | Best reference observation |
| --- | ---: | ---: | ---: |
| 602.gcc_s | +0.37% (LargeBOOM) | +0.32% (LargeBOOM) | -0.07% (LargeBOOM; regression) |
| 605.mcf_s | +0.08% (MegaBOOM) | Not established | Not compared |
| 625.x264_s | +13.55% (LargeBOOM) | Pending | Pending |
| 631.deepsjeng_s | +1.59% (LargeBOOM) | Pending | Pending |
| 641.leela_s | +8.35% (LargeBOOM) | +8.04% (LargeBOOM) | +8.14% (MegaBOOM) |
| 648.exchange2_s | +7.17% (MegaBOOM) | +6.89% (MegaBOOM) | +6.16% (MegaBOOM) |

The train-screen column uses each profile's recorded screening median, with
matching original controls from the same study and physical-worker grouping.
Screening repetition counts vary between studies; the new architecture batch
screens once. A screening maximum is a candidate for confirmation, not evidence
of a repeatable gain. MCF's 0.08% is too small to establish a useful improvement.
Three repeat keys include a reused screening observation plus independent later
keys; reused artifacts do not become extra independent measurements. Small GCC
differences likewise do not establish statistical significance.

Reference observations use the selected profiles and canonical reference inputs,
with limited repeats. They are not the reference performance of whichever
compiler happened to win a training cell. No reference improvement was observed
for GCC in these selected architecture profiles. XZ passed functional test-input
validation, but has no measured optimization gain. Other integer and floating
point speed workloads have no complete optimization comparison yet.

The full identities, original/candidate runtimes where available, study labels,
and metric values are in [the machine-readable maxima](data/benchmark-maxima-20261206.json).
Supporting snapshots are [the completed architecture study](data/dual-boom-20261117.json),
[targeted workload screens](data/spec-expansion-20261128.json),
[earlier scalar studies](data/spec-estimates.json), and
[70 completed follow-up campaigns](data/progress-20261103.json). The historic
follow-up filename is retained; its snapshot was refreshed on December 6.
The [data manifest](data/manifest.json) records content hashes.

For a single compiler across a fixed workload set, the completed November 17
study measured:

| Core | GCC/Leela/Exchange2 confirmed train aggregate | Reference aggregate |
| --- | ---: | ---: |
| MegaBOOM | +2.09% | +2.55% |
| LargeBOOM | +2.87% | +2.45% |

The later X264/DeepSjeng/Leela study has best train screening aggregates of
**+6.16% MegaBOOM** and **+7.60% LargeBOOM**, with confirmation incomplete.
The previous tables already scored +5.36% and +7.55% on that mix. Thus the new
search's incremental screening improvements are 0.764% and 0.042% respectively.
The different benchmark mix and input sizes prevent a direct interpretation as
an increase from the earlier reference aggregate.

Completed results lost during head-side disk exhaustion were recovered from
their exact original FPGA execution checkpoints and freshly validated. Recovery
did not rerun the jobs or create independent observations. The launchers are
waiting for operator authentication. No 8% full-suite gain has been demonstrated.

All SPEC numbers here are partial-suite FPGA research estimates with custom
timing, not official reportable SPEC scores. No licensed source, inputs, outputs,
binaries, raw logs, credentials or deployment configuration are included.

# Integrated CHIA Saturn cost model V1

This is the first frozen, modular evaluation profile assembled from existing
work. It does not make every exploratory mechanism active and it does
not change the compiler default. The current rolling baseline remains the
exact Saturn parent until promotion gates pass.

## Model hierarchy and reproducibility

`model.json` binds the target, external stock GCC driver and `cc1`, Saturn
parent GCC binaries, the historical 28-parameter numerical-only record, four
explicit profiles, and local evaluation receipts. The stock binary identities
and version are fixed, but a clean source-tree provenance is not established.
`inventory.json` snapshots every proposal mechanism in registry v17
and the broader architectural categories in the research plan; it also names
all 28 parameters from the completed legacy review and preserves their parent
defaults in V1. Historical
registry snapshots remain immutable. `benchmark-suite.json` defines fixed
calibration, validation, and reserved-generalization groups and prohibits
silently omitting failed executions.

The historical name `saturn-integrated-profile-v2` referred to a two-term
profile, not model version 2. Integrated CHIA V1 gives that frozen profile a
stable model identity while preserving the old artifact and path.
The two component parameter ideas were proposed independently by CHIA; this
composite and its V1 identity were assembled by the coordinator. It is not
evidence that CHIA autonomously designed or evaluated the integrated model.

## V1 components

The experimental V1 setting is direct-strided entry=8 and integer DIV/REM
element cost=4. Indexed setup stays 1, direct-strided issue/request stay 0/1,
and the other components inherit the Saturn parent's behavior. The two
candidate terms are independently configurable through the same GCC driver;
the `entry8_ablation` and `div_element4_ablation` profiles isolate them.

The entry term has limited, mixed trip-count evidence; DIV/REM element cost=4
has two exploratory N=12 boots but lacks held-out generalization and the N64
attempt did not reach workload execution. Therefore V1 is a reproducible
experimental model, **not a validated improvement and not the rolling
baseline**. No FP, reduction, width, segmented, store-only, or loop-control
coefficient was added simply because it was investigated.

## Existing local evaluation

The referenced V2 factorial build matrix already evaluates parent, entry-only,
DIV-only, and integrated profiles on direct-strided kernels, DIV/REM N=8, and
an unchanged reduction sentinel. All four cells passed their local QEMU
functional oracles. The unrelated coefficient leaves each isolated kernel
ELF unchanged; the integrated ELF equals the corresponding single-mechanism
ELF for each of those separate workloads. This attributes main effects but
cannot test cross-mechanism interactions because no workload contains both
mechanisms. QEMU cycle output is discarded.

The stock-vs-Saturn portable-TSVC screen is a compiler screen under matched
flags, not an integrated-profile target comparison. Its Saturn compiler used
`-mtune=saturn-refv256d128`; that patched compiler with Rocket tuning must not
be mislabeled as external stock. A separate comparison compiled the same
direct-strided and DIV/REM C sources with the hash-bound external stock
driver/`cc1`. Direct-strided passed its full oracle. DIV/REM passed its
post-oracle but failed the QEMU scale gate, so its timing was suppressed. The
N=8 direct-strided and DIV/REM functions show stock/parent/V1 codegen
differences; all QEMU cycles were discarded. The artifact hashes and results
are in the initial evaluation record. There is no stock target timing.

The original 28-parameter numerical-only candidate remains a required
comparison role, but its exact coefficient vector and matched portable-TSVC
build have not been reconstructed. Existing SPEC candidates do not supply a
matched TSVC result. The suite records this missing role rather than silently
substituting another binary or claiming a comparison.

## Promotion and rollback

Before evaluation, freeze candidate settings and thresholds based on observed
measurement variability. A promotion requires build and independent
correctness passes, target correctness, valid per-kernel scaling/completion,
repeatable target results, acceptable performance across the fixed suite,
held-out generalization, no unexplained major regression, and clear
attribution. Until then, the parent remains the rolling baseline. Every model
version keeps its full configuration and references so it can be restored
without changing historical artifacts.

# SPEC application evaluation checkpoint — Dec 4, 2026

### Saturn-tune provenance correction (after 15:22 UTC)

An audit of the role build receipts found a material configuration error in
the earlier MCF application candidates. The bundles labeled parent and
integrated V2 were compiled with `-mtune=rocket`, so the GCC build's
Saturn-specific cost hooks were disabled. They are not valid evaluations of
the Saturn cost model. This correction supersedes their earlier description
as Saturn-aware application candidates; their artifacts and failed hardware
receipts remain preserved as historical records.

The cause is explicit in the pinned GCC source: `riscv_saturn_tune` is set
only when the selected tune is `saturn-refv256d128` (`riscv.cc` in the GCC
15.1 experimental source), and `riscv_use_native_gather_scatter_cost()`
returns that flag. The old MCF build receipts record `target_tune: rocket`;
their manifests also lack the schema-2 model identity. Consequently, the
custom direct-strided and Saturn DIV/REM costing paths were not selected for
those old executables. The numerical-only candidate intentionally keeps the
Rocket tune and remains a conventional numerical-search comparison, subject
to its own later matched target evaluation.

A new, separate MCF test build was produced with an explicit final
`-mtune=saturn-refv256d128` option and the existing integrated-V2 wrapper.
This does not repair or reproduce the old bundles. The parent and integrated
V2 executables are byte-identical at SHA-256
`c61c287d73a87f9916d7e419770bcb4f59b53f439b19d3f9073ff1eb5784e294`;
therefore they are one executable and must not receive duplicate hardware
runs. Both exact executables pass the MCF test-input QEMU correctness check:
stdout SHA-256 `b8a0d3ecba350c7f07063bb58799fa579fe46a2e5911b12fdfffdbf7f1895a6c`
and `mcf.out` SHA-256
`b272028fe374deea3865a5d29e71762a6c974558e97606b40292ed9744010530`, which
match the official test references. QEMU is functional validation, not
performance evidence.

The corrected build's exact binary, logs and vectorizer dumps remain on
private scratch. The executable has 220 static RVV instructions; five of 11
translation-unit vectorizer dumps report a vectorized loop. These static
counts do not establish runtime hotness. No target run or application-cycle
measurement has been made with this corrected build. Before hardware use,
the candidate needs a fresh strict bundle with complete schema-2 provenance,
correct role flags, exact official input/output hashes, new stage identities,
and current worker preflight. Do not reuse the old parent/integrated stage
IDs or claim that this local build improves MCF.

The strict bundle path was checked directly. Existing stock and numerical-only
MCF bundles pass local schema-1 validation with their exact ELFs and official
test inputs. The corrected Saturn-tune ELF does not yet have an admissible
schema-2 compiler/model snapshot: the retained structural manifest records
`independent-source-review-passed`, while the verifier requires an `approved`
review bound to the exact composite patch digest. Keep the candidate out of a
hardware comparison until that provenance receives a real review and is
packaged. No verifier rule was changed.

### Corrected-tune NAB decision trace (16:15 UTC)

To check the workload with more FP and memory activity, parent and integrated
V2 NAB test executables were rebuilt with the same existing GCC build and
final `-mtune=saturn-refv256d128`. Both passed the official NAB test oracle in
QEMU/specdiff. Their ELF hashes are identical
(`fd9edc3d8581ce7de4ef0abdc0026c66800c8f8f15827ca03858fe1701256084`), so a
hardware run cannot distinguish those two models on this input.

The integrated V2 cost overrides are reachable: its vectorizer dumps record
23 direct-strided entry charges (12 loads and 11 stores across 11 source
sites), changing each from zero to eight. In the affected `molio.c`,
`molutil.c`, and `select_atoms.c` dumps, selected prologue/outside totals rise;
the decisions and final ELF do not change. The DIV element override produces
no observable vectorizer-record or ELF change for NAB test. Both parent and
integrated emit 71 vectorized-loop records (48 unique records in these dumps),
versus 64 records (42 unique) in the earlier Rocket-tuned parent. That last
difference is the Saturn tune selection and is not attributable to integrated
V2 coefficients. These static counts do not establish dynamic importance or
performance.

QEMU ran the corrected ELF against the official test `hkrdenq.prm`/`.pdb` and
the SPEC `specdiff` tolerance check passed; the output hash matches the
official reference. This remains functional/codegen validation only. The
candidate has no admitted schema-2 composite-model bundle, and no target run
or application-cycle measurement was made. Full compiler, input, output,
coefficient and dump evidence is in
[`nab-saturn-tune-codegen-20261204.json`](hardware_review/characterization/nab-saturn-tune-codegen-20261204.json).

An existing instrumented MCF profile gives a useful but incomplete hotness
screen. Its binary is Rocket-tuned and has GCOV instrumentation, and the
retained profile artifacts do not bind the exact input bundle, so its counts
are diagnostic line/loop executions rather than validated workload time
shares. In that profile, `pbeampp.c:131` executes about 309 million iterations;
the corrected Saturn-tune vectorizer dump says this loop was not vectorized
because GCC cannot compute its iteration count. This is a loop-form/capability
barrier, not a profitability-cost rejection. A different loop,
`implicit.c:566`, is vectorized by the corrected build and has about 38 million
iterations in the retained profile. `psimplex.c:163` is vectorized and counted
about 40,600 iterations, while the vectorized `psimplex.c:104` path was not
executed in this profile. These counts do not predict cycle share, but they
show why static loop counts alone are inadequate and why the current memory
coefficients may not affect MCF's hottest scan. Preserve the profile as a
screen, then bind a fresh diagnostic run to the exact official input before
using it to choose application candidates.

### Superseding bundle and second-pilot update (13:20 UTC)

An audit found the earlier c5 stock role-2 bundle described below was still
invalid: its `payload/input.in` hash is the expected stdout `inp.out` hash
`b8a0d3...95a6c`, and its oracle list contains only `mcf.out`. The earlier
statement that c5 used the official input and both output oracles is
incorrect. Preserve c5 and its receipt as a superseded artifact; do not use
it for hardware evaluation. The corrected r8 packages are for SPEC CPU2017
`605.mcf_s`; their input and both output hashes match the files in the
successful `605.mcf_s` test run directory and the existing `505.mcf_r` test
fixture. The stock bundle uses input hash `c9b31a...2d9cd` and both output
references, with manifest
`62f3b9f0494c32ea8363ea738e59cf14ee941d877308688e2c567150548ecca6`. The
parent and numerical-only r8 bundles also use that exact input and both
oracles. All three exact bundles pass QEMU and strict intake.

Fresh rootbound-r5 sample-004 stages use those r8 bundles. The numeric-only
role on worker 2 panicked during `rcS` before the FireMarshal launch marker.
The stock role on worker 1 reached the `S99run` launch marker, then panicked
in `__schedule`; that marker does not prove the MCF executable started. Both
exact guests were stopped through the reviewed cleanup path, both workers
passed idle postflight, and only their two failed worker-side image copies
were removed. UART, receipt, failure archives and cleanup receipts are
preserved privately with verified hashes. Neither attempt produced a valid
output or cycle row, so there is still no valid MCF performance sample. See
the live execution details and hashes in `SATURN_COORDINATION.md` and the
machine-readable record `hardware_review/application-evaluation-20261204.json`.

## Status

The first MCF and NAB stock pilots do not provide performance evidence. Both
fail at the workload or guest gate, for separate reasons. Their raw evidence is
preserved outside Git. The accepted Saturn AGFI and driver remain unchanged;
both workers passed idle postflight after the attempts.

## MCF stock sample 2: reject for incorrect bundle input

Worker 1 ran stage `saturn-spec-2c3ff63f6fcebc9f101a91b4`, image
`2c3ff63f6fcebc9f101a91b4372b7e36a7cff2e53c5b73e7fdd72e89f70352ab`, plan
SHA-256 `e02638b9...`. The guest reached the MCF invocation, but MCF printed
`read error, exit`; its command status was 255. The wrapper reported a cycle
delta of 1,774,430, but that row is invalid because the workload rejected its
input. Do not compare or average it as a timing sample.

The bundle producer copied the output `inp.out` (SHA-256
`b8a0d3ec...95a6c`) into the input slot. That file is SPEC's expected stdout,
not MCF's test input. The official test input `inp.in` is 1,163,146 bytes with
SHA-256 `c9b31a805bfc70c771f53eecbe9531cd7b7e3fb9ecf591eec505bb1dee82d9cd`.
The old manifest also omitted the `inp.out` oracle and described only
`mcf.out`.

The producer correction now sources `inp.in` from the official `505.mcf_r`
test data, packages both expected outputs (`inp.out` and `mcf.out`), and checks
the exact packaged ELF/input/output combination under QEMU before setting
validation status to passed. ISA metadata comes from the independent
RISC-V `readelf` and `objdump` audit. The CLI takes one compiler role and its
own SPEC output root, preventing scalar/vector role lookup from crossing build
trees.

Corrected stock role-2 bundle:

- Manifest SHA-256: `c5bf689d86d0cd53cae5733a7c1b8d2fe60b3745b755c5b5dcd68636cd3c2518`
- ELF SHA-256: `2a1a5f608d44c27090079ab60a089f2a91f23491a0aae143e9fe4448454d273e`
- Input `inp.in`: `c9b31a805bfc70c771f53eecbe9531cd7b7e3fb9ecf591eec505bb1dee82d9cd`
- Expected `inp.out`: `b8a0d3ecba350c7f07063bb58799fa579fe46a2e5911b12fdfffdbf7f1895a6c`
- Expected `mcf.out`: `b272028fe374deea3865a5d29e71762a6c974558e97606b40292ed9744010530`
- Exact QEMU outputs matched both references; the standard private bundle
  intake verified the manifest, file hashes, ELF attributes/instructions,
  invocation identity, and SPEC success log.

The matching scalar role-1 bundle was also regenerated from its own exact
SPEC output root and passed the same QEMU and intake checks. Its manifest SHA
is `7ca650b0350ed8da6735bfe7dce2a8e84fb0e00f2c98e49333b6dbe0df371ccc`, ELF
SHA is `ad6151c2265cb429d193d6e15d969bca2fb577da6c33524426e989fff17f8210`,
and the independent ISA audit found zero RVV instructions. Both role bundles
use the same official input and output references.

The existing parent and numerical-only role-3 bundles had the same wrong
input defect. Both were repaired from the official data while preserving and
revalidating their existing candidate/compiler metadata and exact ELF. The
parent candidate (`72fc8d252bf5fc4988d7089fb3ee627c`) passed QEMU and strict
intake with corrected manifest SHA
`c3d5ac4f874c9e92ad95da7dae333430c5705ee5315c8da65c123fc32ca8df9d` and ELF
SHA `8100891a988bf2ea1d5788c1953dd1ccea95604c1d39e8e7e814de216a50b9ad`.
The numerical-only candidate (`88a22f77095e368cb4e292665799f621`) passed with
manifest SHA `12f0a3e4923f7e9542b54ba55973b7866d3a33841ed905ed8b9ff40301e051ec`
and ELF SHA `f87547612516b4c3d451175fa61c9a473fe7b88d3ed4a712d117235a7e9a4ae0`.

The integrated-V2 MCF ELF has SHA
`8100891a988bf2ea1d5788c1953dd1ccea95604c1d39e8e7e814de216a50b9ad`, exactly
matching the parent ELF byte for byte. Its existing local QEMU record also has
the corrected official input and both expected output hashes. This means
integrated V2 and parent do not need separate target runs for MCF; report the
same executable identity and avoid duplicate hardware dispatch. The four
distinct MCF executables currently prepared are scalar, stock generic-vector,
parent/integrated-V2, and numerical-only. None has a valid Saturn performance
measurement yet.

This corrected bundle has not been staged or run on hardware. Historical MCF
bundles must be treated as suspect until their actual inputs and both outputs
are revalidated.

## NAB stock sample 1: reject for guest boot panic

Worker 2 ran stage `saturn-spec-06de25dbcb2f6768e525b32d`, image
`06de25dbcb2f6768e525b32d5d7d0f87c8f74c6746dd1f00d0ab9402080b6dbe`, plan
SHA-256 `af0b1994...`. Linux reached `S10mdev`; a `find` process then triggered
an illegal-instruction exception in the VFS path at guest uptime 1.273 s.
UART records `cause=2`, EPC `do_raw_spin_unlock+0x88`, and
`badaddr=0x00000000000f0007`. The watchdog captured the UART and terminated
only the exact matching guest driver.

FireSim later printed `PASSED` and the underlying manager command returned
zero. The watchdog correctly classified the guest panic as failure. No
`SATURN_SPEC_JOB_EXIT`, benchmark output, or valid cycle record exists, so this
sample contains no NAB performance result. The panic occurred before NAB's
program ran; it does not establish a relationship to NAB's vectorized code or
explain earlier TSVC timeouts.

## Private evidence and reproducibility

Raw artifacts remain outside Git:

- MCF stage result archive:
  `/scratch/trazzaque/Corey/spec-app-v2-20261204/hardware-artifacts/mcf-stock-sample002/raw-evidence.tar.gz`
  (SHA-256 `e4718c4858234ebf817054910fa6e113f25acd498a61e3b2fe88db8c7cbe2a42`).
- NAB UART and failure record:
  `/scratch/trazzaque/Corey/spec-app-v2-20261204/hardware-artifacts/nab-stock-sample001/`
  (UART SHA-256 `d6a3a92af697094a4eb866710bd2ab8880674854d0bca4d99adc01b3998f999b`).
- NAB stage receipts archive:
  `.../nab-stock-sample001/receipts/stage-evidence.tar.gz`
  (SHA-256 `aa64ce55e9d9286b24781a6dd0996f57316baafe917e480e544b6b19e9afd952`).

The corrected MCF bundle is in the private
`application-bundles-corrected-r6-20261204` and
`verified-bundles-corrected-r6-20261204` directories under
`/scratch/trazzaque/Corey/spec-app-v2-20261204`. The verified snapshot is
content-addressed by the manifest SHA above.

## Next steps

1. Regenerate MCF stock, scalar, parent, numeric-only, and integrated-model
   bundles from their exact role-specific compiler output roots. Use the
   corrected official input/output paths and verify each exact package through
   QEMU and the existing strict intake.
2. Refresh the fixed stage admission records for new unique stage IDs. Do not
   reuse either consumed pilot stage.
3. Pilot a correctness-validated MCF role on the worker that boots cleanly;
   evaluate NAB separately after its own fresh stage and preflight. Treat
   boot-time panics as failed attempts, not application performance.
4. Report workload-invocation cycles only when the guest job markers, both
   output oracles, exit status, cycle record, and clean shutdown all pass.
5. Feed those validated results into CHIA. Until then, application-level CHIA
   feedback is blocked on valid application performance measurements, while
   kernel-level proposal/measurement work continues independently.

## Failed-stage storage cleanup

After verifying each failed run against its exact stage plan and preserved raw
evidence archive, the coordinator removed only the two worker-side rootfs
copies named by each consumed stage. The manager rootfs images, raw UART/result
archives, cleanup evidence archives, accepted hardware artifacts, and all
other worker files remain preserved. Each first worker copy had guest-written
bytes and did not match the pristine image receipt; the matching rsync copy did
match. Both cases were explicitly classified as failed attempts before cleanup.

- MCF worker1 sample 2: 4,294,975,488 allocated bytes removed; fresh idle
  postflight reports 8,312,565,760 bytes free. Private cleanup receipt SHA-256
  `cc6ec9a2afa051a557bf90a1164bd903aac66118434854cbe53057d992152ea9`.
- NAB worker2 sample 1: 4,294,983,680 allocated bytes removed; fresh idle
  postflight reports 12,231,950,336 bytes free. Private cleanup receipt SHA-256
  `5b227fb6e7b3d7d191a282b29ccf71ae228c47090367aa13fa8156bd020e8461`.

Both receipts and their original evidence archives are retained under private
scratch at `/scratch/trazzaque/Corey/spec-app-v2-20261204/hardware-artifacts/`.
This storage reclamation does not turn either run into a valid performance
sample.

### CHIA application-feedback follow-up (16:35 UTC)

The existing CHIA `gpt-6-sol` structural proposer was run with hash-bound
supplementary records for the direct-strided hardware holdout, the N32 local
profitability screen, repeated DIV/REM evidence, reduction evidence, and the
corrected NAB codegen screen. Its first response proposed entry 0 to 8 again,
a comparison already evaluated, and incorrectly attributed its cited hardware
result to N8/N16/N32 although that result contains N24/N48 rows. This was
recorded and returned to CHIA as evidence. The second response revised the
proposal to entry 8 to 16, correctly describing the new N32/N48 compiler
boundary and the uncertainty of N48 performance. It is a useful, bounded
numerical candidate, not an accepted coefficient or structural change. Both
proposals and coordinator reviews are hash-bound in the characterization
records. The first response's trip-count mismatch is retained as a CHIA quality
finding rather than silently corrected in its record.

The revised proposal should proceed only as a fresh exact generic-C contract
for entry8/entry16, with N24 and direct-store controls, correctness, independent
worker/boot repeats, and target counter-scale/completion gates. The existing
one-boot N24/N48 result is exploratory. The corrected NAB parent and integrated
V2 ELFs alias, so the application screen has no performance contrast. No
application workload was dispatched and no application-cycle result exists.

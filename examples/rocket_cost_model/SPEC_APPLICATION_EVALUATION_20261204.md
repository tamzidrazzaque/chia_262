# SPEC application evaluation checkpoint — Dec 4, 2026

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

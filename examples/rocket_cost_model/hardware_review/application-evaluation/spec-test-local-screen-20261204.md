# SPEC test local compiler screen (2026-12-04)

## Purpose and scope

This is a fresh, matched local screen intended to determine whether the current
application test inputs exercise code-generation changes before spending
FireSim time. It is not an application performance result. Runs and profiling
were done with QEMU; QEMU cycle counts are not used as timing data.

The licensed SPEC source, inputs, references, ELFs, assembly, gcov files, and
logs remain private under:

`/scratch/trazzaque/Corey/spec-app-v2-20261204/`

The compiler inputs were built from the same extracted source trees and test
input bundles. Verified input bundle manifest SHA-256 values:

| Workload | Role 1 bundle | Role 2 bundle |
| --- | --- | --- |
| 605.mcf_s | `f1a745c3dd15e3097ca7f7cd6e8d011e9a444985c3a5b89404ef501d50818cb3` | `929f23b500822a642f0d79741f8a44b19868919579fa7c282e04c62eb3fad9da` |
| 644.nab_s | `3143b88095a702d2b4b028fc62b1580d8ac87db02a0cd8b6ca5bfd995d88c368` | `9aa5d0dcf54c0e4ba05b50bd22f7cd80de9812386cac55f65a5dbcf10575dde9` |

## Compared builds

Four compiler treatments were built for each workload: stock GCC, the current
Saturn parent, the previous numerical-only candidate, and integrated V2. The
same ISA, ABI, optimization settings, benchmark source, and input were used
within each workload. The core flags were `-std=c99 -march=rv64gcv_zvbb
-mabi=lp64d -mtune=rocket -mrvv-vector-bits=scalable
-fvect-cost-model=dynamic -fopt-info-vec-all -static -O3 -fopenmp
-DSPEC_OPENMP -DSPEC_LP64`; MCF additionally used
`-fno-strict-aliasing`. The Saturn model parameters were passed only to their
intended candidate build. The numerical-only build used the recorded
`scalar_to_vec=4, scalar_store=4` profile.

ELF identities:

| Workload | Stock | Saturn parent | Numerical-only | Integrated V2 |
| --- | --- | --- | --- | --- |
| MCF | `2a1a5f608d44c27090079ab60a089f2a91f23491a0aae143e9fe4448454d273e` | `8100891a988bf2ea1d5788c1953dd1ccea95604c1d39e8e7e814de216a50b9ad` | `f87547612516b4c3d451175fa61c9a473fe7b88d3ed4a712d117235a7e9a4ae0` | identical to parent |
| NAB | `479aec53e1de208e0ca5fa90de75ab4d9d11e499d1a367f42fe3ac87d207e9ec` | `6cf35aa00a1b27975c274be1d87ed5e7ad4ae77dd8175164e82e3720485cf360` | `9dcd75b5ba279731e997fc5f330828d63bf603b4cb0df4c915c031268e5ff587` | identical to parent |

V2 did not produce a distinct executable for either workload. It must not be
sent to hardware as a separate role or counted as a new evaluation. This is a
useful sensitivity result: the current integrated coefficients did not cross
these applications' compiler decision boundaries under these settings.

## Correctness

All four builds per workload exited successfully under the local QEMU test.
MCF `mcf.out` matched the official reference SHA-256
`b272028fe374deea3865a5d29e71762a6c974558e97606b40292ed9744010530`. NAB's
`hkrdenq.out` is emitted on stdout by this invocation; captured stdout matched
the official reference SHA-256
`2d580a95e2e596f2e06485149e9d91880bf47ded5a5495a366a80d4cea2a9afd` for every
role. This validates functionality for these local test invocations only; it
does not establish FireSim correctness or timing.

## Compiler decisions and emitted code

Stock and Saturn parent have identical vectorizer decision summaries for both
workloads. Parent and integrated V2 also have identical decisions. Static RVV
instruction counts are MCF 220 for stock/parent/V2 and 241 for numerical-only;
NAB 3,760 for stock/parent/V2 and 4,271 for numerical-only.

The numerical-only build changes RVV instruction sequences in four MCF
functions (`marc_arcs`, `price_out_impl`, `spec_qsort`, `suspend_impl`) and 23
NAB functions. The function-level differences are preserved in the private
disassembly. Dynamic gcov profiles were generated from separate instrumented
numerical-only diagnostic builds; they are not timing binaries and
instrumentation can perturb code generation.

The MCF test profile executes every changed function: `marc_arcs` 10 calls,
`price_out_impl` 10, `suspend_impl` 9, and `spec_qsort` 10,745,915. Gcov line
counts reach about 179 million in `price_out_impl`, 1.76 million in
`suspend_impl`, 1.73 million in `marc_arcs`, and 275 million in `spec_qsort`.
This establishes that the changed MCF regions are dynamically exercised by
the test input, but it does not establish their fraction of total cycles.

For NAB, several changed regions are exercised heavily: `mme34` is called
2,007 times and has hot lines near 747,492 executions; `md` is called twice
with hot lines near 746,000; `regcomp` is called twice and `p_bre` twice.
However, the candidate `rot4p` is called zero times, as are many changed
functions (`NAB_arc`, `NAB_ari`, `NAB_mri`, `NAB_rri`, `chirvol`,
`copystrand`, `p_ere`, `setpoint`, and others). Therefore the NAB test input
cannot evaluate the prior `rot4p` improvement. These are call/line counts,
not hardware sampling or cycle attribution.

## Official SPEC test-harness correctness pass (2026-12-04)

The matched artifacts were also built and validated through SPEC CPU2017 `runcpu` v6612 at `--size=test --action=validate`. The harness executed each static RV64 ELF with QEMU: scalar role 1 on `rv64gc`, and vector roles 2/3 on VLEN256 QEMU. This is an official SPEC correctness check, but remains local emulation and provides no Saturn performance measurement.

| Workload | Scalar role 1 | Stock GCC role 2 | Saturn parent role 3 | Numerical-only role 3 | Output check |
|---|---:|---:|---:|---:|---|
| `605.mcf_s` | pass | pass | pass | pass | all `mcf.out` hashes `b272028f…10530` |
| `644.nab_s` | pass | pass | pass | pass | all `hkrdenq.out` hashes `2d580a95…a9afd`; vector outputs match scalar byte-for-byte |

The exact executable hashes match the earlier independent local build matrix: MCF scalar `ad6151c2…f8210`, stock `2a1a5f60…d273e`, parent `8100891a…0b9ad`, numerical-only `f8754761…a4ae0`; NAB scalar `31500788…a310f`, stock `479aec53…7e9ec`, parent `6cf35aa0…5cf360`, numerical-only `9dcd75b5…e5ff587`. Thus the harness build did not change the frozen compiler identity/codegen result. The new private bundles pass the exact checked-in `saturn_spec.bundle.verify()` implementation; manifest digests are recorded in the adjacent JSON report.

Integrated V2 remains excluded as a duplicate hardware role because its MCF and NAB executables are byte-identical to Saturn parent. That means V2 has not yet demonstrated an application-level effect; a kernel-level interaction must be found before it deserves a separate app task.

## Consequences for target evaluation

1. Do not run a separate V2 hardware measurement: its ELF aliases Saturn
   parent exactly.
2. A first app target comparison should focus on distinct stock, Saturn-parent,
   and numerical-only ELFs, with workload-only target cycles, exact output
   validation, and explicit ordering/boot identities. Keep each run's
   execution provenance separate.
3. NAB test is inadequate to evaluate `rot4p`; either defer that claim or use a
   valid larger input only after its official input/reference and run path are
   admitted. Do not infer full-workload behavior from this test profile.
4. Before dispatch, create a fresh lane-admitted bundle that honestly records
   the local compiler builds and validation protocol. The existing producer
   requires SPEC success-log evidence; these QEMU checks must not be relabeled
   as `runcpu` validation. No application FireSim run was started in this
   screen.

## Reproduction artifacts

Builds, compiler logs, vectorizer dumps, ELF disassemblies, QEMU outputs, and
gcov profiles are stored privately under the scratch root above. Key paths:

- `builds/{mcf,nab}-{stock,saturn-parent,numeric-only,integrated-v2}/`
- `builds/{mcf,nab}-numeric-profile/`
- `qemu/`
- `verified-inputs/{mcf,nab}-role{1,2}/bundle/`

The independently validated FireSim worker state is not implied by this local
screen; obtain fresh formal preflight immediately before any new stage or
dispatch.

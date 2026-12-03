# TSVC s114 direct-strided cycle candidate preparation

Status: **locally validated; hardware timing not yet collected**.

## Question and comparison

This candidate tests one already observed GCC profitability boundary in TSVC
`s114`. The Saturn tune's direct-strided request cost is fixed at 3 while its
issue cost changes from 3 to 4. The matched roles are scalar Rocket-tuned GCC,
stock Rocket auto-vectorization, Saturn request=1/issue=0, Saturn request=3/
issue=3, and Saturn request=3/issue=4. All five executables were built in one
source epoch with the same compiler revision and common options. The comparison
is exploratory and has one target invocation per role; it is not a final
coefficient selection.

The previous GCC trace recorded a body cost of 31 at request=3/issue=3, with
estimated VF=8 and scalar iteration cost 4. Increasing issue cost by one moves
the estimated body to 32; `32 / 4 >= 8` reaches the vectorizer's profitability
boundary and removes vectorization for this loop. The existing opt-info and
linked-code audit found issue=4/5 binaries byte-identical in the earlier
sensitivity build. This new, matched-source build confirms the same distinction
between issue=3 and issue=4 without claiming runtime benefit.

## Local build and correctness

The fixed contract is
[`tsvc-s114-direct-strided-cycle-v1.json`](../../microbench/generic_c_lane_v1/tsvc-s114-direct-strided-cycle-v1.json).
Its exact ordered-cycle source patch applies to the recorded private baseline
source hashes and reproduces the patched `common.h` and `tsvc.c` hashes. The
private bundle passed the existing generic-C `verify_bundle` gate. The five
ELF SHA-256 identities are fixed in the contract and manager intake receipt.

All five ELFs ran under the existing static RISC-V QEMU with VLEN=256 and the
same seed. Each exited 0. In every role, both `s114` and `s114_ref` matched the
full 256×256 `aa` array FNV-1a oracle `d749dbf1df3a9309`. This checks the output
array directly; aggregate checksum equality across roles is not used because
the reduction itself is compiled differently.

QEMU's cycle-scale gate failed for all five roles. The guest therefore emitted
no timing rows, as required by the contract. The emulated cycle counts are
diagnostic only and are **not** Saturn performance data:

| Role | QEMU scale cycles, 16,384 → 32,768 iterations | Ratio | Timing rows |
|---|---:|---:|---|
| Scalar | 322,820 → 368,872 | 1.143 | suppressed |
| Stock | 305,428 → 429,786 | 1.407 | suppressed |
| Saturn request=1 | 292,872 → 380,656 | 1.300 | suppressed |
| Saturn request=3, issue=3 | 357,716 → 428,820 | 1.199 | suppressed |
| Saturn request=3, issue=4 | 303,216 → 404,868 | 1.335 | suppressed |

The counter gate is intentionally permissive enough for hardware scaling
variation but still rejects these QEMU measurements. Hardware results must
include both correctness hashes and a passing counter gate before their s114
cycle values are considered usable.

## Assembly interpretation

The scalar role and Saturn request=3/issue=4 role use scalar `flw`, `fadd.s`,
and `fsw` in the s114 loop. Stock, request=1, and request=3/issue=3 emit a
vector loop with `vsetvli e32,m1`, `vlse32.v` for the strided input,
`vle32.v` for the contiguous input, `vfadd.vv`, and `vse32.v`. The 1,024-byte
row stride is visible in the scalar pointer increments; no gather/indexed
instruction is introduced. This is a real code-generation change, but whether
the vector form is faster on Saturn remains open.

The kernel executes a triangular/short-row pattern rather than a uniform long
loop. The counter wrapper's work includes the selected kernel body, loop
control, and dummy calls; initialization and reference execution are outside
the s114 timing row. The sample is useful for a direct profitability-boundary
test, but does not alone justify a compiler-wide issue coefficient.

## Reproduction and artifacts

- Bundle: private scratch, `s114-generic-c-bundle-v1-20261203`.
- Build outputs and per-role build logs: private scratch,
  `tsvc-s114-cycle-v1-20261203`.
- QEMU correctness stdout: private scratch, same build directory, one log per
  role. QEMU `rdcycle` values are not performance data.
- Source baseline, patch, compiler revision, flags, ELF identities, target
  identity, and parser rules are in the fixed manifest.
- The generic-C lane validates exactly five role outputs, both full-array
  hashes, the 302-selector invocation count, counter gate behavior, and clean
  timing row suppression when the scale gate fails.

No manager stage or hardware task was created for this preparation checkpoint.
The next gate is a fresh read-only worker2 preflight and an exact stage-only
plan using the existing generic-C adapter. Stop before guest construction if
the accepted base/bootbinary, no-op trigger, source pin, or fresh admission
checks do not pass.

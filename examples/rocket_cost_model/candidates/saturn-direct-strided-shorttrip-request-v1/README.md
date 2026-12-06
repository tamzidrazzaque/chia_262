# Short-trip direct-strided request cost (CHIA proposal)

CHIA proposed an optional request-cost override for Saturn loops whose scalar
trip count GCC proves is at most 16. With the experimental override set to 2,
GCC would retain the parent's request cost of 1 for longer or unknown-trip
loops, and use 2 only for known short-trip direct-strided load/store request
records. Indexed memory, ordinary memory, and Rocket behavior remain outside
the branch.

## Evidence and prediction

The proposal is based on the two-boot direct-strided request=2 result: the
request=2 binaries were faster in the recorded target cycles at N=8 and N=16,
but slower at N=32. These are exploratory rdcycle observations; timing
semantics remain unverified. See
[`direct-strided-generalization-v1-two-boot-chia-summary-20261205.json`](../../hardware_review/characterization/direct-strided-generalization-v1-two-boot-chia-summary-20261205.json).

A new local screen of the exact parent and entry=16 candidate uses the same
nine-kernel generalization source. Parent vectorizes all nine loops. Entry=16
scalarizes eight, including one-load N=32 loops, and leaves only the two-load
N=32 loop vectorized. This shows that a global prologue surcharge is not a
clean trip-count policy. The local screen passed QEMU correctness at VLEN128
and VLEN256; it has no hardware measurements. See
[`direct-strided-entry16-generalization-local-20261205.json`](../../hardware_review/characterization/direct-strided-entry16-generalization-local-20261205.json).

The short-trip request override predicts the request=2 decisions for N=8/16
and parent request=1 decisions for N=32. The patch has now been built in an
isolated GCC tree. With the new parameter left at zero, the complete benchmark
ELF is byte-identical to the saved parent ELF. With the override set to 2, the
final code is scalar for all six N=8/N=16 kernels and vector for all three
N=32 kernels. All five local roles pass the complete output oracle under QEMU
at VLEN 128 and 256. This is code-generation and correctness validation only;
the integrated conditional candidate has no target timing yet. Exact build,
ELF, dump, QEMU, and correctness hashes are in
[`shorttrip-request-v1-integrated-local-validation-20261205.json`](../../hardware_review/characterization/shorttrip-request-v1-integrated-local-validation-20261205.json).

## Patch scope

The optional parameter defaults to zero, which disables the override. A
nonzero override applies only when the cost record is
`vector_strided_request_load` or `vector_strided_request_store`, Saturn's
native gather/scatter cost gate is active, and the loop trip count is known
and at most 16. The current candidate value is 2. Existing entry, issue,
indexed, and scalar costs are unchanged. The base direct-strided request
parameter continues to govern all other loops.

The 16-iteration cut is an exploratory classifier drawn from the tested
N=8/16 versus N=32 boundary, not a universal hardware threshold. It deliberately
does not affect stride-176 N=24/32/48, where entry=16 had different behavior.

## Remaining validation

- The local screen validates only the nine fixed-trip kernels. Unknown-trip
  and 17–31 trip-count behavior, indexed-memory and ordinary Rocket controls
  still need compilation with the patched compiler.
- A target comparison needs a new fixed bundle, fresh formal admission, and
  the existing scale/completion and correctness gates. The old request=2
  target data are exploratory and cannot substitute for timing this integrated
  compiler candidate or certify target `rdcycle` semantics.

The patch and model remain experimental. No coefficient is promoted by this
proposal alone. The current post-build CHIA follow-up repeated the bounded
short-trip proposal, but classified performance as “improve” without target
data. That direction is unsupported and is rejected in the review.

A fixed generic-C contract now binds the five local ELF identities and nine
kernel/trip-count cases:
[`direct-strided-shorttrip-request-v1.json`](../../microbench/generic_c_lane_v1/direct-strided-shorttrip-request-v1.json).
Its private bundle at
`/scratch/trazzaque/Corey/saturn-shorttrip-request-v1-build-20261205/pilot-bundle-v1/`
passes the existing bundle verifier; manifest SHA-256 is
`05674ce64da5745e9ffac41482b71a94cc08b432c259afa416897a4073fb5308`.
The lane enforces exact ELF/source/patch hashes, the complete five-trial CSV,
and full correctness prefix. It explicitly marks cycles exploratory because
the contract has no scale gate and `rdcycle` semantics remain unverified.
At initial contract review, no stage or hardware run had been created. The
first target pilot and its limitations are recorded below. See
[`post-build CHIA review`](../../hardware_review/characterization/chia-entry16-generalization-followup-20261205/postbuild-review.md).

## First target pilot (exploratory, 2026-12-06)

The exact fixed bundle completed one worker-2 boot. All five roles completed
45 rows each, passed all nine full-array oracles, and shut down cleanly. The
per-kernel raw samples, ranges, diagnostic adjusted cycles, ELF/image hashes,
and evidence archive hash are in
[`shorttrip-request-v1-worker2-sample001-20261206.json`](../../hardware_review/characterization/shorttrip-request-v1-worker2-sample001-20261206.json).

The raw medians follow the codegen boundary: the shorttrip candidate is close
to scalar at N=8/16, then matches parent at N=32; global request=2 is close to
scalar at N=8/16 but slower than parent at N=32. This is a one-boot signal,
not a performance conclusion. There is no scale gate, target counter
semantics remain unverified, roles used a fixed across-binary order, and
several five-trial ranges contain outliers. Do not treat adjusted cycles as
primary or promote the coefficient yet. The next experiment should freeze all
ELFs, add scaling/completion validation, and repeat under independent boot
with role order reversed if the fixed contract supports that safely.

After the pilot, CHIA first returned the same `<=16` branch without its prior
proposal in context; that duplicate was rejected. With the old proposal, the
duplicate review, and the new result supplied together, CHIA proposed the
missing N=24 direct-strided boundary as its next measurement question. This
does not change the candidate or its coefficient. The generated proposal and
review are in
[`chia-shorttrip-feedback-20261206`](../../hardware_review/characterization/chia-shorttrip-feedback-20261206/).

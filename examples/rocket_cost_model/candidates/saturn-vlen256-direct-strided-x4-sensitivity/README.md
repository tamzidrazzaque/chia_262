# Direct-strided request multiplier x4 sensitivity

This is a bounded local sensitivity result layered on the reviewed neutral
direct-strided category split. The split classifies supported native
direct-strided vector memory separately from indexed gather/scatter. The
coefficient multiplies GCC's existing scalar load/store lane cost for each
estimated lane. It is an abstract GCC cost sensitivity, not a count of
hardware requests and not a conversion from cycle measurements.

The x1 parent is neutral: on the NAB `molutil.c:603` path, four estimated
direct-strided load lanes cost 4, equal to the prior four scalar-load lane
surrogates. The x4 overlay changes only the multiplier macro. No lowering,
ISA legality, scalable-vector semantics, or non-Saturn target behavior was
intentionally changed.

## Local NAB result

The x1 and x4 builds compiled all 20 NAB C objects with matched source and
role flags. Four objects differ: `molutil.o`, `molio.o`,
`regex-alpha/regcomp.o`, and `select_atoms.o`. The compiler diagnostics show
direct-strided vectorization disappearing at these source locations:

| Source location | x1 | x4 | Evidence limit |
|---|---|---|---|
| `molutil.c:603` | Vectorized | Scalar fallback | Detailed VECT dump says “vectorization not profitable”; x4 increases the memory cost. |
| `molio.c:370` | Vectorized | Not vectorized | Diagnostic ends at unsupported data type; no detailed per-loop cost trace retained. |
| `regex-alpha/regcomp.c:1032` | Vectorized | Not vectorized | Diagnostic reports no vector type for a pointer store; no detailed per-loop cost trace retained. |
| `select_atoms.c:178,198,409,426,443,462,484` | Vectorized | Not vectorized | Most report unsupported data type; no detailed per-loop cost trace retained. |

For `molutil.c:603`, x4 records the direct-strided load at cost 8 or 16
depending on the considered vector mode. The selected cost trace reports
vector inside-loop cost 10, prologue cost 4, epilogue cost 10, scalar
iteration cost 3, vector outside cost 14, and scalar outside cost 6. GCC then
rejects vectorization as unprofitable and retries single-lane SLP. This is the
strongest direct causal trace. Do not infer the same rejection reason for the
other loops from their final diagnostic alone.

Both complete test executables were run with the same official NAB test input
under the private QEMU user-mode emulator configured as
`rv64,v=true,vlen=256,elen=64`. Both output files passed the official
`specdiff` comparator against the installed test reference. This is local
test-size correctness evidence only: it is not a fresh official `runcpu`
success transcript, full-reference validation, or target timing result.

The x1 test ELF SHA-256 is
`821f0b53e1285830056b3c5c5ed79861907321e27f9d59ccd86e576d328ee04f`; the x4
test ELF SHA-256 is
`35a37b56e36045bca224cfd004e769f98bb66df9b193625bf1b910d036fb6c97`.
The x4 overlay SHA-256 is recorded in `sensitivity.json`.

## Interpretation and gate

This establishes that a cost-only multiplier change can alter auto-vectorizer
decisions and generated code while preserving tested output. It does not show
that x4 better models Saturn, that the changed loops matter dynamically, or
that scalar code runs faster. x4 is deliberately retained as an aggressive
sensitivity point, not selected as a model value.

Do not dispatch this ELF to FireSim yet. It lacks a flattened baseline-relative
candidate patch, a verifier-approved schema-2 bundle, and a successful official
SPEC harness validation bound to this exact ELF. The running shared SPEC
installation has another active `runcpu` lock owner; do not bypass or remove
that lock. The next appropriate evidence is the updated memory microbenchmark
with matched scalar controls on an available worker, followed by an official
candidate validation when the shared harness is safe to use.

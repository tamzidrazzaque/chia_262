# Expected-width / LMUL compiler-local probe

This check follows CHIA round31's proposed dynamic-LMUL spill-heuristic
refinement. It did not alter GCC source or rebuild the compiler. Raw source,
dumps, and assembly are private on scratch under
`expected-width-spill-screen-20261207/`; this record captures their hashes and
sanitized findings.

## Reach under project flags

`xgcc -Q --help=target` with the ordinary Saturn scalable flags reports:

```text
-mrvv-max-lmul=<string>  m1
-mrvv-vector-bits=<string> scalable
-mtune=PROCESSOR         saturn-refv256d128
```

The inspected GCC source only calls `record_potential_unexpected_spills`
when `rvv_max_lmul == RVV_DYNAMIC`. Because the normal project flags leave the
maximum at m1, that heuristic is not active in the fixed evaluation lane.
The full portable-TSVC dump has many candidate-mode comparisons but no
`Preferring smaller LMUL loop because it has unexpected spills` message.

## Two matched local controls

The low-live control is a simple contiguous `out[i]=a[i]*3+b[i]` loop. The
high-live probe is ordinary C with sixteen independent reduction accumulators
over sixteen independent input streams. Both use the same source, compiler,
target tune, scalable ISA, and optimization flags; the second compile adds
only `-mrvv-max-lmul=dynamic`.

- Under default m1, the high-live loop uses e32,m1 and the assembly has no
  `vs[1248]r.v`/`vl[1248]re*.v` vector-register stack spills.
- Under dynamic max LMUL, GCC selects e32,m8. The assembly contains thirty
  `vs8r.v` group stores and thirty `vl8re8.v` reloads. The vectorizer dump
  compares the resulting e32,m8 loop against narrower/non-RVV modes but does
  not report a spill-based smaller-LMUL choice.
- The scalar stack saves in the default-m1 function save ABI callee-saved
  integer argument registers; they are not vector spills.

This is a strong stress signal for the separate dynamic-LMUL policy, not a
causal demonstration that the Saturn likely-width estimate caused the spills.
The dynamic flag changes the candidate space and enables the heuristic. The
proposed encoded-LMUL-only substitution is narrower still: it must show that
the relevant candidate's spill classification changes before a patch is
justified. Standard project flags do not exercise that mechanism.

## Reproducibility

- Compiler xgcc SHA-256: `f39c4f7dd68fda1f9074d3b4ef9c42f610e52b0107c267b033d5a457ac66af4d`.
- Compiler cc1 SHA-256: `32aeabc76c700b61556d38a3b489655d287a74cc4a848e91146d4df4ef253355`.
- Full portable TSVC dump SHA-256: `08fb624eaf19e4f095e3a2709f4b502bd4ae0565b71d0dbf4a2a70611ba74e5c`.
- High-live source SHA-256: `d935d734186a20d9dfec9e007092234b9da2aedd763ceab9d3e0126de0237c73`.
- Default-m1 high-live dump/assembly SHA-256:
  `f21492f1420313f0084d06dfb0d92c2ffe18ea1ce0ce107a887943d69b22126b` /
  `d9c5cec31b030b99811e0aa5eb43873f1627772161172818529225fc0cdbfe6e`.
- Dynamic high-live dump/assembly SHA-256:
  `061f49facaa2f42db4fa4542f553e4fb70c8d24fa0388d22467971ff2ade1f61` /
  `d1c901af31aae01641575b093e6ead7c0d0c414560f6b210ec5b0ef1015d94f7`.

No QEMU correctness or hardware timing was performed. The probes should not
be merged into the fixed-flag TSVC score set.

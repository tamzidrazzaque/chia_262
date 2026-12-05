# Original portable TSVC s112 extraction

This standalone diagnostic extracts only original TSVC s112, its required
`init("s112 ")` data, and the original no-op `dummy` call. The upstream loop
walks downward from `LEN-2` to zero and writes `a[i+1] = a[i] + b[i]` for
`3 * ntimes` passes. It does not include the suite selector, any unrelated
kernels, or explicit RVV reference intrinsics.

The scalar role disables GCC loop and SLP vectorization. The stock and Saturn
roles compile this ordinary C loop with auto-vectorization enabled. Only the
kernel translation unit receives role-specific flags. The post-timing oracle
replays the same descending recurrence into an independent array and checks
every output element plus a full-array FNV-1a hash.

The diagnostic uses `LEN=32000`, `ntimes=10`, and preserves the original
`3*ntimes` outer loop. Progress markers and full-array validation are outside
the timed region. The harness changes timing/reporting only; this is not a
standardized whole-suite TSVC result. QEMU is used for correctness and codegen,
never performance.

The source was extracted from the 2013 portable TSVC archive identified in
`SATURN_COST_MODEL_PLAN.md`; the upstream license is retained here.

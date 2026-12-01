# NAB test-input execution frequency

The separate GCC coverage builds show that `select_all` and `set_select` are
executed by the NAB test input, and both functions contain the two direct
strided sites changed in the x2 sensitivity. Their per-role counts are identical
because coverage instrumentation observes control flow, not whether GCC chose
scalar or vector code.

This test input does **not** call `rot4p`, `concat_mat`, `countmolatoms`,
`set_attr_if`, or `clear_attr`. Their assembly cannot be treated as evidence of
dynamic importance for this input. The committed summary contains only aggregate
counts and public artifact hashes; licensed sources, binaries, gcov counters,
and raw gcov records stay private.

These are instrumentation counts, not cycle samples or a profile of the full
reference workload. Use a representative train/reference input for broader
hotness analysis, keeping diagnostic builds separate from performance builds.

# Target QEMU and GCC trace screen (2026-12-01)

This is compiler-decision and functional-correctness evidence, not a hardware
performance result. The corrected C suite passed in scalar-control,
Rocket-tuned, and Saturn-tuned builds under QEMU at VLEN=256. Each printed
`compiler-kernels-c: passed N=64 checksum=3104`. The scalar control disables
loop/SLP vectorization and loop-to-`memcpy` pattern formation, so the shifted
copy does not silently become a vector library-copy operation.

## Compiler and executable identity

- Source SHA-256: `eeb4f4709e7f21885f3d9cafa2bb46d8d587d94b8ecf12ec035d6a225ca3498b`
- Existing GCC 15.1.0 cross-compiler SHA-256:
  `1acb8400c6b5f0a363ae0dc270dad74d5801dfe82529887e2ae0df26db6ae2b3`
- QEMU 8.2.2 SHA-256:
  `2fdbef0779371e2fa23d158fe65cc8c9585e619980c9a9799d13e54cd3a532a8`
- CPU: `rv64,v=true,vlen=256,elen=64,vext_spec=v1.0`
- Scalar ELF SHA-256: `2dbf231000e64d928320a1d7b55a03d8f10162dea5d83dc36fb98faccdef1ce0`
- Rocket ELF SHA-256: `ff032b1a78d644a495a492480cc96d68b41edd38ee319aede615409fd257f970`
- Saturn ELF SHA-256: `ce14d6abe75a11b526ba3fb850e0da7fdb365154d720544b0c9571474b45dba6`
- Rocket assembly SHA-256: `5d3a6a8c11520386cf18f7b25a59e07735e8ad3113806aaa388bd1f9bfc53024`
- Saturn assembly SHA-256: `a2f5ff43c4d027906e46b171f1a7789d01f4dfe7da6c921562a1967cb5273e79`

The compilation used `-O3 -static -march=rv64gcv -mabi=lp64d
-mrvv-vector-bits=scalable`; vector builds differed only by
`-mtune=rocket` versus `-mtune=saturn-refv256d128`. Local tool paths are
omitted. The complete compiler, QEMU, and per-trip-count hashes for the
arithmetic sweep are in the adjacent `arithmetic_autovec_boundary_v1` result
record.

## Code-generation difference

For this source, Rocket and Saturn produce different code only in
`reduce_sum` and `scalar_transfer_sum`. The FP add/multiply/FMA, integer
add/multiply/divide, indexed-memory gather, and shifted-copy kernels show no
tune-specific code change. The C divide uses `vdivu.vv`, and its correctness
check now evaluates the same `ub[i] | 1u` divisor as the loop.

Both reduction loops process 64 `uint64_t` values, accumulate vectors with
`vadd.vv`, then finish with `vredsum.vs` and a scalar extraction.

- Rocket's loop uses scalable `e64,m1` vector setup and runtime AVL. At the
  Saturn image's VLEN=256, the generated loop can process four values per body,
  so 64 values need 16 vector iterations.
- Saturn's loop uses `vsetivli zero,2,e64,m1` and advances the input pointer by
  16 bytes. This handles two values per body, so 64 values need 32 vector
  iterations. The instruction remains RVV-legal; this is a narrower generated
  vector body, not a changed ISA or a measured latency claim.

The essential loop bodies from the generated assembly are:

```asm
# Rocket: runtime VL, up to four e64 elements at VLEN=256
vsetvli a5, a4, e64, m1, tu, ma
vle64.v v2, (a3)
...                         # advance by VL * 8 bytes
vadd.vv v1, v2, v1
bnez    a4, .Lrocket

# Saturn: fixed VL=2, 16-byte stride
vsetivli zero, 2, e64, m1, ta, ma
vle64.v v2, (a5)
addi    a5, a5, 16
vadd.vv v1, v1, v2
bne     a4, a5, .Lsaturn
```

GCC `-fdump-tree-vect-details` shows the causal decision path for the
reduction. Rocket's scalable candidate reports vector-inside cost 3, vector
prologue 4, epilogue 4, vector-outside 8, scalar-iteration cost 2, and a
profitability threshold of 18 scalar iterations. Saturn's initial two-lane
candidate reports vector-inside cost 4, prologue 4, epilogue 5, and
scalar-iteration cost 2; it rejects that candidate because `4 / 2 >= VF 2`,
then retries with fixed-width SLP and emits the 16-byte vector loop. These are
GCC heuristic units, not Saturn cycles. The trace records and assembly hashes
were checked locally and are not checked in as large raw dumps.

The result raises a concrete hardware question: does one 2-lane vector body
per iteration outperform a 4-lane body that consumes two 128-bit execution
groups, once loop control and reduction overhead are included? The answer
cannot be inferred from static instruction counts. A target-cycle harness must
measure both reduction functions with a completion-dependent end boundary,
repeat within the same boot, and report raw and control-adjusted cycles.

No hardware timing was collected. The result does not establish whether the
Saturn code is faster or slower.

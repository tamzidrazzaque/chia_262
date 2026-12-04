# Bounded s114-shaped C hardware result (2026-12-03)

## Result

One run of `s114-bounded-cycle-v1` completed on the accepted Saturn platform.
The guest reached `main`, passed the per-role counter-scale gate, and emitted
ordered role/case markers directly to UART. All four processes exited zero and
all 15 N=16/32/64 trial cases per role completed. FireSim simulation time was
100.4 seconds; manager task time was 176.9 seconds. The guest shut down cleanly
and worker 2 postflight found it idle with no reservation.

The correctness oracle rejected the batch. Scalar and Saturn request3/issue4
checksums matched the scalar reference for every size. Stock GCC's vector role
produced differing checksums at all sizes, with multiple checksum values among
trials. Saturn request3/issue3 matched at N=16 and N=32, but differed across
trials at N=64. No role is eligible for performance comparison; the raw cycle
rows are retained privately only as correctness-failure diagnostics. Counter
scale passing does not certify `rdcycle` semantics. No speedup or slowdown is
claimed.

## Compiler-path correlation

The local compiler trace and disassembly provide a plausible boundary
correlation, not a root cause:

- Stock GCC has a vector path for inner trip counts `i >= 4`; all three outer
  limits can reach it.
- Saturn request=3/issue=3 uses a threshold of `i >= 40`; only outer limit 64
  reaches the vector path. Its N=16/32 checksums match, while N=64 does not.
- Saturn request=3/issue=4 remains scalar and matches the reference at all
  bounds.
- The vector body is e32,m1 with `vlse32.v` at a 1024-byte stride, `vle32.v`,
  `vfadd.vv`, and `vse32.v`.

Because stock and request3/issue3 have different outcomes, and the vector
path is the only observed distinction that tracks the request3/issue3 N=64
failure, a target vector execution issue is plausible. This does not prove a
compiler defect, Saturn RTL defect, or a particular instruction's role. The
same roles passed the QEMU oracle. Do not tune coefficients from these failed
outputs or use their timing rows.

## Relation to the old TSVC timeouts

This was a new bounded generic-C probe, not a retry of the consumed TSVC s114
or s2102 stages. It demonstrates that this guest construction and generic-C
runner can reach the workload, complete bounded work, report progress, and
shut down promptly. It does not establish why the old TSVC guests timed out;
the old stages lacked comparable guest-loop completion evidence. Keep
simulator-heartbeat advancement distinct from guest execution and kernel
progress. Do not infer an old timeout's cause from this successful boot.

## Provenance and limitations

- Contract SHA-256: `c38b1cff5e8ae20d88ca9dfdd30ecb90936a9397a68d5b5ebf6cc6da585542e2`
- Kernel source SHA-256: `1ef3d7fa8cad095d76e1223f7e5ece528088c9b20f24424d8ec2d6d616f64b53`
- Sanitized detailed record: [`s114-bounded-hardware-correctness-20261203.json`](s114-bounded-hardware-correctness-20261203.json)
- Private evidence archive SHA-256: `f72ad01fb1831eba1e3f036124960aa78d11b4003a34ab85346be5eb9bfc43f7`
- Private UART SHA-256: `86b7650aea796aac23682367d2f384c4a48e440b8754f7ad86ed8824bd9479c0`
- Private guest-result archive SHA-256: `27e8927f15a6dd8c249fa47d89ebaac97f2e11780929cb0eaa93ea1e16dd9ca9`
- Private FireSim log SHA-256: `6882d139cef062ae1f993f29b6e17395f6f61322819f43dad2b6b2a41e6452a0`

The accepted AGFI, driver, boot binary, base rootfs, and six protected trigger
hashes matched their preconstruction receipts. The trigger make query was a
no-op. One process deviation is retained explicitly: image construction was
invoked using raw `marshal -v build -I` rather than the reviewed guarded
wrapper. Future workload images must use the reviewed wrapper and stop if its
action graph differs. This result does not validate the earlier long TSVC
stages, nor does it authorize a retry of this consumed stage.

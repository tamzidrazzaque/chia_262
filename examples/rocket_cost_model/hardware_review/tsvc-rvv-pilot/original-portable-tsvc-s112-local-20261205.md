# Original portable TSVC s112 standalone diagnostic (2026-12-05)

## Source and semantic match

The source is the original portable TSVC archive retrieved from the
2022-10-06 Internet Archive capture of `TSVC.tar.gz`, SHA-256
`16eab09e049c397c8f8f8ec1ac00df0e620c185b82c7549ea8e59de71506d785`.
The archive's `tsc.c` SHA-256 is
`198f1dde8ef609f4404045980c1f748bd5a4f0fde786644ee0ef76f417aa238b`;
the upstream `int s112()` function slice SHA-256 is
`e79c571db7766b626b7bc5ef182180ae2c74f3242a548d1157a1f2b067d557b6`.
The upstream license is retained in the source directory.

The standalone extraction contains only original s112, its required input
initialization, the original no-op `dummy`, and the post-timing oracle. It
omits the suite selector, unrelated kernels, and explicit RVV intrinsics. The
original and TSVC-RVV s112 bodies both execute
`a[i+1] = a[i] + b[i]` in descending order from `LEN-2` to zero for
`3*iterations` passes. Both use `LEN=32000`; this diagnostic bounds
iterations to 10 (30 outer passes), matching the standalone s000/s111
convention. Original `init("s112 ")` sets `a[i]=1` and
`b[i]=1/((i+1)*(i+1))`; the extraction reproduces those values. The dummy
call remains inside the timed loop and is the original no-op.

The scalar build disables GCC loop and SLP vectorization on the kernel
translation unit. It contains no RVV instruction in `tsvc_original_s112`.
Stock and Saturn-tuned GCC both auto-vectorize this ordinary C loop. Their
function-level disassembly has these instruction counts:

| Role | `vsetvli` | `vle32.v` | `vse32.v` | `vfadd.vv` | `vrgather.vv` |
| --- | ---: | ---: | ---: | ---: | ---: |
| Scalar | 0 | 0 | 0 | 0 | 0 |
| Stock GCC | 2 | 4 | 2 | 3 | 9 |
| Saturn-tuned GCC | 2 | 2 | 1 | 2 | 6 |

The reverse traversal uses vector index/gather operations. Different code
generation is not evidence of relative performance.

## Local correctness result

Built with pinned GCC 15.1.0 custom Saturn compiler (`xgcc` SHA
`f30b4f4567a6fd9720b265c1650da81b2b555cf382ae27f38588eb63797e761c`, `cc1`
SHA `08fc3e5934bf67665a9eaa40ada9dd61ee386da9a10ab25683f8adadab67cf88`).
All roles use `-march=rv64gcv_zvbb -mabi=lp64d
-mrvv-vector-bits=scalable -O3 -ffast-math`; role-specific flags are in the
fixed contract. The scalar, stock, and Saturn ELFs are SHA-256
`095edcedc2a237e3f68f0c940273b0a98f2c717280054152f81dfbf1838b37d2`,
`d0e5df4425ec80ba77f1988158fe95996a48eda200038015cba236b1b51aaac4`, and
`1eb5dcbd841f6230c4a53d1f77b9a1e85ee6926ec5b8062d230e3776ef4b08af`.

All three pass the QEMU full-array oracle: zero mismatches and FNV-1a
`33a276f986fd51c8`. QEMU is correctness/codegen screening only; its cycles
are ignored. Private builds/transcripts are under
`/scratch/trazzaque/Corey/tsvc-original-s112-build-20261205/`; the exact
three-ELF bundle is under
`/scratch/trazzaque/Corey/tsvc-original-s112-bundle-20261205/`. Manifest SHA
is `30ce3bf4572a742573bd40209fc497a4e9e59f0038eb0623e2dd9536676a107f` and
the generic-C bundle verifier accepted the exact members and hashes.

Two fresh s112 target samples were attempted, one on each worker, using
separate accepted-rootfs workload images and the same fixed ELF bundle. Both
FireMarshal setup paths completed. Both attempts then panicked in Linux before
the workload-dispatch marker. Worker 2 panicked at uptime 0.765617 s with
“Fatal exception in interrupt”; worker 1 showed the same uptime and panic
string, EPC `do_raw_spin_unlock+0x88/0x11e`, cause 2 and bad address
`0x00000000000f0007`. Neither attempt reached the generic-C runner, s112 entry,
target oracle, or workload-cycle measurement. Each FireSim wrapper returned
zero and printed `PASSED` after 3,504,329,222 whole-boot cycles; these are
simulator-level footer values, not workload correctness or performance.
Both workers passed fresh read-only postflight afterward. Results are recorded
in [`original-portable-s112-target-20261205.json`](original-portable-s112-target-20261205.json)
and [`original-portable-s112-worker1-target-20261205.json`](original-portable-s112-worker1-target-20261205.json).
Raw private evidence is preserved at
`/scratch/trazzaque/Corey/tsvc-original-s112-run001-evidence-20261205.tar.gz`
and `/scratch/trazzaque/Corey/tsvc-original-s112-worker1-sample002-20261205-evidence.tar.gz`.

This evidence shows that TSVC-RVV's selector or explicit intrinsic references
are not required to trigger the observed Linux boot failure. It does not
establish that standalone portable TSVC is generally more reliable: s000's
true scalar and GCC auto-vectorized roles passed once on worker 2, while s111
and both s112 samples failed in Linux before user workload entry. Treat the
TSVC-RVV selector anomaly as a separate unresolved problem. Do not retry either
consumed s112 stage or count whole-boot cycles as a result.

## Selector anomaly findings and limits

The Dec 4 TSVC-RVV worker-2 UART shows the exact s000 command emitted by the
generic runner:

```
./program s000 s000_ref --init_mode=custom_seed=17
```

The fixed manifest command is identical. `parse_args()` stores non-option
arguments as loop names; `is_selected()` checks exact equality. The same ELF
and arguments under QEMU emit only `s000` and `s000_ref`. Saturn UART instead
shows both requested kernels completing, then an unexpected `s4115_ref` start
before a user-mode segmentation fault. Its s112 invocation also ran unrelated
kernels. Thus an omitted/wrong argv in the generic adapter does not explain
the target mismatch; the target-only selection/execution discrepancy remains
unresolved.

The prior TSVC-RVV “scalar” ELF is not a true scalar-only process: its flags
disable compiler vectorization, but the suite still includes explicit RVV
`_ref` functions (including `s000_ref`). These standalone original-C programs
contain no such reference path. This is a concrete confound and a reason to
use standalone ordinary C for isolated-kernel comparisons, but it does not
prove that explicit references caused the selector anomaly.

Original s000 completed its full-array oracle on Saturn once; s111 failed in
Linux before user workload entry. Evidence therefore supports standalone
original C as a viable path but does not yet establish a general reliability
advantage over TSVC-RVV. Keep TSVC-RVV as the standardized suite until several
matched kernels have comparable target evidence.

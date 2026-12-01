# TSVC-RVV Saturn pilot: local build and codegen gate

Upstream: [`nthu-pllab/tsvc_rvv`](https://github.com/nthu-pllab/tsvc_rvv),
commit `70718d5eaf03e8112be95d1f7439f81278f13881`. The upstream checkout is
untouched and no TSVC source or binaries are vendored here. Its UIUC/Polaris
license remains with the private source overlay.

## Compiler and roles

All role binaries use the same incremental GCC 15.1 build used by the memory
profile screen: xgcc SHA-256
`db7a73f2d023831dd5d6f3661a2a3104aaa2be473266e90df59d0ad72334b9a8`, cc1
SHA-256 `89211d35b499bf2f43af609b7ad75c4b6135690579a8244572ef27c4e72879b0`.
Common flags are static Linux linking, `-O3 -ffast-math`,
`-march=rv64gcv_zvbb -mabi=lp64d -mrvv-vector-bits=scalable`,
`SIMULATOR=1`, `USE_CYCLE`, `PREFAULT`, and `TSVC_ITERATIONS=1000`.
Problem sizes remain upstream defaults: `LEN_1D=32000`, `LEN_2D=256`.

| Role | ELF SHA-256 | Role flags | Intended comparison |
| --- | --- | --- | --- |
| Scalar | `ba6afcf298d8ba8814cd6ef1aea724197ab03c5a787d0c83be2d84b3c28f9680` | `-mtune=rocket -fno-tree-loop-vectorize -fno-tree-slp-vectorize` | Scalar capability/performance control |
| Stock GCC vector | `4c9969d8c8c86120f180f9c9fdb4e2d4d777c49c30f4c2cd42f5ec3110f07745` | `-mtune=rocket` | Generic vectorizer cost decisions |
| Saturn GCC vector | `a58d080afa1e48c0ed067fe795ff9ab265e9798dbc9a1cc9f08e88add43102cf` | `-mtune=saturn-refv256d128` | Saturn tune and cost model |
| Profitability bypass | `356afd4fcc6f556dec97b67b534dac76a0dab4390a80b40484b56eb0a37bcbe0` | Saturn tune, `VEC_BYPASS=1` | Cost-model profitability control; does not bypass legality |
| Intrinsic reference | Saturn ELF above | Select `s000_ref`, `s1111_ref` | Explicit RVV reference; not assumed optimal |

The first static Linux ABI smoke used a separate `TSVC_ITERATIONS=1` build. The
five role binaries above are build artifacts only: they have not been executed
under QEMU or on FireSim. Correctness, target cycle semantics, shutdown, and
performance remain unverified.

## Selected kernels and current compiler evidence

Calibration candidates are `s000` (contiguous FP32 add) and `s1111` (FP32
arithmetic with a stride-2 output). Hold out `s242` and `s4115`; `s4115` is an
indirect gather/reduction case. Intrinsic references were locally repaired in
the private overlay because their original loop increment used `vl` before the
body assigned it. That patch remains private and is not a validated correctness
fix until runtime results agree.

The scalar build emits no RVV in `s000` or `s1111`. Stock, Saturn, and bypass
all vectorize both loops and have identical normalized loop assembly:

- `s000`: e32,m1 contiguous load, vector add, contiguous store.
- `s1111`: e32,m1, three contiguous loads, vector add/multiply/FMA, and
  `vsse32.v` for the stride-2 store.

Thus these loops establish vectorization capability and a useful matched
measurement pilot, but do not distinguish stock, Saturn, or bypass cost
policies locally. Their target comparison will test whether the selected
kernels are useful workloads, not validate a cost-model decision difference.

The explicit references use dynamic AVL and `vsetvli` with e32,m8. On VLEN=256,
VLMAX is 64; the 32,000-element `s000_ref` and 16,000-element `s1111_ref` are
multiples of 64, so 500 and 250 vector chunks are predicted per invocation.
This follows RVV semantics and configured VLEN; it is not a runtime VL
readback. `s000_ref` uses `vfadd.vf`; `s1111_ref` uses one `vfmul.vv`, four
`vfmacc.vv`, and `vsse32.v` at an 8-byte stride. These source intrinsics bypass
loop-vectorizer profitability costing, but backend lowering/register allocation
still apply. They are comparison points, not known Saturn optima.

## Next validation gate

Run the selected scalar, stock, Saturn, bypass, and audited intrinsic cases on
the same accepted Saturn image after the current stride-176 target pilot. Verify
per-kernel selection, counters, output/checksum agreement, serialization
behavior, and clean shutdown before trusting cycle measurements. Keep raw task
logs and licensed source artifacts private. Only after that compatibility gate
should TSVC become the primary CHIA coefficient-calibration workload.

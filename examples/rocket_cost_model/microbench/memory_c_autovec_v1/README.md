# Compiler generated memory kernels, v1

This package screens three C loop forms: contiguous
`uint32_t` load/add/store, indexed `uint32_t` gather/add/store, and a direct
176-byte-stride (`src[i * 44]`) `uint32_t` load/add/store. Runtime trip counts
vary the working set. Each executable checks outputs against a scalar reference.

## Runtime-count kernels

The initial runtime-count screen reused pre-existing GCC installations and
remains exploratory: it used an x1 **surrogate** from the older
indexed-setup=1 build and the exact fixed x2 compiler. Those binaries were
byte-identical, so that runtime-count kernel set has no distinct x1/x2 target
comparison. A later fixed-trip screen rebuilt only `cc1` and `xgcc` in the
existing configured profile-interface GCC 15.1 tree, then compiled every
profile with that same compiler. It is the matched result summarized below.

Rocket, x1-surrogate, and exact x2 vectorize all three runtime-count loops;
the scalar control disables loop vectorization. x1-surrogate and
exact x2 produce the same runtime-kernel ELF bytes (SHA-256
`eafd386b…`) and same assembly. That means there is no distinct target binary
to dispatch for this kernel set.

| Kernel | Relevant RVV instructions | Static configuration |
| --- | --- | --- |
| Contiguous | `vle32.v`, `vadd.vv`, `vse32.v` | `e32,m1`; VLMAX 8 at VLEN256 |
| Indexed | index `vle32.v`, `vwsll.vi`, `vluxei64.v`, `vadd.vv`, `vse32.v` | `e32,m1`; VLMAX 8 at VLEN256 |
| Stride 176 read / contiguous write | `vlse32.v`, `vadd.vv`, `vse32.v` | `e32,mf2`; VLMAX 4 at VLEN256 |

`vsetvli` uses remaining iterations as AVL. Runtime VL is min(AVL,VLMAX),
possibly shorter for the tail. This differs from GCC's static VF and `cnunits`.
For the direct-strided trace, the x1 surrogate uses `cnunits=4` scalar-load
lane units; exact x2 uses four direct-strided request units at coefficient 2
(cost 8). Indexed setup/request records remain setup 1/request 2. These are
GCC cost units, not cycles. Because the compilers are not matched, the observed
cost difference is not a clean coefficient attribution.

## Fixed-trip boundary kernel

`fixed_strided_boundary.c` matches a NAB-like direct memory pattern more
closely: both load and store use 176-byte strides. It fixes trip counts at
1, 2, 4, 8, and 16 so GCC can make a static profitability decision. Final
assembly, not only vectorizer remarks, gives this table:

| Trip count | Scalar control | Stock Rocket | Saturn x1 | Saturn x2 |
| ---: | --- | --- | --- | --- |
| 1, 2, 4 | scalar | scalar | scalar | scalar |
| 8 | scalar | scalar | RVV | scalar |
| 16 | scalar | RVV | RVV | scalar |

At n=8 the same-compiler x1 vector body costs 18 against scalar iteration cost
3 and emits `vlse32.v` / `vsse32.v` with vector add. Exact x2 uses eight
requests at coefficient 2 for each memory operation (16 units each); its
vector-body cost is 34 against scalar cost 3, so final assembly stays scalar.
Rocket also stays scalar at n=8. At n=16 Rocket and x1 vectorize, while x2
remains scalar. The issue-only profile produces code byte-identical to Rocket
for this boundary. This establishes a real compile-time profitability
sensitivity, but not a performance win: target cycles remain pending.

For the matched Saturn x1 n=8 function, final assembly uses `vsetivli` with AVL 8
and `e8,mf4`, followed by `vlse32.v`/`vsse32.v` (EEW32 with effective EMUL
m1) and `vadd.vv` under `e32,m1`. Rocket's n=16 loop uses `e32,m1` and a
runtime AVL, allowing two vector bodies at VLEN256; x2's fixed n=8 and n=16
functions contain scalar `lw`/`addw`/`sw` instead. These are exact instruction
observations; runtime application performance remains unmeasured.

Matched generated assembly is preserved in `assembly/profile-screen-*.s` and
bound by SHA-256 in
`../../candidates/saturn-memory-cost-profile-v1/same-compiler-profile-screen.json`.

## Correctness and scope

QEMU passed **60/60** runtime-count cases: four variants, three loop forms,
screening trip counts 64/256/1024/4096, and predeclared held-out trip count
16384, with three repetitions per invocation. The held-out case was reserved
before screening and not used to choose coefficients. The stride176 source
footprint at n=16384 is about 2.75 MiB. Those runtime-count results use the
earlier, unmatched x1-surrogate/x2 compilers and must not be treated as a
matched profile comparison. The matched profile-interface fixed-boundary
executables for scalar, Rocket, x1, issue-only, and x2 all passed the 35-row
QEMU protocol; issue-only duplicates Rocket and x2 duplicates scalar. The
checker preserves untouched destination elements. QEMU establishes function
and protocol behavior only; target timing is still pending.

No `rdcycle` boundary was added and no target hardware job ran. The separate
direct-assembly Saturn suite is a different measurement contract and is not
pooled with these C kernels.

## Reproduce

```sh
make OUT_DIR=/tmp/saturn-memory-c-autovec-build-v2 all saturn-fixed-x1 saturn-fixed-x2
make OUT_DIR=/tmp/saturn-memory-c-autovec-build-v2 boundary-scalar boundary-rocket boundary-x1 boundary-x2
python3 validate_qemu.py --build-dir /tmp/saturn-memory-c-autovec-build-v2 --require-saturn-profiles
```

The profile-driven `saturn-x1`, `saturn-x2`, and `saturn-issue-only` builds use
the reusable JSON-generated `--param` flags. The rebuilt xgcc driver accepts
all three settings. Exact compiler, profile, object and ELF hashes are recorded
in `candidates/saturn-memory-cost-profile-v1/same-compiler-profile-screen.json`.
No conversion from hardware cycles to GCC cost units is made or implied.

See `case-matrix.json`, `results/compiler-comparison.json`, and
`results/provenance.json` for case contracts and hashes. Focused assembly and
GCC vectorizer dumps are kept under `assembly/` and `results/`.

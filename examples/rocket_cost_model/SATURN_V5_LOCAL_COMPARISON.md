# Saturn V5 local compiler comparison

Status: the local comparison is complete. A single width-only/V5-equivalent
FireSim NAB pilot has since been collected; it is an exploratory, unpaired
comparison, not a confirmed performance result. QEMU remains correctness-only.

## Treatment identity and correctness

All candidates use GCC revision `1b306039ac49f8ad91ca71d3de3150a3c9fa792a`,
the accepted RISC-V toolchain/sysroot, `rv64gcv_zvbb`, scalable vector
semantics, and the same Saturn tune selector where applicable. The width-only
patch SHA-256 is
`32929632494e9c024704bd131dc37c2eeeb7914c69fd8fbe781eb32123621471`; V5 is
`fb339c9fd7dcb175777bf8839b4847cea07cb51c94a365e58663f8c3bc45a2c8`.

Stock role 2 and the Saturn-tune-only control have byte-identical NAB ELFs
(`d9d47a3399f97ab5276d82da515a3ca0ea654781a23408ba936253910b08366f`). The
V5 and width-only NAB ELFs are also byte-identical
(`21414d6315153dc18f26da131670bbd6a108dafa4cd407e8fd3ed311b47fb427`),
including diagnostic-on/off checks. Stock, tune-only, V4, width-only, and V5
passed official SPEC test validation under QEMU; each produced
`hkrdenq.out` SHA-256
`2d580a95e2e596f2e06485149e9d91880bf47ded5a5495a366a80d4cea2a9afd`.
This establishes tested correctness, not target performance.

## Width estimate and cost trace

For scalable mode `RVVM1DF`, GCC records a polynomial lane/VF value `[2,2]`.
The stock LIKELY estimate uses coefficient 0, giving two lanes at the RVV
minimum VLEN128. The Saturn hook sums the coefficients, estimating four lanes
at the fixed image's VLEN256. This changes compiler estimates only; the target
ISA, minimum VLEN, and runtime vector-length behavior stay scalable and legal.
The hook delegates to the existing target estimate outside the Saturn-tune,
scalable, VLEN128-minimum case, so ordinary Rocket tuning retains its current
estimate.

The hook is an **estimated-width vectorizer policy change**, not a pure
statement-cost knob. The estimate also feeds data-reference peel estimates
and known-trip peel decisions, spill/LMUL and loop-mode heuristics, VLS
unrolling, runtime profitability/guard checks, prologue/epilogue edge
probabilities, and main/epilogue loop selection. In NAB, the observed effects
below include changed profitability thresholds and a VLS unroll/mode
comparison. The artifacts do not establish that every other reachable
heuristic changed its decision; do not infer such effects from hook reach
alone.

For the first four-iteration `concat_mat` loop inlined in `rot4p`, the GCC dump
reports:

| Variant | RVVM1DF inside / prologue / scalar-iteration cost | Profitability threshold | Result |
|---|---:|---:|---|
| Stock and tune-only | 42 / 53 / 40 | 4 | RVVM1DF selected |
| V4 | 74 / 53 / 40 | 18 | Rejected for this four-trip loop |
| Width-only | 42 / 53 / 40 | 3 | RVVM1DF selected |
| V5 | 74 / 53 / 40 | 4 | RVVM1DF selected |

V4 raises the FP statement cost while retaining the minimum-width VF, so this
short loop falls below profitability. Width-only keeps the original statement
prices but estimates twice as many lanes. V5 combines both changes: it raises
the first loop's inside cost by 32, but the larger width estimate keeps the
loop vectorized. Thus the V5 accounting change affects the threshold but not
the final NAB ELF relative to width-only.

In the second inlined `concat_mat` loop, stock and width-only report RVVM1DF
inside cost 39, prologue 36, and scalar-iteration cost 37; V5 raises the
RVVM1DF inside cost to 68. All three ultimately choose fixed-width `V16QI`.
The VLS-versus-VLA heuristic estimates 68 instructions for the stock unrolled
VLS loop and 34 for width-only/V5, then prefers `V16QI`. This is another
observed effect of the wider VF estimate; adding the V5 FP charge does not
change width-only's choice.

## Generated code in `rot4p`

Static disassembly counts are:

| Variant | Total instructions | RVV instructions | `vfadd.vv` | `vfmul.vv` | `vfmadd.vv` | `vfmacc.vv` |
|---|---:|---:|---:|---:|---:|---:|
| Stock / tune-only | 498 | 215 | 40 | 34 | 14 | 10 |
| V4 | 335 | 167 | 8 | 2 | 30 | 26 |
| Width-only / V5 | 535 | 227 | 40 | 34 | 14 | 10 |

V4's 32 fewer vector additions and 32 fewer vector multiplies are accompanied
by 32 more vector FMA instructions, consistent with multiply-add formation;
it also has more gather/move/slide instructions. These static counts explain
the code shape, not its runtime. Scalar FP static count remains 34 in each
variant.

Width-only and V5 have eight `vs1r.v` stores and eight `vl1re64.v` reloads in
`rot4p`, compared with two of each in stock and none in V4. The six additional
store/reload pairs occur in two groups immediately before `vsseg4e64.v` matrix
stores. They round-trip full vector values through VLENB-strided stack scratch;
they are stack-backed vector temporaries, not vector shuffles or ABI
prologue/epilogue saves. Their placement matches the two inlined matrix-output
regions, but available line tables do not prove per-callsite allocation
attribution.

Stock, width-only, and V5 retain the same relevant scalable configuration
families: `e64,m1` with AVL 4 for the four-element FP body, `e8,m1` with AVL
128 for byte-copy loops, and a dynamic `e64,m1` tail. At VLEN256 the FP body
gets VL4 and each byte-copy step can take VL32; runtime AVL/tail handling remains
present. V4 uses fewer `vset*` instructions because it emits a different
vectorization strategy.

## Existing hardware context and next step

The verified workload-cycle receipts are distinct valid samples under the same
accepted AGFI/driver, wrapper, NAB input, and reference-output checks:

| Run | Invocation `rdcycle` delta | Whole-boot cycles |
|---|---:|---:|
| Stock role 2, sample 6 | 33,525,364,716 | 37,599,367,577 |
| V4 role 3, sample 5 | 33,538,114,334 | 37,621,419,992 |
| Width-only/V5-equivalent role 3, sample 1 | 33,983,325,276 | 38,062,468,292 |

V4 is +0.03803% in workload-invocation cycles and +0.05865% in whole-boot
cycles. The samples are unpaired, so this is exploratory and does not establish
a performance effect. The later width-only/V5-equivalent pilot is +1.3660%
versus the same stock sample, also one run per role and exploratory. It passed
the 1% numerical output validator with one small value difference, not byte
identity. All records used wrapper SHA-256
`026a3c4f7abcbef4bf4b8f91f2ef263bde2572eb576a4e7a04f67d81e781dc00`; raw
receipts remain private on the manager.

The width-only ELF is the only distinct, locally correct candidate among the
new width-only/V5 builds. V5 is a useful cost-accounting ablation but requires
no separate hardware run because its ELF is identical to width-only. The
width-only candidate has extra vector temporary traffic, so its hardware pilot
is informative but not presumed promising. It must use the same admitted image,
workload input, invocation wrapper and correctness checks as stock. The frozen
kernel has `CONFIG_RISCV_PMU` disabled and the minimal rootfs lacks profiler
tools; function-level NAB/Cactu hotness remains unknown without a separate
instrumentation treatment. Raw assemblies and SPEC artifacts remain outside
Git.

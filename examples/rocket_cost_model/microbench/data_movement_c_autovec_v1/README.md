# Data movement compiler-kernel screen v1

This suite asks whether ordinary C loop idioms for register rearrangement and
small reductions produce meaningfully different compiler output under stock
Rocket tuning and the current Saturn tuning. It is a local compiler/QEMU screen;
it has not been dispatched to FireSim.

## Kernels and test sizes

`src/probe.c` defines five no-alias kernels over `uint32_t` arrays:

| Function | C operation | Main expected lowering |
| --- | --- | --- |
| `reverse4` | Reverse each four-element group | Segmented load/store and register-group copies |
| `rotate4` | Rotate each four-element group by one | Segmented load/store and register-group copies |
| `swap_adjacent` | Swap adjacent pairs within each group | Segmented load/store and register-group copies |
| `interleave4` | Interleave two arrays | Segmented loads/stores and register-group copies |
| `reduce4` | Sum each group of four into one output | Segmented load, three vector adds, vector store |

`src/main.c` checks exact outputs for trip counts 16, 32, 64, 128, 256, and
512. Counts 16/32/64 are development sizes; 128/256/512 are designated held-out
sizes for any future performance experiment. Every trip count is currently
checked for correctness under QEMU.

## Build and correctness setup

`make check` builds three kernel objects with GCC 15.1.0:

- scalar control: `rv64gc`, Rocket tune, loop and SLP vectorization disabled;
- vector Rocket: `rv64gcv_zvbb`, scalable vector bits, Rocket tune;
- vector Saturn: the same ISA/options with `saturn-refv256d128` tune.

The non-vectorizing harness object is shared across variants. Detailed GCC
vectorizer dumps, optimization remarks, generated assembly, objects, and QEMU
logs are written below `/tmp/saturn-data-movement-c-autovec-v1/`, not into the
repository. QEMU runs with VLEN=256 and ELEN=64.

Compiler binary SHA-256 (tool path omitted):
`0aef157ead28d0048794c82a115abe2775d44c90f0fdb2b4c31a28ab962836de`

## Result

All three QEMU correctness runs passed for all six sizes. Their output hashes
are identical (`a35b23e0b47dda1d5359eb4776e2cca745ed84794bb305c9565f3103ce3e07f0`).

The Rocket and Saturn kernel assembly is byte-identical:

`736d4db61f4d8fb78224948b94b77ec6818684438743cb5e1130eeba0a5efe78`

Their kernel objects are also byte-identical:

`7ab379728369db785500ba4d955b20a0570b4baccafddcb5b92713996c1e405e`

Consequently, this suite does not currently demonstrate a compiler decision
changed by the Saturn model and should not consume a FireSim comparison run.
This is a useful null result: the current Saturn memory-cost candidate does not
alter these loops, and no Saturn-specific data-movement cost effect has been
shown here.

## Important interpretation limits

- None of these C kernels emits `vslide*` or `vrgather*`. The four rearrangement
  kernels use `vlseg4e32.v`/`vsseg4e32.v` and `vmv1r.v` register-group copies;
  `interleave4` uses `vsseg8e32.v`. Do not describe these as slide/gather tests.
- `reduce4` is a four-input group sum, not a horizontal reduction over the
  whole input array.
- The vectorizer dump contains `vec_perm` cost records during analysis, but the
  selected generated code does not contain explicit permutation instructions.
  A cost trace by itself is not evidence of runtime execution of a permutation
  operation.
- This codegen result is not target performance data. QEMU establishes
  functional behavior only.

The pre-existing direct assembly suite at `microbench/data_movement_rvv/`
remains the appropriate way to exercise explicit slide/gather instructions for
hardware characterization. A compiler-selected C benchmark for those
instructions needs a source idiom for which GCC selects different legal
lowerings; these five loops have not established one.

# Contiguous beat-cost sensitivity, V2

This ordinary-C compiler-decision kernel performs one aligned contiguous FP32
load from each of two arrays, one add, and one aligned store. It has a full
array oracle outside the kernel. There are no RVV intrinsics.

The experimental V2 hook retains GCC's generic `vector_load`/`vector_store`
base and adds a separate cost for estimated request beats after the first.
`profile.json` keeps the load/store coefficients neutral; the runner overrides
them to 0, 1, 2, and 4 GCC cost units while holding all other V2 settings
fixed. Each N/setting is a separate compiler invocation and QEMU correctness
run. The command records assembly, vectorizer decisions, detailed cost dumps,
and ELF hashes.

Local compiler screening with `-mrvv-vector-bits=scalable` and a Zvl256 target
shows that N=32 keeps `VL=8, e32, LMUL=1` at extra-beat costs 0, 1, and 2,
then changes to `VL=4, e32, LMUL=mf2` at cost 4. All four N=32 executables
passed the full-array QEMU oracle. This is a profitability/code-generation
sensitivity result, not evidence that the smaller LMUL or any particular
coefficient is faster. The coefficient remains experimental and requires
balanced target measurement plus held-out memory workloads.

The target width, flags, and base model are fixed in the runner. The primary
V2 profile remains neutral for this mechanism. QEMU validates correctness only.

Reproduction:

```sh
run-local.sh XGCC LINK_DRIVER QEMU_RISCV64 OUTPUT_DIR
```

Use the V2-capable cross `xgcc`, a compatible static RISC-V link driver, and a
QEMU 8.2.2 (or validated compatible) vector CPU. Keep output on scratch.

#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 4 ]]; then
  echo "usage: $0 XGCC GCC_TOOLCHAIN_DIR QEMU_RISCV64 OUTPUT_DIR" >&2
  exit 2
fi
xgcc=$1
toolchain=$2
qemu=$3
out=$4
src=$(cd "$(dirname "$0")" && pwd)/kernel.c
mkdir -p "$out"

for n in 8 16 32 64; do
  for setup in 1 2; do
    "$xgcc" -B"$(dirname "$xgcc")/" \
      -B"$toolchain/lib/gcc/riscv64-unknown-linux-gnu/15.1.0/" \
      --sysroot="$toolchain/sysroot" "$src" -o "$out/n${n}-setup${setup}.elf" \
      -O3 -ffast-math -static -march=rv64gcv_zvbb -mabi=lp64d \
      -mrvv-vector-bits=scalable -mtune=saturn-refv256d128 \
      -DN="$n" --param=riscv-saturn-indexed-setup-per-vector-op-cost="$setup" \
      -fopt-info-vec-all="$out/n${n}-setup${setup}.opt" \
      -fdump-tree-vect-details="$out/n${n}-setup${setup}.vect"
    "$qemu" -cpu rv64,v=true,vlen=256,elen=64,vext_spec=v1.0,zvbb=true \
      "$out/n${n}-setup${setup}.elf"
  done
done

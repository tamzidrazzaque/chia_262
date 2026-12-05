#!/usr/bin/env bash
set -euo pipefail
if [[ $# -ne 2 ]]; then echo "usage: $0 OUTPUT_DIR RVV_TOOLCHAIN" >&2; exit 2; fi
out=$(mkdir -p "$1" && cd "$1" && pwd)
toolchain=$(cd "$2" && pwd)
xgcc=${SATURN_XGCC:-/scratch/trazzaque/saturn-gcc15-jammy/build/gcc/xgcc}
gcc_build=${SATURN_GCC_BUILD:-/scratch/trazzaque/saturn-gcc15-jammy/build/gcc}
libdir=${SATURN_XGCC_LIBDIR:-/home/eecs/trazzaque/spec2017-research/toolchain/lib/gcc/riscv64-unknown-linux-gnu/15.1.0}
src=$(cd "$(dirname "$0")" && pwd)
base=(-B"$gcc_build/" -B"$libdir/" -B"$toolchain/bin/" -I"$src"
      -march=rv64gcv_zvbb -mabi=lp64d -mrvv-vector-bits=scalable)
for unit in support driver dummy; do
  "$xgcc" "${base[@]}" -O2 -mtune=rocket -fno-tree-vectorize -c "$src/$unit.c" -o "$out/$unit.o"
done
for role in scalar stock saturn request0; do
  case "$role" in
    scalar) tune=(-mtune=rocket -fno-tree-loop-vectorize -fno-tree-slp-vectorize); params=() ;;
    stock) tune=(-mtune=rocket); params=() ;;
    saturn) tune=(-mtune=saturn-refv256d128); params=() ;;
    request0) tune=(-mtune=saturn-refv256d128); params=(--param=riscv-saturn-direct-strided-request-cost=0) ;;
  esac
  "$xgcc" "${base[@]}" -static -O3 -ffast-math "${tune[@]}" "${params[@]}" \
    -c "$src/kernel_s2102.c" -o "$out/kernel-$role.o"
  "$xgcc" -B"$gcc_build/" -B"$libdir/" -B"$toolchain/bin/" -static \
    "$out/kernel-$role.o" "$out/support.o" "$out/driver.o" "$out/dummy.o" -lm \
    -o "$out/tsvc-original-s2102-$role"
done

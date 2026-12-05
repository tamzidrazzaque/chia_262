#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 2 ]]; then
  echo "usage: $0 OUTPUT_DIR RVV_TOOLCHAIN" >&2
  exit 2
fi

: "${SATURN_XGCC:?set SATURN_XGCC to the reviewed GCC xgcc}"
: "${SATURN_GCC_BUILD:?set SATURN_GCC_BUILD to the matching GCC build directory}"
: "${SATURN_XGCC_LIBDIR:?set SATURN_XGCC_LIBDIR to the matching GCC runtime library directory}"

out=$(mkdir -p "$1" && cd "$1" && pwd)
toolchain=$(cd "$2" && pwd)
xgcc=$(readlink -f "$SATURN_XGCC")
gcc_build=$(readlink -f "$SATURN_GCC_BUILD")
libdir=$(readlink -f "$SATURN_XGCC_LIBDIR")
src=$(cd "$(dirname "$0")" && pwd)
base=(-B"$gcc_build/gcc/" -B"$libdir/" -B"$toolchain/bin/" -I"$src"
      -march=rv64gcv_zvbb -mabi=lp64d -mrvv-vector-bits=scalable)

for unit in support driver dummy; do
  "$xgcc" "${base[@]}" -O2 -mtune=rocket -fno-tree-vectorize \
    -c "$src/$unit.c" -o "$out/$unit.o"
done

for role in parent store-request0; do
  case "$role" in
    parent)
      tune=(-mtune=saturn-refv256d128)
      params=(--param=riscv-saturn-direct-strided-store-request-cost=1)
      ;;
    store-request0)
      tune=(-mtune=saturn-refv256d128)
      params=(--param=riscv-saturn-direct-strided-store-request-cost=0)
      ;;
  esac
  "$xgcc" "${base[@]}" -static -O3 -ffast-math "${tune[@]}" "${params[@]}" \
    -c "$src/kernel_s2102.c" -o "$out/kernel-$role.o"
  "$xgcc" -B"$gcc_build/gcc/" -B"$libdir/" -B"$toolchain/bin/" -static \
    "$out/kernel-$role.o" "$out/support.o" "$out/driver.o" "$out/dummy.o" \
    -lm -o "$out/tsvc-original-s2102-$role"
done

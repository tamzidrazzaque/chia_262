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
  if [[ "$role" == parent ]]; then
    request_cost=1
  else
    request_cost=0
  fi
  "$xgcc" "${base[@]}" -static -O3 -ffast-math -mtune=saturn-refv256d128 \
    --param="riscv-saturn-direct-strided-store-request-cost=$request_cost" \
    -c "$src/kernel_s2102.c" -o "$out/kernel-$role.o"
  "$xgcc" -B"$gcc_build/gcc/" -B"$libdir/" -B"$toolchain/bin/" -static \
    "$out/kernel-$role.o" "$out/support.o" "$out/driver.o" "$out/dummy.o" \
    -lm -o "$out/tsvc-original-s2102-scale-$role"
done

# Build the stock Rocket-tuned control separately to verify whether it aliases
# the default Saturn parent under the exact scale-harness source and flags.
"$xgcc" "${base[@]}" -static -O3 -ffast-math -mtune=rocket \
  -c "$src/kernel_s2102.c" -o "$out/kernel-stock.o"
"$xgcc" -B"$gcc_build/gcc/" -B"$libdir/" -B"$toolchain/bin/" -static \
  "$out/kernel-stock.o" "$out/support.o" "$out/driver.o" "$out/dummy.o" \
  -lm -o "$out/tsvc-original-s2102-scale-stock"
if ! cmp -s "$out/tsvc-original-s2102-scale-stock" \
    "$out/tsvc-original-s2102-scale-parent"; then
  echo "stock Rocket ELF differs from the parent; add it as an explicit role" >&2
  exit 1
fi
echo "stock Rocket ELF is byte-identical to parent"

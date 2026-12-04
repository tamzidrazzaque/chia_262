#!/usr/bin/env bash
set -euo pipefail
if [[ $# -ne 2 ]]; then
  echo "usage: $0 OUTPUT_DIR RVV_TOOLCHAIN" >&2; exit 2
fi
out=$(mkdir -p "$1" && cd "$1" && pwd)
rvv_toolchain=$(cd "$2" && pwd)
xgcc=${SATURN_XGCC:?set SATURN_XGCC to the pinned GCC xgcc}
libgcc_dir=${SATURN_XGCC_LIBDIR:?set SATURN_XGCC_LIBDIR to the pinned GCC target libdir}
base=(-B"$(dirname "$xgcc")/" -B"$libgcc_dir/" -B"$rvv_toolchain/bin/" -I"$(dirname "$0")" \
      -march=rv64gcv_zvbb -mabi=lp64d -mrvv-vector-bits=scalable -DSIMULATOR \
      -DUSE_CYCLE -DPREFAULT -DTSVC_ITERATIONS=10)
src=$(cd "$(dirname "$0")" && pwd)
"$xgcc" "${base[@]}" -O2 -mtune=rocket -fno-tree-vectorize -c "$src/support.c" -o "$out/support.o"
"$xgcc" "${base[@]}" -O2 -mtune=rocket -fno-tree-vectorize -c "$src/driver.c" -o "$out/driver.o"
"$xgcc" "${base[@]}" -O2 -mtune=rocket -fno-tree-vectorize -c "$src/dummy.c" -o "$out/dummy.o"
for role in scalar stock saturn; do
  case "$role" in
    scalar) tune=(-mtune=rocket -fno-tree-loop-vectorize -fno-tree-slp-vectorize) ;;
    stock) tune=(-mtune=rocket) ;;
    saturn) tune=(-mtune=saturn-refv256d128) ;;
  esac
  "$xgcc" "${base[@]}" -static -O3 -ffast-math "${tune[@]}" -c "$src/kernel_s000.c" -o "$out/kernel-$role.o"
  "$xgcc" "${base[@]}" -B"$(dirname "$xgcc")/" -B"$libgcc_dir/" -B"$rvv_toolchain/bin/" -static \
    "$out/kernel-$role.o" "$out/support.o" "$out/driver.o" "$out/dummy.o" -lm \
    -o "$out/tsvc2-portable-s000-$role"
done

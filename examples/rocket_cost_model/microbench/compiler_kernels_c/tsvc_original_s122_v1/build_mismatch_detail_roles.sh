#!/usr/bin/env bash
set -euo pipefail
if [[ $# -ne 2 ]]; then
  echo "usage: $0 OUTPUT_DIR RVV_TOOLCHAIN" >&2
  exit 2
fi
out=$(mkdir -p "$1" && cd "$1" && pwd)
rvv_toolchain=$(cd "$2" && pwd)
xgcc=${SATURN_XGCC:?set SATURN_XGCC to the pinned GCC xgcc}
libgcc_dir=${SATURN_XGCC_LIBDIR:?set SATURN_XGCC_LIBDIR to the pinned GCC target libdir}
src=$(cd "$(dirname "$0")" && pwd)
base=(-B"$(dirname "$xgcc")/" -B"$libgcc_dir/" -B"$rvv_toolchain/bin/" \
      -I"$src" -march=rv64gcv_zvbb -mabi=lp64d -mrvv-vector-bits=scalable \
      -DTSVC_ITERATIONS=10)
for unit in support dummy; do
  "$xgcc" "${base[@]}" -O2 -mtune=rocket -fno-tree-vectorize \
    -c "$src/$unit.c" -o "$out/$unit.o"
done
"$xgcc" "${base[@]}" -O2 -mtune=rocket -fno-tree-vectorize \
  -c "$src/driver_mismatch_detail.c" -o "$out/driver_mismatch_detail.o"
for role in scalar stock saturn; do
  case "$role" in
    scalar) tune=(-mtune=rocket -fno-tree-loop-vectorize -fno-tree-slp-vectorize) ;;
    stock) tune=(-mtune=rocket) ;;
    saturn) tune=(-mtune=saturn-refv256d128) ;;
  esac
  "$xgcc" "${base[@]}" -static -O3 -ffast-math "${tune[@]}" \
    -c "$src/kernel_s122.c" -o "$out/kernel-$role.o"
  "$xgcc" -B"$(dirname "$xgcc")/" -B"$libgcc_dir/" -B"$rvv_toolchain/bin/" \
    -static "$out/kernel-$role.o" "$out/support.o" \
    "$out/driver_mismatch_detail.o" "$out/dummy.o" -lm \
    -o "$out/tsvc-original-s122-mismatch-detail-$role"
done

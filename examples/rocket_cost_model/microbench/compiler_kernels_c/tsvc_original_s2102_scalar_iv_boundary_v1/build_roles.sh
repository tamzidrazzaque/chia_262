#!/usr/bin/env bash
set -euo pipefail
if [[ $# -ne 2 ]]; then
  echo "usage: $0 OUTPUT_DIR RVV_TOOLCHAIN_BIN" >&2
  exit 2
fi
out=$(mkdir -p "$1" && cd "$1" && pwd)
toolchain=$(cd "$2" && pwd)
src=$(cd "$(dirname "$0")" && pwd)
xgcc=${SATURN_XGCC:-/scratch/trazzaque/Corey/saturn-vector-control-cost-20261206/build/gcc/xgcc}
gcc_build=${SATURN_GCC_BUILD:-$(dirname "$xgcc")}
libdir=${SATURN_XGCC_LIBDIR:-/home/eecs/trazzaque/spec2017-research/toolchain/lib/gcc/riscv64-unknown-linux-gnu/15.1.0}
stock_gcc=${SATURN_STOCK_GCC:-/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-gcc}
prefix=${SATURN_XGCC_PREFIX:-/scratch/trazzaque/Corey/gcc-saturn-divrem-clean-20261202/install-fullsource}

sha() { sha256sum "$1" | awk '{print $1}'; }
expect_hash() {
  local path=$1 expected=$2 label=$3 actual
  actual=$(sha "$path")
  [[ "$actual" == "$expected" ]] || {
    echo "$label identity mismatch: $actual" >&2
    exit 1
  }
}
expect_hash "$xgcc" f39c4f7dd68fda1f9074d3b4ef9c42f610e52b0107c267b033d5a457ac66af4d xgcc
expect_hash "$gcc_build/cc1" 32aeabc76c700b61556d38a3b489655d287a74cc4a848e91146d4df4ef253355 cc1
stock_cc1=$($stock_gcc -print-prog-name=cc1)
stock_cc1=$(readlink -f "$stock_cc1")
expect_hash "$stock_gcc" e46d71073c10417353a0718bff6bfadb818757b887da2622d353926a26700b0c stock-gcc
expect_hash "$stock_cc1" 76be8d48f8ac84864accea4310ca3acb911ff6ce6014607874c6570f6f1976ce stock-cc1
repo=$(git -C "$src" rev-parse --show-toplevel)
expect_hash "$repo/examples/rocket_cost_model/hardware_review/characterization/chia-loop-control-balanced-20261206/loop-control-ablation.patch" 69d3ff9389ce791e7824d642bdb9beb049ba849697fa1cd3368f77e1188b9ab1 scalar-iv-patch

common=(-I"$src" -march=rv64gcv_zvbb -mabi=lp64d
        -mrvv-vector-bits=scalable -fno-lto)
xbase=(-B"$gcc_build/" -B"$libdir/" -B"$prefix/bin/" "${common[@]}")
for n in 23 24; do
  d="$out/n$n"
  mkdir -p "$d"
  for unit in support driver dummy; do
    "$xgcc" "${xbase[@]}" -DLEN2=$n -O2 -mtune=rocket \
      -fno-tree-vectorize -fno-tree-slp-vectorize \
      -c "$src/$unit.c" -o "$d/$unit.o"
  done
  for role in stock parent scalar scalar-iv; do
    case "$role" in
      stock) compiler=("$stock_gcc")
             tune=(-mtune=rocket) params=() ;;
      parent) compiler=("$xgcc")
              tune=(-mtune=saturn-refv256d128) params=() ;;
      scalar) compiler=("$xgcc")
              tune=(-mtune=rocket -fno-tree-loop-vectorize -fno-tree-slp-vectorize) params=() ;;
      scalar-iv) compiler=("$xgcc")
                 tune=(-mtune=saturn-refv256d128)
                 params=(--param=riscv-saturn-direct-strided-scalar-control=1) ;;
    esac
    if [[ "$role" == stock ]]; then
      # Do not pass the experimental GCC -B prefix here: GCC uses it to find
      # cc1 as well as assembler/linker, which silently substitutes patched
      # cc1 into the installed stock driver. The exact stock cc1 was hashed
      # above; compile its kernel object with its native toolchain paths.
      compile_base=("${common[@]}")
    else
      compile_base=("${xbase[@]}")
    fi
    "${compiler[@]}" "${compile_base[@]}" -DLEN2=$n -O3 -ffast-math \
      "${tune[@]}" "${params[@]}" \
      -fdump-tree-vect-details="$d/$role.vect" \
      -c "$src/kernel_s2102.c" -o "$d/kernel-$role.o"
    "$xgcc" -B"$gcc_build/" -B"$libdir/" -B"$prefix/bin/" -static \
      -march=rv64gcv_zvbb -mabi=lp64d -mrvv-vector-bits=scalable \
      "$d/kernel-$role.o" "$d/support.o" "$d/driver.o" "$d/dummy.o" -lm \
      -o "$d/tsvc-original-s2102-$role.elf"
  done
done

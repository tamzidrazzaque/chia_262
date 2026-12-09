#!/usr/bin/env bash
set -euo pipefail
if [[ $# -lt 5 || $# -gt 6 ]]; then
  echo "usage: $0 OUT_DIR STOCK_GCC V2_XGCC SEED_PROFILE CANDIDATE_PROFILE [TSVC_SRC_DIR]" >&2
  exit 2
fi
root=$(cd "$(dirname "$0")/../.." && pwd)
campaign="$root/integrated-rocket-saturn-campaign-20261208"
out=$(mkdir -p "$1" && cd "$1" && pwd)
stock=$(realpath "$2")
xgcc=$(realpath "$3")
seed=$(realpath "$4")
candidate=$(realpath "$5")
src="${6:-$campaign/benchmarks/tsvc-original/src}"
libgcc="${LIBGCC_DIR:-/home/eecs/trazzaque/spec2017-research/toolchain/lib/gcc/riscv64-unknown-linux-gnu/15.1.0}"
qemu="${QEMU_RISCV64:-$root/gcc-saturn-divrem-clean-20261202/qemu-user/usr/bin/qemu-riscv64-static}"
objdump="${OBJDUMP_RISCV64:-/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-objdump}"
mkdir -p "$out/source"
cp "$src/tsvc.c" "$src/common.c" "$src/array_defs.h" "$out/source/"
sed 's/^#define iterations 100000$/#define iterations 256/' "$src/common.h" > "$out/source/common.h"
cp "$campaign/scripts/tsvc_changed_kernels_oracle.c" "$campaign/scripts/tsvc_changed_kernels_dummy.c" "$out/source/"
base=(-march=rv64gcv_zvbb_zvl256b -mabi=lp64d -mrvv-vector-bits=scalable -fno-lto -static -I"$out/source")

build_role() {
  local role=$1 compiler=$2 tune=$3 profile=${4:-}
  local dir="$out/$role"
  mkdir -p "$dir"
  local cc=("$compiler")
  if [[ "$compiler" == "$xgcc" ]]; then cc+=(-B"$(dirname "$xgcc")/" -B"$libgcc/" -B/home/eecs/trazzaque/spec2017-research/toolchain/bin/); fi
  local params=()
  if [[ -n "$profile" ]]; then
    mapfile -t params < <(python3 "$campaign/scripts/profile.py" "$profile" --tune saturn-refv256d128 | tr ' ' '\n')
  fi
  "${cc[@]}" "${base[@]}" -O2 -mtune=rocket -fno-tree-vectorize -c "$out/source/common.c" -o "$dir/common.o"
  "${cc[@]}" "${base[@]}" -O2 -mtune=rocket -fno-tree-vectorize -c "$out/source/tsvc_changed_kernels_dummy.c" -o "$dir/dummy.o"
  "${cc[@]}" "${base[@]}" -O3 -ffast-math "$tune" "${params[@]}" \
    -fopt-info-vec-all="$dir/vectorizer.txt" -fdump-tree-vect-details="$dir/vect.dump" \
    -Dmain=tsvc_original_main -c "$out/source/tsvc.c" -o "$dir/tsvc.o"
  "${cc[@]}" "${base[@]}" -O2 -mtune=rocket -fno-tree-vectorize -c "$out/source/tsvc_changed_kernels_oracle.c" -o "$dir/oracle.o"
  "${cc[@]}" -static "$dir/tsvc.o" "$dir/common.o" "$dir/dummy.o" "$dir/oracle.o" -lm -o "$dir/check"
  "$objdump" -d "$dir/check" > "$dir/disassembly.txt"
}

build_role stock "$stock" -mtune=rocket
build_role seed "$xgcc" -mtune=saturn-refv256d128 "$seed"
build_role candidate "$xgcc" -mtune=saturn-refv256d128 "$candidate"
for role in stock seed candidate; do
  for kernel in s000 s111 s112 s122 s2102 s31111; do
    "$qemu" -cpu rv64,v=true,zvbb=true,vlen=256,elen=64,vext_spec=v1.0 "$out/$role/check" "$kernel" > "$out/$role/$kernel.stdout" 2> "$out/$role/$kernel.stderr"
  done
done
printf 'Completed: %s\n' "$out"

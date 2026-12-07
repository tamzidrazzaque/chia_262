#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 4 ]]; then
  echo "usage: $0 STOCK_GCC V2_XGCC QEMU_RISCV64 OUTPUT_DIR" >&2
  exit 2
fi
stock=$(realpath "$1")
xgcc=$(realpath "$2")
qemu=$(realpath "$3")
out=$(mkdir -p "$4" && cd "$4" && pwd)
here=$(cd "$(dirname "$0")" && pwd)
model=$(cd "$here/../../../candidates/saturn-comprehensive-v2" && pwd)
profile_tool="$model/profile.py"
base=(-march=rv64gcv_zvbb_zvl256b -mabi=lp64d -mrvv-vector-bits=scalable
      -O3 -ffast-math -fno-lto)

profile_args() {
  read -r -a args <<< "$(python3 "$profile_tool" "$1" --tune saturn-refv256d128)"
}

build_one() {
  local role=$1 compiler=$2 profile=$3 tune=$4
  local flags=() compiler_prefix=()
  if [[ "$compiler" == "$xgcc" ]]; then
    compiler_prefix=(-B"$(dirname "$xgcc")/")
  fi
  if [[ "$tune" == saturn ]]; then
    profile_args "$profile"
    flags=(-mtune=saturn-refv256d128 "${args[@]}")
  else
    flags=(-mtune=rocket)
  fi
  local dir="$out/$role"
  mkdir -p "$dir"
  "$compiler" "${compiler_prefix[@]}" "${base[@]}" "${flags[@]}" -c "$here/kernels.c" \
    -o "$dir/kernels.o" -fopt-info-vec-all="$dir/vectorizer.txt" \
    -fdump-tree-vect-details="$dir/vect.dump"
  "$stock" "${base[@]}" -mtune=rocket -fno-tree-loop-vectorize \
    -fno-tree-slp-vectorize -c "$here/dummy.c" -o "$dir/dummy.o"
  "$stock" "${base[@]}" -mtune=rocket -fno-tree-loop-vectorize \
    -fno-tree-slp-vectorize -D'MODEL_ROLE="'"$role"'"' \
    -c "$here/driver.c" -o "$dir/driver.o"
  "$stock" -static "${base[@]}" -mtune=rocket \
    "$dir/kernels.o" "$dir/dummy.o" "$dir/driver.o" -lm -o "$dir/program"
  "$qemu" -cpu rv64,v=true,vlen=256,elen=64,vext_spec=v1.0,zvbb=true \
    "$dir/program" > "$dir/qemu.txt"
  grep -q '^V2_MIXED_RESULT|status=pass|' "$dir/qemu.txt"
  grep -q '^V2_MIXED_POST_ORACLE|status=pass|' "$dir/qemu.txt"
  sha256sum "$dir/program" | awk '{print $1}' > "$dir/elf.sha256"
  sha256sum "$compiler" | awk '{print $1}' > "$dir/compiler.sha256"
  printf '%s\n' "$role" > "$dir/role.txt"
  printf 'QEMU_CORRECTNESS_PASS role=%s elf=%s\n' "$role" "$(cat "$dir/elf.sha256")"
}

build_one stock "$stock" "" rocket
build_one v2_parent "$xgcc" "$model/profiles/saturn-parent-on-v2-compiler.json" saturn
build_one integrated_v1_on_v2 "$xgcc" "$model/profiles/integrated-v1-settings-on-v2-compiler.json" saturn
build_one v2_primary "$xgcc" "$model/profile.json" saturn
build_one v2_diagnostic "$xgcc" "$model/profiles/all-implemented-mechanisms-diagnostic.json" saturn
build_one v2_store4 "$xgcc" "$model/profiles/contiguous-store-extra-beat-4.json" saturn
build_one v2_fpdiv8 "$xgcc" "$model/profiles/fp-div-element-8-boundary.json" saturn

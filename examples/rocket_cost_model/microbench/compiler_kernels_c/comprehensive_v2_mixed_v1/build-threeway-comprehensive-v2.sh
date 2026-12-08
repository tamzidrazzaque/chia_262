#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 5 ]]; then
  echo "usage: $0 STOCK_GCC NUMERICAL_ONLY_GCC V2_XGCC QEMU_RISCV64 OUTPUT_DIR" >&2
  exit 2
fi

stock=$(realpath "$1")
numerical=$(realpath "$2")
xgcc=$(realpath "$3")
qemu=$(realpath "$4")
out=$(mkdir -p "$5" && cd "$5" && pwd)
here=$(cd "$(dirname "$0")" && pwd)
model=$(cd "$here/../../../candidates/saturn-comprehensive-v2" && pwd)

check_hash() {
  local path=$1 expected=$2 actual
  actual=$(sha256sum "$path" | awk '{print $1}')
  if [[ "$actual" != "$expected" ]]; then
    echo "artifact hash mismatch: $path" >&2
    return 1
  fi
}

num_prefix=$(cd "$(dirname "$numerical")/.." && pwd)
v2_dir=$(dirname "$xgcc")
check_hash "$stock" e46d71073c10417353a0718bff6bfadb818757b887da2622d353926a26700b0c
check_hash "$numerical" f2a0ad93872f29db08bf17472f2d9009880641fea9f5d4195ddb917679267537
check_hash "$num_prefix/frontends/cc1" 0aff84990be8813141510d2a9f842c22ccdd8242e90973aa48a5f3b7e1d56987
check_hash "$xgcc" b5a44a6b3867c17e7b431dfa5456302e09cd5eb01baab4355854112d820d4022
check_hash "$v2_dir/cc1" 3e058da2e2c7b2dd48220212e7364424cdfbe260342e56e4d8f6fee417c99929
check_hash "$qemu" be89e201dc6112ef101617ab575c95119ad123f80ca2b51b6c36ef218ac9df65

base=(-march=rv64gcv_zvbb_zvl256b -mabi=lp64d -mrvv-vector-bits=scalable
      -O3 -ffast-math -fno-lto)

profile_args() {
  read -r -a args <<< "$(python3 "$model/profile.py" "$1" --tune saturn-refv256d128)"
}

build_one() {
  local role=$1 compiler=$2 compiler_kind=$3 profile=$4 tune=$5
  local flags=() prefix=()
  local role_define="-DMODEL_ROLE=\"${role}\""
  if [[ "$compiler_kind" == v2 ]]; then
    prefix=(-B"$v2_dir/")
    profile_args "$profile"
    flags=(-mtune=saturn-refv256d128 "${args[@]}")
  elif [[ "$compiler_kind" == numerical ]]; then
    flags=(-mtune=rocket)
  else
    flags=(-mtune=rocket)
  fi

  local dir="$out/$role"
  mkdir -p "$dir"
  "$compiler" "${prefix[@]}" "${base[@]}" "${flags[@]}" \
    -c "$here/kernels.c" -o "$dir/kernels.o" \
    -fopt-info-vec-all="$dir/vectorizer.txt" \
    -fdump-tree-vect-details="$dir/vect.dump"
  "$stock" "${base[@]}" -mtune=rocket \
    -fno-tree-loop-vectorize -fno-tree-slp-vectorize \
    "$role_define" -c "$here/driver.c" -o "$dir/driver.o"
  "$stock" "${base[@]}" -mtune=rocket \
    -fno-tree-loop-vectorize -fno-tree-slp-vectorize \
    -c "$here/dummy.c" -o "$dir/dummy.o"
  "$stock" -static "${base[@]}" -mtune=rocket \
    "$dir/kernels.o" "$dir/dummy.o" "$dir/driver.o" -lm -o "$dir/program"
  "$qemu" -cpu rv64,v=true,vlen=256,elen=64,vext_spec=v1.0,zvbb=true \
    "$dir/program" > "$dir/qemu.txt"
  grep -q "^V2_MIXED_RESULT|status=pass|role=$role|" "$dir/qemu.txt"
  grep -q '^V2_MIXED_POST_ORACLE|status=pass|' "$dir/qemu.txt"
  sha256sum "$dir/program" | awk '{print $1}' > "$dir/elf.sha256"
  sha256sum "$dir/kernels.o" | awk '{print $1}' > "$dir/kernels.sha256"
  printf '%s\n' "$role" > "$dir/role.txt"
  echo "QEMU_CORRECTNESS_PASS role=$role elf=$(cat "$dir/elf.sha256")"
}

build_one stock "$stock" stock "" rocket
build_one numerical_only_28 "$numerical" numerical "" rocket
build_one v2_primary "$xgcc" v2 "$model/profile.json" saturn
build_one comprehensive_structural_v2 "$xgcc" v2 \
  "$model/profiles/comprehensive-structural-v2-experimental.json" saturn

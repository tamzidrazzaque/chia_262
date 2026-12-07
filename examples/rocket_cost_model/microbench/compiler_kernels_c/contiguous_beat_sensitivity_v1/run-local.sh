#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 4 ]]; then
  echo "usage: $0 XGCC LINK_DRIVER QEMU_RISCV64 OUTPUT_DIR" >&2
  exit 2
fi
xgcc=$1
link_driver=$2
qemu=$3
out=$4
here=$(cd "$(dirname "$0")" && pwd)
model=$(cd "$here/../../../candidates/saturn-comprehensive-v2" && pwd)
profile="$model/profile.json"
mkdir -p "$out"
mapfile -t profile_args < <(python3 "$model/profile.py" "$profile" --tune saturn-refv256d128 | xargs -n1)

for n in 8 16 32 64; do
  for extra in 0 1 2 4; do
    stem="$out/n${n}-extra${extra}"
    common=( -march=rv64gcv_zvbb_zvl256b -mabi=lp64d
      -mtune=saturn-refv256d128 -mrvv-vector-bits=scalable
      -O3 -ftree-vectorize -DN="$n" "${profile_args[@]}"
      --param=riscv-saturn-contiguous-load-extra-beat-cost="$extra"
      --param=riscv-saturn-contiguous-store-extra-beat-cost="$extra" )
    "$xgcc" -B"$(dirname "$xgcc")/" "${common[@]}" -S "$here/kernel.c" \
      -o "$stem.s" -fopt-info-vec-all="$stem.opt" \
      -fdump-tree-vect-details="$stem.vect"
    "$xgcc" -B"$(dirname "$xgcc")/" "${common[@]}" -c "$here/kernel.c" \
      -o "$stem.o"
    "$link_driver" -static -march=rv64gcv_zvbb_zvl256b -mabi=lp64d \
      "$stem.o" -o "$stem.elf"
    "$qemu" -cpu rv64,v=true,vlen=256,elen=64,vext_spec=v1.0,zvbb=true \
      "$stem.elf"
    printf 'N=%s extra_beat=%s qemu=PASS ' "$n" "$extra"
    sha256sum "$stem.elf" | awk '{print "elf_sha256=" $1}'
  done
done

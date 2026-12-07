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

printf 'trip_count\tload_extra_beat\tstore_extra_beat\tqemu\telf_sha256\tasm_sha256\tfirst_vset\tvector_ops\n' > "$out/summary.tsv"
for n in 8 16 32 64; do
  for pair in 0,0 4,0 0,4 4,4; do
    IFS=, read -r load store <<< "$pair"
    stem="$out/n${n}-load${load}-store${store}"
    common=( -march=rv64gcv_zvbb_zvl256b -mabi=lp64d
      -mtune=saturn-refv256d128 -mrvv-vector-bits=scalable
      -O3 -ftree-vectorize -DN="$n" "${profile_args[@]}"
      --param=riscv-saturn-contiguous-load-extra-beat-cost="$load"
      --param=riscv-saturn-contiguous-store-extra-beat-cost="$store" )
    "$xgcc" -B"$(dirname "$xgcc")/" "${common[@]}" -S "$here/kernel.c" \
      -o "$stem.s" -fopt-info-vec-all="$stem.opt" \
      -fdump-tree-vect-details="$stem.vect"
    "$xgcc" -B"$(dirname "$xgcc")/" "${common[@]}" -c "$here/kernel.c" \
      -o "$stem.o"
    "$link_driver" -static -march=rv64gcv_zvbb_zvl256b -mabi=lp64d \
      "$stem.o" -o "$stem.elf"
    "$qemu" -cpu rv64,v=true,vlen=256,elen=64,vext_spec=v1.0,zvbb=true \
      "$stem.elf"
    elf_sha=$(sha256sum "$stem.elf" | awk '{print $1}')
    asm_sha=$(sha256sum "$stem.s" | awk '{print $1}')
    first_vset=$(awk '/vset(i)?vli/ {gsub(/^[[:space:]]+/, ""); print; exit}' "$stem.s")
    vector_ops=$(grep -Ec '\b(vle|vse|vadd|vfadd|vset)' "$stem.s" || true)
    printf '%s\t%s\t%s\tPASS\t%s\t%s\t%s\t%s\n' \
      "$n" "$load" "$store" "$elf_sha" "$asm_sha" "$first_vset" "$vector_ops" \
      >> "$out/summary.tsv"
    printf 'N=%s load=%s store=%s qemu=PASS elf_sha256=%s first_vset=%s\n' \
      "$n" "$load" "$store" "$elf_sha" "$first_vset"
  done
done

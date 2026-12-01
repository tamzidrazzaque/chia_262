#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 3 ]]; then
  echo "usage: $0 V3_COMPILER WIDTH_ONLY_COMPILER OUTPUT_DIR" >&2
  exit 2
fi

v3_cc=$1
width_cc=$2
out_dir=$3
mkdir -p "$out_dir"
chmod 700 "$out_dir"
probe="$(dirname "$0")/path-scope-probe.c"
flags=(-O3 -S -march=rv64gcv_zvbb -mabi=lp64d
       -mtune=saturn-refv256d128 -mrvv-vector-bits=scalable)
v3_args=()
if [[ $(basename "$v3_cc") == xgcc ]]; then
  v3_args=(-B"$(dirname "$v3_cc")")
fi

"$v3_cc" "${v3_args[@]}" "${flags[@]}" \
  -fdump-tree-vect-details="$out_dir/v3.vect" \
  -o "$out_dir/v3.s" "$probe"
"$width_cc" "${flags[@]}" \
  -fdump-tree-vect-details="$out_dir/width-only.vect" \
  -o "$out_dir/width-only.s" "$probe"

cmp "$out_dir/v3.s" "$out_dir/width-only.s"
sha256sum "$probe" "$v3_cc" "$width_cc" \
  "$out_dir/v3.s" "$out_dir/v3.vect" "$out_dir/width-only.vect"

#!/usr/bin/env bash
set -euo pipefail
if [[ $# -ne 1 ]]; then
  echo "usage: $0 SPLIT_V1_GCC_SOURCE_ROOT (after indexed-memory-split-v1.patch)" >&2
  exit 2
fi
src=$1
here=$(cd -- "$(dirname -- "$0")" && pwd)
expected_patch=d1adf0ec497c4973331173c113f3f7b61fa9f8ef12f3e4d90beda45a67456ded
actual_patch=$(sha256sum "$here/setup-coefficient-1.patch" | awk '{print $1}')
[[ "$actual_patch" == "$expected_patch" ]] || { echo 'sensitivity patch hash mismatch' >&2; exit 1; }
expected_input=6533b4ba2ffcc2846ee11d16ddc722b226e61683d6eec00c484b96aefccf83f4
expected_output=218b2673df412248328537e0e2aef56001ad21fba7fcc5a6b31400d36989391c
actual_input=$(sha256sum "$src/gcc/config/riscv/riscv.cc" | awk '{print $1}')
[[ "$actual_input" == "$expected_input" ]] || { echo 'neutral V3+split source hash mismatch' >&2; exit 1; }
(cd "$src" && patch --dry-run -p1 < "$here/setup-coefficient-1.patch")
(cd "$src" && patch -p1 < "$here/setup-coefficient-1.patch")
actual_output=$(sha256sum "$src/gcc/config/riscv/riscv.cc" | awk '{print $1}')
[[ "$actual_output" == "$expected_output" ]] || { echo 'setup=1 source hash mismatch' >&2; exit 1; }
printf 'Verified setup coefficient 1 patch %s; output source SHA-256 %s.\n' "$actual_patch" "$actual_output"

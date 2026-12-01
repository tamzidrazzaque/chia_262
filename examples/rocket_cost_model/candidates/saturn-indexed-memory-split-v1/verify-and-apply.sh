#!/usr/bin/env bash
set -euo pipefail
if [[ $# -ne 1 ]]; then
  echo "usage: $0 V3_GCC_SOURCE_ROOT" >&2
  exit 2
fi
src=$1
here=$(cd -- "$(dirname -- "$0")" && pwd)
expected_patch=17bde884e15f56114539f608eaa83c28cd3a88e4064b4019584711587fbc8106
actual_patch=$(sha256sum "$here/indexed-memory-split-v1.patch" | awk '{print $1}')
[[ "$actual_patch" == "$expected_patch" ]] || { echo "patch hash mismatch" >&2; exit 1; }
declare -A expected=(
  [gcc/target.h]=79fc25167f6d09272bec5682f790aede966a4299b844149abd1b76582cc6e376
  [gcc/tree-vectorizer.cc]=411bb862e656c002a50aa849aa081f90d38f53edcc91a4b8ec02460a61038784
  [gcc/tree-vect-stmts.cc]=56067dfe451e11b7c07a51ccdd054b00139329d596b99049fce851a23c94b728
  [gcc/targhooks.cc]=a857ae8c92c3866c6faf91544042030237146989436e6b3244dbb821e5caa236
  [gcc/config/riscv/riscv.cc]=1ddb4c778936e118eee48702f13f394c0ef03d90bac5b4889ce8dbb4b6a6384a
)
for rel in "${!expected[@]}"; do
  actual=$(sha256sum "$src/$rel" | awk '{print $1}')
  [[ "$actual" == "${expected[$rel]}" ]] || { echo "V3 base hash mismatch: $rel" >&2; exit 1; }
done
(cd "$src" && patch --dry-run -p1 < "$here/indexed-memory-split-v1.patch")
(cd "$src" && patch -p1 < "$here/indexed-memory-split-v1.patch")
printf 'Verified patch %s on V3 source; base file hashes matched.\n' "$actual_patch"

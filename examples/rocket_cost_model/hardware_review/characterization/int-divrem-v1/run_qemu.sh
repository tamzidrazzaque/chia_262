#!/usr/bin/env bash
set -euo pipefail

suite_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
cc=${RISCV_CC:-riscv64-unknown-linux-gnu-gcc}
objdump=${RISCV_OBJDUMP:-riscv64-unknown-linux-gnu-objdump}
qemu=${QEMU_RISCV64:-qemu-riscv64-static}
sysroot=${RISCV_SYSROOT:-}
build_dir=${BUILD_DIR:-"${TMPDIR:-/tmp}/saturn-int-divrem-v1"}
mkdir -p "$build_dir"

"$cc" -O2 -fno-tree-vectorize -march=rv64gcv_zvbb -mabi=lp64d \
  -mtune=saturn-refv256d128 -mrvv-vector-bits=scalable -static \
  "$suite_dir/bench.c" "$suite_dir/kernels.S" \
  -o "$build_dir/int-divrem-v1"
python3 "$suite_dir/audit_elf.py" "$objdump" "$build_dir/int-divrem-v1"

qemu_args=()
if [[ -n "$sysroot" ]]; then qemu_args+=(-L "$sysroot"); fi
"$qemu" "${qemu_args[@]}" -cpu rv64,v=true,vlen=256,elen=64 \
  "$build_dir/int-divrem-v1" | tee "$build_dir/qemu.log"
grep -q '^SUMMARY pass=54 fail=0$' "$build_dir/qemu.log"
printf 'QEMU functional validation passed; cycle deltas in this log are not timing data.\n'

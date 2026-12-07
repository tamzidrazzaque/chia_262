#!/usr/bin/env bash
set -euo pipefail

: "${XGCC:?set XGCC to the hash-bound Saturn xgcc}"
: "${STOCK_GCC:?set STOCK_GCC to the hash-bound external stock GCC driver}"
: "${OBJDUMP:?set OBJDUMP to a RISC-V objdump}"
: "${QEMU:?set QEMU to qemu-riscv64-static}"
: "${OUT_DIR:?set OUT_DIR to a new private scratch directory}"

script_dir=$(cd -- "$(dirname -- "$0")" && pwd)
source_file="$script_dir/kernel.c"
reference_file="$script_dir/reference.c"
stock_prefix=$(cd -- "$(dirname -- "$STOCK_GCC")/.." && pwd)
xgcc_dir=$(cd -- "$(dirname -- "$XGCC")" && pwd)

if [[ -e "$OUT_DIR" ]]; then
  echo "refusing to overwrite existing output: $OUT_DIR" >&2
  exit 2
fi
mkdir -p -- "$OUT_DIR"

"$STOCK_GCC" -O2 -mabi=lp64d -march=rv64gc -mtune=rocket \
  -fno-tree-loop-vectorize -fno-tree-slp-vectorize \
  -fno-tree-loop-distribute-patterns -c "$reference_file" \
  -o "$OUT_DIR/reference.o"
"$OBJDUMP" -dr "$OUT_DIR/reference.o" > "$OUT_DIR/reference.disassembly.txt"
if grep -E '(^|[[:space:]])(vset|vle|vlse|vsse|vsseg|vdiv|vrem)' \
    "$OUT_DIR/reference.disassembly.txt"; then
  echo "scalar reference object unexpectedly contains RVV" >&2
  exit 3
fi

common_params=(
  "--param=riscv-saturn-indexed-setup-per-vector-op-cost=1"
  "--param=riscv-saturn-direct-strided-issue-cost=0"
  "--param=riscv-saturn-direct-strided-request-cost=1"
  "--param=riscv-saturn-int-div-issue-cost=1"
)
for role in parent entry8 div3_only div4 integrated_v1 integrated_v1_div3; do
  entry=0 div=0
  case "$role" in
    entry8) entry=8 ;;
    div3_only) div=3 ;;
    div4) div=4 ;;
    integrated_v1) entry=8; div=4 ;;
    integrated_v1_div3) entry=8; div=3 ;;
  esac
  role_dir="$OUT_DIR/$role"
  mkdir -- "$role_dir"
  (
    cd -- "$role_dir"
    "$XGCC" -B"$xgcc_dir/" -B"$stock_prefix/lib/gcc/riscv64-unknown-linux-gnu/15.1.0/" \
      -B"$stock_prefix/bin/" -O3 -static -fno-lto -mabi=lp64d \
      -march=rv64gcv_zvbb -mtune=saturn-refv256d128 -mrvv-vector-bits=scalable \
      -fdump-tree-vect-details -fopt-info-vec-all \
      "${common_params[@]}" \
      "--param=riscv-saturn-direct-strided-entry-cost=$entry" \
      "--param=riscv-saturn-int-div-element-cost=$div" \
      "$source_file" "$OUT_DIR/reference.o" -o "$role_dir/program" \
      2> build.stderr
    "$OBJDUMP" -d --disassemble=kernel "$role_dir/program" > kernel.disassembly.txt
    "$QEMU" -cpu rv64,v=true,vlen=256,elen=64,vext_spec=v1.0 "$role_dir/program" \
      > qemu.stdout 2> qemu.stderr
    sha256sum program kernel.disassembly.txt *.vect qemu.stdout qemu.stderr > SHA256SUMS
  )
done
sha256sum "$source_file" "$reference_file" "$OUT_DIR/reference.o" \
  "$OUT_DIR/reference.disassembly.txt" > "$OUT_DIR/SOURCE-SHA256SUMS"
echo "PASS: six profiles compiled; independent scalar reference checked; all QEMU oracles passed"

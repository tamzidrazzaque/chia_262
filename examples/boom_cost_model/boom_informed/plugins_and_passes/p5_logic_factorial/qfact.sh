#!/bin/bash
# qfact.sh <base S|A|F> [cells...]: build + QEMU bp-model logic driver (400 records, stride 55) for all 48 factorial cells.
D=/scratch/trazzaque/SLICE/boom-research/p5-logic-factorial; Q=/scratch/trazzaque/SLICE/boom-research/p3-anish-ablation/qemu-build
b=$1; shift
cells="$*"
if [ -z "$cells" ]; then for u in "" u; do for l in "" l; do for t in "" t; do for c in "" c; do for br in b3 b4 m12; do
  cells="$cells $b$u$l$t$c-$br"; done; done; done; done; done; fi
for c in $cells; do
  o=$D/builds/$c/s0
  [ -f $o/bp.out ] && grep -q '^I' $o/bp.out && continue
  $D/code/bk.sh $c 0 > /dev/null 2>&1 || { echo "BUILD FAIL $c"; continue; }
  (cd $o && nice -n 15 $Q/qemu-riscv64 -plugin $Q/libbpstat.so,outfile=bp.out ./ld.elf $D/spec-private/lkern/lstates.bin 0 400 55 > ck.txt)
  echo "$c $(cat $o/ck.txt) $(grep '^I' $o/bp.out)"
done

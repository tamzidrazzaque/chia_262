#!/bin/bash
# bk.sh <cell> [seed] : build the HPM logic-solver RTL kernel (lk.elf) and the Linux driver (ld.elf) for a cell.
#  seed 0 = unperturbed layout; seed>0 = whole-TU dead-c.nop layout draw (deadpad_tu.py, P=0.3) on the kernel TU.
D=/scratch/trazzaque/SLICE/boom-research/p5-logic-factorial
BM=/scratch/trazzaque/riscv-gnu-local/bin
T=/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-
cell=$1; seed=${2:-0}
O=$D/builds/$cell/s$seed; mkdir -p $O; cd $O
IFS='|' read -r CC FL <<< "$($D/code/flags.sh $cell)"
echo "$CC $FL seed=$seed" > flags.txt
# kernel TU (medany, bare metal) -> .s -> (deadpad) -> .o
nice -n 15 $CC -O3 -march=rv64gc -mabi=lp64d -mcmodel=medany -fno-pic $FL -S $D/spec-private/lkern/ex2l.F90 -o kern.s 2> cc.err || { cat cc.err; exit 1; }
if [ "$seed" != 0 ]; then python3 $D/code/deadpad_tu.py kern.s kernp.s $seed 0.3 2>> cc.err; else cp kern.s kernp.s; fi
${T}gcc -march=rv64gc -mabi=lp64d -c kernp.s -o kern.o || exit 1
CF="-O2 -march=rv64gc -mabi=lp64d -mcmodel=medany -ffreestanding -fno-builtin -fno-common -nostdlib -nostartfiles"
[ -f $D/builds/common.done ] || { cd $D/builds; $BM/riscv64-unknown-elf-gcc $CF -c $D/code/rtl/ex2lh_hpm.c -o ex2lh.o && \
  $BM/riscv64-unknown-elf-gcc $CF -c $D/spec-private/lkern/l3.c -o states.o && $BM/riscv64-unknown-elf-gcc $CF -c $D/code/rtl/gfstub.c -o gfstub.o && \
  sed 's/\*ex2h.o(.text .text.\*)/*ex2lh.o(.text .text.*) *gfstub.o(.text .text.*)/' $D/code/rtl/link.ld > link.ld && touch common.done; cd $O; }
B=$D/builds
$BM/riscv64-unknown-elf-gcc -march=rv64gc -mabi=lp64d -mcmodel=medany -nostdlib -nostartfiles -T $B/link.ld -Wl,--defsym=KPAD=0 -Wl,--no-relax -Wl,--no-warn-rwx-segments -static -o lk.elf $D/code/rtl/crt.S $B/ex2lh.o kern.o $B/states.o $B/gfstub.o -lgcc || exit 1
$BM/riscv64-unknown-elf-objdump -d lk.elf > lk.dump
# Linux driver (same compiler/flags, default code model) for QEMU counts (seed 0 only)
if [ "$seed" = 0 ]; then
  ${T}gcc -march=rv64gc -mabi=lp64d -c kern.s -o lin.o || exit 1   # identical medany code as the RTL kernel
  ${T}gcc -O2 -c $D/code/rtl/ex2ld.c -o ex2ld.o && ${T}gfortran -static -o ld.elf ex2ld.o lin.o || exit 1
fi
echo "$cell s$seed $(sha256sum lk.elf | cut -c1-16) text=$($BM/riscv64-unknown-elf-size lk.elf | awk 'NR==2{print $1}')"

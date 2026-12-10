#!/bin/bash
# lk.sh NAME "FLAGS" [seed]: logic-solver RTL kernel (HPM harness from p5-logic-factorial) + Linux driver, stock GCC 15.1 -O3 + FLAGS
D=/scratch/trazzaque/SLICE/boom-research/p6-branch-form; BM=/scratch/trazzaque/riscv-gnu-local/bin
T=/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-; n=$1; FL=$2; seed=${3:-0}; C=$D/builds/common
O=$D/builds/lk/$n; mkdir -p $O; cd $O; echo "$FL" > flags.txt
nice -n 15 ${T}gfortran -O3 -march=rv64gc -mabi=lp64d -mcmodel=medany -fno-pic $FL -S $D/private/lkern/ex2l.F90 -o kern.s 2> cc.err || { cat cc.err; exit 1; }
if [ "$seed" != 0 ]; then python3 /scratch/trazzaque/SLICE/boom-research/p5-logic-factorial/code/deadpad_tu.py kern.s kernp.s $seed 0.3; else cp kern.s kernp.s; fi
${T}gcc -march=rv64gc -mabi=lp64d -c kernp.s -o kern.o || exit 1
$BM/riscv64-unknown-elf-gcc -march=rv64gc -mabi=lp64d -mcmodel=medany -nostdlib -nostartfiles -T $C/link.ld -Wl,--defsym=KPAD=0 -Wl,--no-relax -Wl,--no-warn-rwx-segments -static -o lk.elf $C/crt.S $C/ex2lh.o kern.o $C/states.o $C/gfstub.o -lgcc || exit 1
${T}gcc -march=rv64gc -mabi=lp64d -c kern.s -o lin.o && ${T}gcc -O2 -c $C/ex2ld.c -o ex2ld.o && ${T}gfortran -static -o ld.elf ex2ld.o lin.o 2>/dev/null || exit 1
echo "$n $(sha256sum lk.elf | cut -c1-16)"

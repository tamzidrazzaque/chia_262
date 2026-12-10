#!/bin/bash
# padlink.sh NAME PAD : relink spec-private/brute/NAME/ex.o with an unexecuted PAD-byte .text object in front
# (identical instruction stream, program code shifted by PAD bytes; same method as p3-uarch-opps spec/lay).
# Output spec-private/brute/NAME_pPAD/exchange2_NAME_pPAD (+ puzzles.txt link). Private (SPEC-derived).
set -e
D=/scratch/trazzaque/SLICE/boom-research/p5-logic-factorial/spec-private/brute; N=$1; P=$2
T=/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-
O=$D/${N}_p$P; mkdir -p $O; cd $O
printf '\t.section .text\n\t.balign 2\n\t.globl __lay_pad\n__lay_pad:\n\t.space %d\n' $P > pad.S
${T}gcc -c pad.S -o pad.o
${T}gfortran -march=rv64gc -mabi=lp64d -static -O3 pad.o $D/$N/ex.o -o exchange2_${N}_p$P 2>/dev/null
cp $D/Bren/puzzles.txt .
echo "$N relinked with $P-byte pad" > flags.txt
${T}nm exchange2_${N}_p$P | grep 'digits_2.constprop.4.isra'

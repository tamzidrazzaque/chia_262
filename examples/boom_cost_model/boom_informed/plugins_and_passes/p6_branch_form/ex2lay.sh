#!/bin/bash
# ex2lay.sh CELL SEED : exchange2 (single TU) built outside runcpu with the SAME compile command as the SPEC config, then
# whole-TU layout draw: seed 0 = unperturbed (byte-identical .text to the SPEC/F2 build of that cell);
# seed>0 = deadpad_tu.py (dead c.nop after unconditional jumps, P=0.3; p5-logic-factorial method) on the whole TU.
# Output builds/ex2lay/CELL/sSEED/exchange2 (private, SPEC-derived).
set -e
D=/scratch/trazzaque/SLICE/boom-research/p6-branch-form; cell=$1; seed=$2
T=/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-
FC=${T}gfortran; CI=/scratch/trazzaque/SLICE/boom-research/p3-uarch-opps/tools/plugins/ci1/boom_condinc.so
BF="-fplugin=$D/code/bform/bform.so -fplugin-arg-bform-mode=use"
LOP=--param=logical-op-non-short-circuit=0
TU=-mtune=rocket   # F cells: NO -mtune (the F wrapper injects its own -mtune=boom = the F** tune), as p5-combined pFlop.cfg
FC_F=/scratch/trazzaque/SLICE/boom-research/p3-combine-anish/compilers/F/bin/riscv64-unknown-linux-gnu-gfortran
case $cell in
  S)     F="" ;;
  Slc)   F="$LOP -fplugin=$CI" ;;
  Slt)   F="$LOP -ftree-loop-if-convert" ;;
  St)    F="-ftree-loop-if-convert" ;;
  Sc)    F="-fplugin=$CI" ;;
  Sl)    F="$LOP" ;;
  Flop)  FC=$FC_F; TU=""; F="--param=max-completely-peeled-insns=128 $LOP -fopenmp" ;;
  Flopc) FC=$FC_F; TU=""; F="-fopenmp --param=max-completely-peeled-insns=128 $LOP -fplugin=$D/code/condinc_rx/boom_condinc_rx.so" ;;
  lHP|lP|lH) F="$LOP $BF -fplugin-arg-bform-dec=$D/decs/exchange2_${cell}.dec" ;;
  HP|P|H) F="$BF -fplugin-arg-bform-dec=$D/decs/exchange2_$cell.dec" ;;
  Sbc*)  F="-mbranch-cost=${cell#Sbc}" ;;
  *) echo "unknown cell $cell"; exit 2 ;;
esac
O=$D/builds/ex2lay/$cell/s$seed; mkdir -p $O; cd $O
echo "$FC -O3 -g $TU $F seed=$seed" > flags.txt
nice -n 15 $FC -march=rv64gc -mabi=lp64d -static $TU -O3 -g $F -S $D/private/ex2lay/exchange2.fppized.f90 -o ex.s 2> cc.err || { cat cc.err; exit 1; }
if [ "$seed" != 0 ]; then python3 $D/code/deadpad_tu.py ex.s exp.s $seed 0.3 2>> cc.err; else cp ex.s exp.s; fi
${T}gcc -march=rv64gc -mabi=lp64d -c exp.s -o ex.o
${T}gfortran -march=rv64gc -mabi=lp64d -static -O3 ex.o -o exchange2 2>/dev/null
${T}objcopy -O binary -j .text ex.o text.bin
echo "$cell s$seed text_md5=$(md5sum < text.bin | cut -c1-8) sha256=$(sha256sum exchange2 | cut -c1-16) $(tail -1 cc.err)"

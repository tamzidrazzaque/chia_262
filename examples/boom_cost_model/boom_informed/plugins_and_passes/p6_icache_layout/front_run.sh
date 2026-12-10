#!/bin/bash
# front_run.sh EXE OUT RUNDIR [plugin args...] : run EXE under QEMU user with the rvfront MegaBOOM front-end model
# (args taken from $XARGS, default xalanc-style "-v test.xml xalanc.xsl"); writes OUT (+ OUT.tab with dump=1). [model]
set -u
Q=/scratch/trazzaque/SLICE/boom-research/p3-rtl-spec-sampling/qemu/qemu-9.2.4/build/qemu-riscv64
PL=$(dirname $(readlink -f $0))/qemu-front/librvfront.so
E=$1; O=$2; RD=$3; shift 3
EX=""; for a in "$@"; do EX="$EX,$a"; done
cd $RD && exec nice -n 15 $Q -plugin $PL,out=$O$EX $E ${XARGS:--v test.xml xalanc.xsl} > $O.stdout 2> $O.stderr

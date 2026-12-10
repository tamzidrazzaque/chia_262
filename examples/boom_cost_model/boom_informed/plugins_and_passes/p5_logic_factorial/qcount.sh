#!/bin/bash
# qcount.sh OUT EXE ARGS... : exact dynamic instruction / cond-branch counts (bpstat inline mode) [qemu-icount], run in exe dir
Q=/scratch/trazzaque/SLICE/boom-research/p3-anish-ablation/qemu-build; o=$1; shift; cd $(dirname $1)
nice -n 15 $Q/qemu-riscv64 -plugin $Q/libbpstat.so,outfile=$o,mode=inline "$@" > /dev/null 2>&1; grep "^I" $o

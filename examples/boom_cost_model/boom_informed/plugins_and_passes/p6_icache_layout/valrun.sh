#!/bin/bash
# valrun.sh BENCH SIZE EXE OUT : plain QEMU-user run of every workload command (no plugin) + specval.sh -> OUT.val, OUT.<i>.icount
# via the qemu 'insn' counting plugin when available. [qemu-functional] Paths only, no SPEC material.
set -u
D=/scratch/trazzaque/SLICE/boom-research/p6-icache-layout; QS=/home/eecs/trazzaque/spec2017-research/qemu/root/usr/bin/qemu-riscv64-static
B=$1; S=$2; E=$(readlink -f $3); O=$(readlink -f $(dirname $4))/$(basename $4)
RD=$D/private/rd/${B%%.*}_$S; I=/home/eecs/trazzaque/spec2017-research/install/benchspec/CPU/$B/data
if [ ! -f $RD/.ok ]; then mkdir -p $RD; [ -d $I/all/input ] && cp -r $I/all/input/. $RD/; cp -r $I/$S/input/. $RD/; touch $RD/.ok; fi
[ -s $O.val ] && exit 0
i=0
while IFS='|' read -r args stdin; do
  i=$((i+1)); W=$RD/v$$_$i; mkdir -p $W; cp -rs $RD/. $W/ 2>/dev/null; rm -f $W/.ok
  ( cd $W && if [ -n "$stdin" ]; then nice -n 15 $QS $E $args < $stdin > $O.$i.stdout 2> $O.$i.stderr
    else nice -n 15 $QS $E $args > $O.$i.stdout 2> $O.$i.stderr; fi; echo "rc=$?" > $O.$i.rc )
  for s in $W/*.s; do [ -f "$s" ] && [ ! -L "$s" ] && mv "$s" $O.$i.s; done; rm -rf $W
done < <($D/code/benchcmd.sh $B $S)
{ sha256sum $E; $D/code/specval.sh $B $S $O; } > $O.val.tmp 2>&1; mv $O.val.tmp $O.val

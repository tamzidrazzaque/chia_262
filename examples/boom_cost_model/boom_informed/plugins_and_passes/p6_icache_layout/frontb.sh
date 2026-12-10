#!/bin/bash
# frontb.sh BENCH SIZE EXE OUT [plugin args] : rvfront over every command of the workload (sequential, run dir private/rd/<B>_<SIZE>),
# parts OUT.<i>, merged counters OUT, merged OUT.prof (if prof=1). [model]
set -u
D=/scratch/trazzaque/SLICE/boom-research/p6-icache-layout; Q=/scratch/trazzaque/SLICE/boom-research/p3-rtl-spec-sampling/qemu/qemu-9.2.4/build/qemu-riscv64
B=$1; S=$2; E=$(readlink -f $3); O=$(readlink -f $(dirname $4))/$(basename $4); shift 4
EX=""; for a in "$@"; do EX="$EX,$a"; done
RD=$D/private/rd/${B%%.*}_$S; I=/home/eecs/trazzaque/spec2017-research/install/benchspec/CPU/$B/data
if [ ! -f $RD/.ok ]; then mkdir -p $RD; [ -d $I/all/input ] && cp -r $I/all/input/. $RD/; cp -r $I/$S/input/. $RD/; touch $RD/.ok; fi
[ -s $O ] && exit 0
i=0; parts=""
while IFS='|' read -r args stdin; do
  i=$((i+1)); W=$RD/w$$_$i; mkdir -p $W; cp -rs $RD/. $W/ 2>/dev/null; rm -f $W/.ok
  ( cd $W && if [ -n "$stdin" ]; then nice -n 15 $Q -plugin $D/code/qemu-front/librvfront.so,out=$O.$i$EX $E $args < $stdin > $O.$i.stdout 2> $O.$i.stderr
    else nice -n 15 $Q -plugin $D/code/qemu-front/librvfront.so,out=$O.$i$EX $E $args > $O.$i.stdout 2> $O.$i.stderr; fi; echo "rc=$?" > $O.$i.rc )
  for s in $W/*.s; do [ -f "$s" ] && [ ! -L "$s" ] && mv "$s" $O.$i.s; done; rm -rf $W; parts="$parts $O.$i"
done < <($D/code/benchcmd.sh $B $S)
python3 - $O $parts <<'PY'
import sys, re, collections
o, parts = sys.argv[1], sys.argv[2:]; c = collections.Counter()
for p in parts:
    for k, v in re.findall(r'(\w+) (\d+)(?=\s)', open(p).read() + ' '): c[k] += int(v)
open(o + '.tmp', 'w').write(' '.join('%s %d' % kv for kv in c.items()) + '\n')
import os; os.replace(o + '.tmp', o)
PY
for p in $parts; do [ -f $p.prof ] && cat $p.prof; done > $O.prof.tmp; [ -s $O.prof.tmp ] && mv $O.prof.tmp $O.prof || rm -f $O.prof.tmp

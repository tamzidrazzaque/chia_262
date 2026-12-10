#!/bin/bash
# validate_xal.sh EXE [EXE...]: run each xalancbmk EXE on the SPEC train input under QEMU user in a private run dir and
# compare with SPEC's reference output via specdiff. Prints "<exe> PASS|FAIL sha256=". (adapted from p5-closures). No SPEC material.
D=/scratch/trazzaque/SLICE/boom-research/p6-icache-layout
I=/home/eecs/trazzaque/spec2017-research/install; T=$I/benchspec/CPU/523.xalancbmk_r/data/train
for e in "$@"; do
  b=$(basename $e); d=$D/private/val/$b; mkdir -p $d; cp $T/input/* $d/; cp $e $d/
  ( cd $d && nice -n 15 /home/eecs/trazzaque/spec2017-research/qemu/root/usr/bin/qemu-riscv64-static ./$b -v allbooks.xml xalanc.xsl > train-allbooks.out 2> train-allbooks.err )
  env -i HOME=$HOME PATH=/usr/bin:/bin bash -c "cd $I && . ./shrc && cd $d && specperl $I/bin/harness/specdiff -m -l 10 $T/output/train-allbooks.out train-allbooks.out" > $d/cmp.txt 2>&1
  if grep -q "specdiff run completed" $d/cmp.txt && ! grep -qi "miscompare\|error" $d/cmp.txt; then r=PASS; else r=FAIL; fi
  sha=$(sha256sum $e | cut -c1-64); echo "$e $r sha256=$sha" | tee -a $D/results/validation.txt; rm -f $d/allbooks.xml $d/train-allbooks.out $d/$b
done

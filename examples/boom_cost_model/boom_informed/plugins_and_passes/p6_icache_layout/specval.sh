#!/bin/bash
# specval.sh BENCH SIZE OUT : SPEC-validate a frontb.sh run: specdiff each command's output (stdout, or the .s for gcc) against the
# SPEC reference output of that workload. Prints PASS/FAIL per command. (paths only; no SPEC material)
B=$1; S=$2; O=$3; I=/home/eecs/trazzaque/spec2017-research/install; R=$I/benchspec/CPU/$B/data/$S/output; i=0; ok=1
while IFS='|' read -r args stdin; do i=$((i+1))
  case $B in
    502.gcc_r) f=${args%%.c*}; ref=$(ls $R/$f.opts-O3_-finline-limit_50000.s 2>/dev/null || ls $R/$f*.s | head -1); got=$O.$i.s ;;
    500.perlbench_r) set -- $args; n=$(basename ${2%.pl}); [ "$1" = "-I." ] && n=$(basename ${3%.pl}); p=$(echo "$args" | awk '{for(j=3;j<=NF;j++)printf ".%s",$j}'); [ "$1" = "-I." ] && p=""; ref=$R/$n$p.out; got=$O.$i.stdout ;;
    *) ref=$(ls $R/*.out | head -1); got=$O.$i.stdout ;;
  esac
  r=$(env -i HOME=$HOME PATH=/usr/bin:/bin bash -c "cd $I && . ./shrc && specperl $I/bin/harness/specdiff -m -l 10 $ref $got" 2>&1)
  if echo "$r" | grep -q "specdiff run completed" && ! echo "$r" | grep -qi "miscompare"; then echo "$i PASS $(basename $ref)"; else echo "$i FAIL $(basename $ref)"; ok=0; fi
done < <(/scratch/trazzaque/SLICE/boom-research/p6-icache-layout/code/benchcmd.sh $B $S)
[ $ok = 1 ] && echo "ALL PASS $O" || echo "SOME FAIL $O"

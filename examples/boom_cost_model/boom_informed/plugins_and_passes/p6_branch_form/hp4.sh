#!/bin/bash
# hp4.sh BENCH: HP4 decisions (exposed-slack aware) from the interval profile, build + train validation + sampled-RTL chain
D=/scratch/trazzaque/SLICE/boom-research/p6-branch-form; b=$1; s=${b#*.}; s=${s%_r}; cd $D
python3 code/decide.py sites/$s.sites prof/$s.test2 HP4 decs/${s}_HP4.dec --feat feat/$s.feat --chain >> logs/hp4.log
python3 code/decide.py sites/$s.sites prof/$s.test2 P decs/${s}_P2chk.dec --feat feat/$s.feat --chain >> logs/hp4.log
echo "$s HP4 vs P non-chain decision diff: $(diff <(grep -v ' C$' decs/${s}_HP4.dec | sort) <(grep -v ' C$' decs/${s}_P.dec | sort) | grep -c '^[<>]')" >> logs/hp4.log
code/spec_cfg.sh u_${s}_HP4 "-fplugin=$D/code/bform/bform.so -fplugin-arg-bform-mode=use -fplugin-arg-bform-verbose=1 -fplugin-arg-bform-dec=$D/decs/${s}_HP4.dec" && code/spec_build.sh u_${s}_HP4 $b && code/rtlprep.sh $b HP4

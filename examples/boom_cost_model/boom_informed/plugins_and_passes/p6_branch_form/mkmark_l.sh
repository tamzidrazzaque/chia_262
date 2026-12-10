#!/bin/bash
# lop0 variant of exchange2: disc-marked build, list features, map, test-input profile -> decisions lex2_{H,P,Pc,HP,ALL}
D=/scratch/trazzaque/SLICE/boom-research/p6-branch-form; b=548.exchange2_r; LOP="--param=logical-op-non-short-circuit=0"; cd $D
rm -f sites/lex2.sites* feat/lex2.feat*
code/spec_cfg.sh mk_lex2 "$LOP -fplugin=$D/code/bform/bform.so -fplugin-arg-bform-mode=disc -fplugin-arg-bform-out=$D/sites/lex2.sites" && code/spec_build.sh mk_lex2 $b
code/spec_cfg.sh ls_lex2 "$LOP -fplugin=$D/code/bform/bform.so -fplugin-arg-bform-mode=list -fplugin-arg-bform-out=$D/feat/lex2.feat" && code/spec_build.sh ls_lex2 $b
cd /home/eecs/trazzaque/spec2017-research/install && . ./shrc >/dev/null; runcpu --config=$D/spec/configs/mk_lex2.cfg --output_root=$D/spec/out-mk_lex2 --size=test --action=setup --nobuild $b > /dev/null 2>&1; cd $D
rd=$(ls -d spec/out-mk_lex2/benchspec/CPU/$b/run/run_base_test_mk_lex2.0000); exe=$(ls $D/$rd/exchange2_r_base.mk_lex2)
python3 code/pcmap.py $exe sites/lex2.sites prof/lex2.map
MAP=$D/prof/lex2.map code/prof.sh $exe $D/$rd $D/prof/lex2.test 0 0
for p in H P Pc HP ALL; do python3 code/decide.py sites/lex2.sites prof/lex2.test $p decs/lex2_$p.dec --feat feat/lex2.feat --chain; done

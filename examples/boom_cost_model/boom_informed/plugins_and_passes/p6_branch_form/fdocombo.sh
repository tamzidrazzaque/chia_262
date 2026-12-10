#!/bin/bash
# fdocombo.sh BENCH: FDO (test-trained gcda from mkfdo.sh) + bform: marked build, feature list, test profile, HP decisions, use build
# + SPEC train validation. gcda files are copied with the build-dir path in their mangled names rewritten for each new label.
D=/scratch/trazzaque/SLICE/boom-research/p6-branch-form; b=$1; s=${b#*.}; s=${s%_r}; cd $D
cpg () { L=$1; mkdir -p fdo/$L; for f in fdo/$s/*.gcda; do n=$(basename "$f" | sed "s/u_${s}_x_fdo/$L/g"); cp "$f" "fdo/$L/$n"; done; }
FU () { echo "-fprofile-use=$D/fdo/$1 -fprofile-partial-training -Wno-missing-profile"; }
rm -f sites/f$s.sites* feat/f$s.feat*
cpg fm_$s; code/spec_cfg.sh fm_$s "$(FU fm_$s) -fplugin=$D/code/bform/bform.so -fplugin-arg-bform-mode=disc -fplugin-arg-bform-out=$D/sites/f$s.sites" && code/spec_build.sh fm_$s $b
cpg fl_$s; code/spec_cfg.sh fl_$s "$(FU fl_$s) -fplugin=$D/code/bform/bform.so -fplugin-arg-bform-mode=list -fplugin-arg-bform-out=$D/feat/f$s.feat" && code/spec_build.sh fl_$s $b
T=/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-
echo "$(date) fdocombo $s: fm .text $(${T}objcopy -O binary -j .text spec/out-fm_$s/benchspec/CPU/$b/exe/* /dev/stdout | md5sum | cut -c1-8) x_fdo .text $(${T}objcopy -O binary -j .text spec/out-u_${s}_x_fdo/benchspec/CPU/$b/exe/* /dev/stdout | md5sum | cut -c1-8)" >> logs/build_status.txt
cd /home/eecs/trazzaque/spec2017-research/install && . ./shrc >/dev/null; runcpu --config=$D/spec/configs/fm_$s.cfg --output_root=$D/spec/out-fm_$s --size=test --action=setup --nobuild $b > /dev/null 2>&1; cd $D
rd=$(ls -d $D/spec/out-fm_$s/benchspec/CPU/$b/run/run_base_test_fm_$s.0000); exe=$(ls $rd/*_base.fm_$s)
python3 code/pcmap.py $exe sites/f$s.sites prof/f$s.map
case $s in deepsjeng) A=test.txt;; leela) A=test.sgf;; exchange2) A=0;; mcf) A=inp.in;; esac
MAP=$D/prof/f$s.map code/prof.sh $exe $rd $D/prof/f$s.test 0 $A
python3 code/decide.py sites/f$s.sites prof/f$s.test HP decs/${s}_FHP.dec --feat feat/f$s.feat --chain
cpg u_${s}_FHP; code/spec_cfg.sh u_${s}_FHP "$(FU u_${s}_FHP) -fplugin=$D/code/bform/bform.so -fplugin-arg-bform-mode=use -fplugin-arg-bform-verbose=1 -fplugin-arg-bform-dec=$D/decs/${s}_FHP.dec" && code/spec_build.sh u_${s}_FHP $b && code/spec_val.sh u_${s}_FHP $b train

#!/bin/bash
# mkfdo.sh BENCH: GCC FDO (program-only existing mechanism): -fprofile-generate, train on the TEST input under QEMU, -fprofile-use
# (measured later on TRAIN: no leak). Same label/build dir for both passes so gcda object paths match.
D=/scratch/trazzaque/SLICE/boom-research/p6-branch-form; b=$1; s=${b#*.}; s=${s%_r}; L=u_${s}_x_fdo; P=$D/fdo/$s
rm -rf $P $D/spec/out-$L; mkdir -p $P
$D/code/spec_cfg.sh $L "-fprofile-generate=$P -fprofile-update=single" && $D/code/spec_build.sh $L $b || exit 1
cd /home/eecs/trazzaque/spec2017-research/install && . ./shrc >/dev/null
runcpu --config=$D/spec/configs/$L.cfg --output_root=$D/spec/out-$L --size=test --action=setup --nobuild $b > /dev/null 2>&1
rd=$(ls -d $D/spec/out-$L/benchspec/CPU/$b/run/run_base_test_$L.0000); cd $rd
grep -v "^#\|^-C\|^-N" speccmds.cmd | grep "^-o" | sed 's/^-o [^ ]* -e [^ ]* //; s#/home/eecs/trazzaque/spec2017-research/qemu/root/usr/bin/qemu-riscv64-static#/scratch/trazzaque/SLICE/boom-research/p3-rtl-spec-sampling/qemu/qemu-9.2.4/build/qemu-riscv64#' > $D/fdo/$s.cmds
while read -r c; do eval "nice -n 15 $c" > /dev/null 2>&1; done < $D/fdo/$s.cmds
echo "$(date) $L gcda files: $(find $P -name '*.gcda' | wc -l)" >> $D/logs/build_status.txt
rm -rf $D/spec/out-$L/benchspec/CPU/$b/build
$D/code/spec_cfg.sh $L "-fprofile-use=$P -fprofile-partial-training -Wno-missing-profile" && $D/code/spec_build.sh $L $b
grep -h -c "coverage-mismatch\|out of date" $D/spec/out-$L/benchspec/CPU/$b/build/*/make.err 2>/dev/null | head -1 >> $D/logs/build_status.txt

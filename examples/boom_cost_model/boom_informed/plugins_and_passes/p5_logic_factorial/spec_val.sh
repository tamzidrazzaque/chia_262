#!/bin/bash
# spec_val.sh LABEL "BENCHES" [size=train]: runcpu run under QEMU-user (submit) -> SPEC validation + run dirs [qemu-functional]
D=/scratch/trazzaque/SLICE/boom-research/p5-logic-factorial; L=$1; B=$2; S=${3:-train}
cd /home/eecs/trazzaque/spec2017-research/install && . ./shrc >/dev/null
nice -n 15 runcpu --config=$D/spec/configs/$L.cfg --output_root=$D/spec/out-$L --size=$S --iterations=1 --noreportable --action=run $B > $D/logs/val_${L}_$S.log 2>&1
echo "$(date) $L val $S rc=$? :: $B :: $(grep -E 'Success|Error|FAIL|miscompare' $D/logs/val_${L}_$S.log | tr '\n' ' ' | cut -c1-300)" >> $D/logs/build_status.txt

#!/bin/bash
# spec_build.sh LABEL "BENCHES" : runcpu build (private output_root spec/out-LABEL)
D=/scratch/trazzaque/SLICE/boom-research/p5-logic-factorial; L=$1; B=$2
cd /home/eecs/trazzaque/spec2017-research/install && . ./shrc >/dev/null
nice -n 15 runcpu --config=$D/spec/configs/$L.cfg --output_root=$D/spec/out-$L --size=test --action=build $B > $D/logs/build_$L.log 2>&1
echo "$(date) $L build rc=$? :: $B" >> $D/logs/build_status.txt

#!/bin/bash
# spec_setup.sh LABEL SIZES BENCH...  : private build + run-dir setup for one config.
# SIZES e.g. "train" or "train,ref". Output root: $P/private/spec-out/LABEL. One log per call.
P=/scratch/trazzaque/SLICE/boom-research/p4-fpga-spec
L=$1; S=$2; shift 2; B="$*"
mkdir -p $P/logs/spec
cd /home/eecs/trazzaque/spec2017-research/install  # clean env: preenv copies the environment into speccmds.cmd
tag=$(echo "$B" | tr ' ' '_' | cut -c1-60)
log=$P/logs/spec/setup_${L}_${S/,/+}_$tag.log
echo "$(date +%F' '%T) start $L $S $B" >> $P/logs/spec/status.txt
env -i HOME=$HOME PATH=/usr/bin:/bin bash -c ". ./shrc && exec nice -n 10 runcpu --config=$P/private/cfg/$L.cfg --define build_ncpus=${NCPU:-4} --output_root=$P/private/spec-out/$L \
   --size=$S --action=setup --noreportable $B" > $log 2>&1
rc=$?
echo "$(date +%F' '%T) done $L $S rc=$rc errors: $(grep -E 'Error|FAILED' $log | head -5 | tr '\n' ' ')" >> $P/logs/spec/status.txt

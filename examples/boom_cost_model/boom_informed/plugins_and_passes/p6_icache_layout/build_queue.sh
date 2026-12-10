#!/bin/bash
# build_queue.sh "CFG:BENCH" ... : sequential runcpu builds (1 job, nice 15) into private/spec-out/<cfg>; skips if exe exists;
# refuses to start a build when /scratch has < 40 GB free. Paths only, no SPEC material.
D=/scratch/trazzaque/SLICE/boom-research/p6-icache-layout; I=/home/eecs/trazzaque/spec2017-research/install
for cb in "$@"; do
  c=${cb%%:*}; b=${cb#*:}
  free=$(df --output=avail -BG /scratch | tail -1 | tr -dc 0-9)
  if [ "$free" -lt 40 ]; then echo "$(date) STOP: /scratch free ${free}G < 40G"; exit 1; fi
  if ls $D/private/spec-out/$c/benchspec/CPU/$b/exe/* >/dev/null 2>&1; then echo "$(date) skip $c $b (exe exists)"; continue; fi
  echo "$(date) build $c $b"
  env -i HOME=$HOME PATH=/usr/bin:/bin bash -c "cd $I && . ./shrc && nice -n 15 runcpu --config=$D/private/cfg/$c.cfg --define build_ncpus=1 --output_root=$D/private/spec-out/$c --size=test --action=build $b" > $D/logs/build_${c}_${b}.log 2>&1
  echo "$(date) done $c $b rc=$? $(tail -3 $D/logs/build_${c}_${b}.log | head -1)"
done

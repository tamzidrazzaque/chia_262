#!/bin/bash
# eval_table.sh : one line per (label, benchmark) from divprof outputs (private paths)
P=/scratch/trazzaque/SLICE/boom-research/p3-divider-in-gcc
for lab in ${LABELS:-base_O2 divfast_O2 divstatic_O2 fdo_O2 fdodf_O2 fdovp_O2 fdostatic_O2 lto_O2 tuneA_O2 tuneC_O2}; do
  for e in $P/work/spec/out-$lab/benchspec/CPU/*/exe/*; do
    case $e in *imagevalidate*|*ldecod*) continue;; esac
    ls $P/work/divprof/$lab/$(basename $e).* >/dev/null 2>&1 || continue
    python3 $P/code/qemu-divprof/dp_agg.py $P/work/divprof/$lab $e | head -1
  done
done

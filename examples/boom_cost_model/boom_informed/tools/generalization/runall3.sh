#!/bin/bash
# priority-1 layout-pair validation, immediately (ref first, then train)
H=/scratch/trazzaque/SLICE/boom-research/p8-generalization
for l in "$@"; do ( $H/code/qrun.sh $l ref; $H/code/qrun.sh $l train ) & done; wait

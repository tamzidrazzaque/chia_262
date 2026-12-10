#!/bin/bash
# sim.sh <elf> <log> [maxcycles] : skip if log already complete, else runsim (for use inside the command queue)
[ -f "$2" ] && grep -q "LK-END\|RVS-END" "$2" && exit 0
mkdir -p $(dirname $2); exec /scratch/trazzaque/SLICE/boom-research/p5-logic-factorial/code/runsim.sh "$@"

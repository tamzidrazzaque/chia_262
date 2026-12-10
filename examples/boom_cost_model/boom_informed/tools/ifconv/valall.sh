#!/bin/bash
D=/scratch/trazzaque/SLICE/boom-research/p10-ifconv; B=/tmp/claude-200366/-scratch-trazzaque/17a131c5-be9f-4f54-82d1-89cdef5a3d36/scratchpad/p10-bulk/ifconv
export EX2_BULK=$B
for v in "$@"; do [ -x $B/builds/$v/s0/exchange2 ] && nice -n 15 python3 $D/code/ex2tool.py validate $B/builds/$v/s0/exchange2 --input train >> $D/logs/val_$v.json 2>&1; done

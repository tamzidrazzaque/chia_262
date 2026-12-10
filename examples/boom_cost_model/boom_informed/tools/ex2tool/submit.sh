#!/bin/bash
# submit.sh LABEL IDS : queue validation+icount (build queue), RTL prep (build queue) and sims (sim queue) for builds/LABEL/s0/exchange2
D=/scratch/trazzaque/SLICE/boom-research/p8-bench/exchange2_r; L=$1; IDS=$2; E=$D/builds/$L/s0/exchange2
$D/code/qpush.sh bq "python3 code/ex2tool.py validate $E --input train >> logs/val_$L.txt 2>&1" "MODE=prep code/rtljob.sh $L $E $IDS >> logs/rtl_$L.txt 2>&1" "code/qpush.sh sq 'MODE=sim code/rtljob.sh $L $E $IDS >> logs/rtl_$L.txt 2>&1'"

#!/bin/bash
# leela with LTO (U1 compiler + -flto): evidence is sampled-only (stockLTO 0.897) -> separate optional request, not part of U2
P=/scratch/trazzaque/SLICE/boom-research/p9-union
while ! grep -q "done p9U2lto " $P/logs/build_status.txt; do sleep 60; done
NCPU=3 $P/code/build_u.sh p9U2ltoL $P/private/bin_Fru "-flto=2" 541.leela_r

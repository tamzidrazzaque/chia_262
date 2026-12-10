#!/bin/bash
# waits for the U1 build to finish, then builds mcf with LTO (U1 compiler + -flto) = U2 component 9
P=/scratch/trazzaque/SLICE/boom-research/p9-union
while ! grep -q "done p9U1 " $P/logs/build_status.txt; do sleep 60; done
NCPU=3 $P/code/build_u.sh p9U2lto $P/private/bin_Fru "-flto=2" 505.mcf_r

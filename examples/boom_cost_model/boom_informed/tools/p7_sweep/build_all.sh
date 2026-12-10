#!/bin/bash
# build_all.sh : wave-1 builds in priority order, one at a time (flock), each step marked done in state/build/.
# Idempotent: a finished step is skipped; an interrupted step is simply re-run (runcpu reuses finished exes).
# After every step: harvest.py copies the exes to private/exe/LABEL/BENCH and records sha256.
P=/scratch/trazzaque/SLICE/boom-research/p7-sweep
exec 9> $P/state/build.lock
flock -n 9 || exit 0
INT="500.perlbench_r 502.gcc_r 505.mcf_r 520.omnetpp_r 523.xalancbmk_r 525.x264_r 531.deepsjeng_r 541.leela_r 548.exchange2_r 557.xz_r"
FP="503.bwaves_r 507.cactuBSSN_r 508.namd_r 510.parest_r 511.povray_r 519.lbm_r 521.wrf_r 526.blender_r 527.cam4_r 538.imagick_r 544.nab_r 549.fotonik3d_r 554.roms_r"
mkdir -p $P/state/build
ran=
step() {  # step LABEL ACTION BENCHES
  local L=$1 A=$2; shift 2
  [ -e $P/state/build/$L.done ] && return 0
  ran=1
  NCPU=${NCPU:-4} $P/code/spec_build.sh $L $A train "$@"
  echo "$(date '+%F %T') rc=$?" > $P/state/build/$L.done
  python3 $P/code/harvest.py $L >> $P/logs/harvest.log 2>&1
}
step p7stock setup $FP $INT
step p7F    build $FP $INT
step p7A    build $FP
step p7Slc  build $FP $INT
step p7Fru  build $FP
step p7lto  build $FP $INT
# p7fdo: built by code/fdo_chain.sh (manual FDO; SPEC refuses FDO in base and train_with=test)
# wave-2 / extra build steps dropped in configs/active/*.build (one "LABEL ACTION BENCH..." line each)
for f in $P/configs/active/*.build; do
  [ -e "$f" ] || continue
  read -r L A B < "$f"; step $L $A $B
done
[ -n "$ran" ] && echo "$(date '+%F %T') build_all finished" >> $P/logs/build_status.txt
# manual FDO chain runs after the wave-1 builds, under the same build lock (fd 9 is reopened there)
exec $P/code/fdo_chain.sh >> $P/logs/fdo_chain.out 2>&1

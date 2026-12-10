#!/bin/bash
# fdo_chain.sh : manual stock+FDO (SPEC refuses FDO in base tuning and refuses train_with=test).
#  1 p7fdo1 = p7stock + -fprofile-generate=private/fdoprof/gen -fprofile-update=single (instrumented, all 23)
#  2 p7stock TEST run dirs (runcpu setup --size test; exes unchanged)
#  3 code/fdo_train.py: TEST input under qemu-user -> gcda, renamed for pass 2 (profile from TEST, measured on TRAIN)
#  4 p7fdo = p7stock + -fprofile-use=private/fdoprof/use -fprofile-correction -Wno-missing-profile (all 23)
# Shares the build flock with build_all.sh (one runcpu at a time). Each step has a marker; idempotent.
P=/scratch/trazzaque/SLICE/boom-research/p7-sweep
exec 9> $P/state/build.lock; flock -n 9 || exit 0
[ -e $P/state/build/p7fdo.done ] && exit 0
[ -e $P/state/build/p7Fru.done ] || exit 0        # after the wave-1 builds of higher priority
ALL="503.bwaves_r 507.cactuBSSN_r 508.namd_r 510.parest_r 511.povray_r 519.lbm_r 521.wrf_r 526.blender_r 527.cam4_r 538.imagick_r 544.nab_r 549.fotonik3d_r 554.roms_r 500.perlbench_r 502.gcc_r 505.mcf_r 520.omnetpp_r 523.xalancbmk_r 525.x264_r 531.deepsjeng_r 541.leela_r 548.exchange2_r 557.xz_r"
T=/home/eecs/trazzaque/spec2017-research/toolchain/bin
export CFGDIR=$P/private/cfg
if [ ! -e $P/state/build/p7fdo1.done ]; then
  mkdir -p $P/private/fdoprof/gen
  $P/code/gen_cfg.sh p7fdo1 $T "-fprofile-generate=$P/private/fdoprof/gen -fprofile-update=single" > /dev/null
  NCPU=${NCPU:-4} $P/code/spec_build.sh p7fdo1 build train $ALL
  echo "$(date '+%F %T') rc=$?" > $P/state/build/p7fdo1.done
  python3 $P/code/harvest.py p7fdo1 >> $P/logs/harvest.log 2>&1
fi
if [ ! -e $P/state/build/p7stock_test.done ]; then
  NCPU=${NCPU:-4} $P/code/spec_build.sh p7stock setup test $ALL
  echo "$(date '+%F %T') rc=$?" > $P/state/build/p7stock_test.done
fi
if [ ! -e $P/state/build/fdo_train.done ]; then
  nice -n 15 python3 $P/code/fdo_train.py >> $P/logs/fdo_train.log 2>&1
  echo "$(date '+%F %T') rc=$?" > $P/state/build/fdo_train.done
fi
[ -e $P/private/cfg/p7fdo.cfg ] || $P/code/gen_cfg.sh p7fdo $T "-fprofile-use=$P/private/fdoprof/use -fprofile-correction -Wno-missing-profile" > /dev/null
NCPU=${NCPU:-4} $P/code/spec_build.sh p7fdo build train $ALL
echo "$(date '+%F %T') rc=$?" > $P/state/build/p7fdo.done
python3 $P/code/harvest.py p7fdo >> $P/logs/harvest.log 2>&1

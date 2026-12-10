#!/bin/bash
# build_u.sh LABEL BIN_DIR "EXTRA_OPT" BENCH... : private runcpu build (train size, build only) into bulk output root.
# clean env; nice 15; NCPU make jobs (default 3). Idempotent (runcpu skips built exes).
P=/scratch/trazzaque/SLICE/boom-research/p9-union
L=$1; BIN=$2; EXTRA=$3; shift 3; B="$*"
N=${NCPU:-3}
CFGDIR=$P/private/cfg bash $P/code/gen_cfg.sh $L $BIN "$EXTRA" plain > /dev/null
mkdir -p $P/logs/spec
cd /home/eecs/trazzaque/spec2017-research/install
echo "$(date '+%F %T') start $L $B" >> $P/logs/build_status.txt
env -i HOME=$HOME PATH=/usr/bin:/bin bash -c ". ./shrc && exec nice -n 15 runcpu --config=$P/private/cfg/$L.cfg --define build_ncpus=$N --output_root=$P/work/bulk/spec-out/$L --size=train --action=build --noreportable $B" > $P/logs/spec/build_$L.log 2>&1
rc=$?
echo "$(date '+%F %T') done $L rc=$rc | $(grep -E '^Build (successes|errors)' $P/logs/spec/build_$L.log | tr '\n' ' ')" >> $P/logs/build_status.txt
exit $rc

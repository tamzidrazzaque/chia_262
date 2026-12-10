#!/bin/bash
# spec_build.sh LABEL ACTION SIZE BENCH... : private runcpu build (ACTION=build) or build+run-dir setup (ACTION=setup).
# Clean environment (preenv otherwise writes the whole shell env, incl. tokens/email, into speccmds.cmd).
# nice -n 15, NCPU (default 4, never > 6) make jobs. Output root: private/spec-out/LABEL. Appends to logs/build_status.txt.
# Idempotent: runcpu skips benchmarks whose exe is already built with the same options.
P=/scratch/trazzaque/SLICE/boom-research/p7-sweep
L=$1; A=$2; S=$3; shift 3; B="$*"
N=${NCPU:-4}; [ "$N" -gt 6 ] && N=6
mkdir -p $P/logs/spec
cd /home/eecs/trazzaque/spec2017-research/install
tag=$(echo "$B" | tr ' ' '_' | cut -c1-40)
log=$P/logs/spec/${A}_${L}_${S}_$tag.log
echo "$(date '+%F %T') start $L $A $S $B" >> $P/logs/build_status.txt
env -i HOME=$HOME PATH=/usr/bin:/bin bash -c ". ./shrc && exec nice -n 15 runcpu --config=$P/private/cfg/$L.cfg --define build_ncpus=$N --output_root=$P/private/spec-out/$L \
   --size=$S --action=$A --noreportable $B" > $log 2>&1
rc=$?
ok=$(grep -E '^Build successes' $log | tr '\n' ' ')
bad=$(grep -E '^Build errors|^Setup errors' $log | tr '\n' ' ')
echo "$(date '+%F %T') done $L $A $S rc=$rc | $ok | $bad" >> $P/logs/build_status.txt
exit $rc

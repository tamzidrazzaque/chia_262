#!/bin/sh
# Guest-side runner (FireMarshal br-base, BusyBox). Reads /p4/jobs.txt lines:
#   JOBID SIZE BENCH LABEL
# /p4/SIZE/BENCH/ holds the pristine SPEC run dir (inputs) + run_LABEL.sh + the LABEL exe.
# Each job: fresh copy, drop caches, time ./run_LABEL.sh (Speckle/Anish method: /usr/bin/time %e),
# CSR deltas via /p4/cyc, then tar the files the run created/changed for host-side specdiff.
OUT=/p4out
mkdir -p $OUT
echo "P4BOOT $(cat /proc/uptime)"
[ -w /proc/sys/kernel/perf_user_access ] && echo 2 > /proc/sys/kernel/perf_user_access
while read -r JOB SIZE BENCH LABEL TMO; do
  TMO=${TMO:-1800}   # guest (target) seconds; a hung job is killed and recorded rc=124/143
  case "$JOB" in ''|\#*) continue ;; esac
  [ -e $OUT/$JOB/done ] && continue
  W=/work/$JOB
  rm -rf /work; mkdir -p /work $OUT/$JOB
  cp -a /p4/$SIZE/$BENCH $W
  touch $W/.p4marker
  sleep 1
  sync; echo 3 > /proc/sys/vm/drop_caches
  echo "P4START $JOB $SIZE $BENCH $LABEL up=$(cut -d' ' -f1 /proc/uptime)"
  cd $W
  ( while sleep 120; do echo "P4ALIVE $JOB up=$(cut -d' ' -f1 /proc/uptime) new=$(find $W -newer $W/.p4marker -type f | wc -l) $(cat /proc/loadavg)"; done ) &
  AL=$!
  /usr/bin/time -o $OUT/$JOB/time.txt -f "%e %U %S" /p4/cyc $OUT/$JOB/cyc.txt timeout $TMO ./run_$LABEL.sh > $OUT/$JOB/run.out 2> $OUT/$JOB/run.err
  rc=$?
  kill $AL 2>/dev/null
  cd /
  find $W -newer $W/.p4marker -type f | sed "s#^$W/##" > $OUT/$JOB/newfiles.txt
  (cd $W && tar -cf $OUT/$JOB/outputs.tar $(cat $OUT/$JOB/newfiles.txt))
  echo "P4RESULT $JOB $SIZE $BENCH $LABEL rc=$rc time=[$(cat $OUT/$JOB/time.txt | tail -1)] cyc=[$(cat $OUT/$JOB/cyc.txt)] up=$(cut -d' ' -f1 /proc/uptime)"
  rm -rf /work
  touch $OUT/$JOB/done
  sync
done < /p4/jobs.txt
echo "P4ALLDONE"
sync

#!/bin/sh
# Guest-side runner (FireMarshal br-base, BusyBox). Derived from p4-fpga-spec code/guest/p4run.sh (validated lane).
# Reads /p7/jobs.txt lines:  JOBID SIZE BENCH LABEL TMO
# /p7/SIZE/BENCH/ holds the pristine p7stock SPEC run dir (inputs) + run_LABEL.sh + the LABEL exe(s).
# Each job: fresh copy, sha256 of the exes, drop caches, /usr/bin/time ./run_LABEL.sh (Speckle/Anish method),
# CSR deltas via /p7/cyc (whole system), busybox timeout TMO target-seconds (rc=124 on expiry),
# then tar of the files the run created/changed (host-side specdiff). Results in /p7out/JOBID/ (rdumped by the host).
OUT=/p7out
mkdir -p $OUT
echo "P7BOOT $(cat /proc/uptime) mem=$(free -m | awk '/Mem:/{print $2}')MB disk=$(df -m / | awk 'NR==2{print $4}')MBfree"
[ -w /proc/sys/kernel/perf_user_access ] && echo 2 > /proc/sys/kernel/perf_user_access
while read -r JOB SIZE BENCH LABEL TMO; do
  case "$JOB" in ''|\#*) continue ;; esac
  TMO=${TMO:-1800}
  [ -e $OUT/$JOB/done ] && continue
  W=/work/$JOB
  rm -rf /work; mkdir -p /work $OUT/$JOB
  cp -a /p7/$SIZE/$BENCH $W
  (cd $W && sha256sum *_base.$LABEL > $OUT/$JOB/sha256.txt 2>&1)
  touch $W/.p7marker
  sleep 1
  sync; echo 3 > /proc/sys/vm/drop_caches
  echo "P7START $JOB $SIZE $BENCH $LABEL tmo=$TMO up=$(cut -d' ' -f1 /proc/uptime)"
  cd $W
  ( while sleep 60; do echo "P7ALIVE $JOB up=$(cut -d' ' -f1 /proc/uptime) new=$(find $W -newer $W/.p7marker -type f | wc -l) $(cat /proc/loadavg)"; done ) &
  AL=$!
  /usr/bin/time -o $OUT/$JOB/time.txt -f "%e %U %S" /p7/cyc $OUT/$JOB/cyc.txt timeout $TMO ./run_$LABEL.sh > $OUT/$JOB/run.out 2> $OUT/$JOB/run.err
  rc=$?
  kill $AL 2>/dev/null
  cd /
  find $W -newer $W/.p7marker -type f | sed "s#^$W/##" > $OUT/$JOB/newfiles.txt
  (cd $W && tar -cf $OUT/$JOB/outputs.tar $(cat $OUT/$JOB/newfiles.txt))
  echo "P7RESULT $JOB $SIZE $BENCH $LABEL rc=$rc time=[$(tail -1 $OUT/$JOB/time.txt)] cyc=[$(cat $OUT/$JOB/cyc.txt)] sha=[$(cut -c1-12 $OUT/$JOB/sha256.txt | tr '\n' ' ')] up=$(cut -d' ' -f1 /proc/uptime) disk=$(df -m / | awk 'NR==2{print $4}')"
  rm -rf /work
  touch $OUT/$JOB/done
  sync
done < /p7/jobs.txt
echo "P7ALLDONE"
sync

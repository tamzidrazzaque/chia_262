#!/bin/bash
# tick.sh : ONE idempotent pass of the headless a3-side pipeline. Run every 10 min by cron (crontab) and by the
# tmux session p7d (redundant; a flock makes concurrent passes no-ops). Long steps run detached with their own flocks:
#   build_all.sh (builds, harvest) | relink_seeds.py (layout seeds) | ingest.py (wave-2 configs) | reuse.py + plan.py
#   | valq.sh (QEMU validations) | collect.py (pull/verify/validate finished boots, tables, backup) | feeder.sh
#   (stage/image/push the next boot) | runner health on the instance.
# Pause switches: state/STOP (whole a3 side), state/PAUSE_FEED (no new boots). Never kills anything.
P=/scratch/trazzaque/SLICE/boom-research/p7-sweep
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin   # cron PATH lacks /sbin (debugfs, resize2fs, e2fsck)
exec 8> $P/state/tick2.lock; flock -n 8 || exit 0   # (tick.lock retired: children inherited it)
cd $P; mkdir -p logs state/build
[ -e state/STOP ] && exit 0
ts() { date '+%F %T'; }
bg() { local lk=$1; shift; flock -n $P/state/$lk.lock true && setsid nohup flock -n $P/state/$lk.lock "$@" < /dev/null > /dev/null 2>&1 8>&- & }
# disk guard: /scratch footprint <= 60 GB and keep >= 25 GB free on the volume
free=$(df -BG --output=avail /scratch | tail -1 | tr -dc 0-9)
used=$(du -s -BG $P 2>/dev/null | cut -f1 | tr -dc 0-9)
echo "$(ts) scratch_free=${free}G p7_used=${used}G" > state/disk.txt
if [ "$free" -lt 25 ] || [ "$used" -gt 60 ]; then echo "$(ts) DISK GUARD free=${free}G used=${used}G: builds/feeding paused" >> logs/tick.log; DISKOK=; else DISKOK=1; fi
# 1 builds (build_all exits at once if its lock is held or every step is done)
[ -n "$DISKOK" ] && { setsid nohup env NCPU=4 $P/code/build_all.sh >> logs/build_all.out 2>&1 < /dev/null 8>&- & }
# 2 seeded relinks once both bases are built
if [ -e state/build/p7stock.done ] && [ -e state/build/p7F.done ]; then
  bg relink bash -c "for s in 1 2; do for b in p7stock p7F; do nice -n 15 python3 $P/code/relink_seeds.py \${b}_s\$s \$b \$s; done; done >> $P/logs/relink.log 2>&1"
fi
# 3 wave-2 intake
ls configs/incoming/*.json > /dev/null 2>&1 && python3 code/ingest.py >> logs/ingest.log 2>&1
# 4 plan (+ reuse index of the read-only p4 lane)
python3 code/reuse.py > /dev/null 2>&1
python3 code/plan.py > state/plan_summary.txt 2>&1
python3 code/tables.py > /dev/null 2>> logs/tables.err   # tables + exclusions + backup every pass
# 5 QEMU validations
bash code/valq.sh >> logs/valq.log 2>&1
# 6 collect finished boots (+ tables + backup)
bg collect bash -c "nice -n 15 python3 $P/code/collect.py >> $P/logs/collect.out 2>&1"
# 7 next boot
[ -n "$DISKOK" ] && bg feederw bash $P/code/feeder.sh
# 8 runner health (instance status file is refreshed by collect.py)
if grep -q '^RUNNER 0' state/instance_status.txt 2>/dev/null; then
  echo "$(ts) runner not running on instance: ensure_runner" >> logs/tick.log
  code/f2/inst2.sh 'bash ~/p7/ensure_runner.sh' >> logs/tick.log 2>&1
fi
echo "$(ts) tick ok" > state/last_tick.txt

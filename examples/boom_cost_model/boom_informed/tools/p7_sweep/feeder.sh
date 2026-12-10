#!/bin/bash
# feeder.sh : keep exactly one not-yet-started boot waiting in the instance queue (so wave-2 configs and new
# priorities enter within ~1 boot). Pushes a built-but-unpushed boot first; otherwise mkboot.py + push.sh.
# Pauses while state/PAUSE_FEED exists. Run by tick.sh under its own flock.
P=/scratch/trazzaque/SLICE/boom-research/p7-sweep
exec 9> $P/state/feeder.lock; flock -n 9 || exit 0
[ -e $P/state/PAUSE_FEED ] && exit 0
pending=$(python3 - <<'PY'
import glob, json
P = "/scratch/trazzaque/SLICE/boom-research/p7-sweep"
for f in sorted(glob.glob(f"{P}/state/boots/*.json")):
    b = json.load(open(f))
    if b["status"] in ("built", "pushed"): print(b["name"], b["status"])
PY
)
built=$(echo "$pending" | awk '$2=="built"{print $1}' | head -1)
if [ -n "$built" ]; then $P/code/push.sh $built >> $P/logs/feeder.log 2>&1; exit 0; fi
[ -n "$pending" ] && exit 0
echo "$(date '+%F %T') mkboot" >> $P/logs/feeder.log
nice -n 15 python3 $P/code/mkboot.py >> $P/logs/feeder.log 2>&1 || exit 0
n=$(ls -t $P/state/boots/*.json | head -1 | xargs basename | sed 's/.json$//')
$P/code/push.sh $n >> $P/logs/feeder.log 2>&1

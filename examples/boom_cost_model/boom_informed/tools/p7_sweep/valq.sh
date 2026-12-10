#!/bin/bash
# valq.sh : start QEMU train validations (code/qval.py) for binaries the plan marks 'waiting qemu-validation', in plan
# order, detached (setsid), one flock per binary. Slots: 2 while a build runs (builds use make -j4), else 5 (<= 6 cores).
# Called by tick.sh; idempotent (a running or finished validation is never started twice).
P=/scratch/trazzaque/SLICE/boom-research/p7-sweep
mkdir -p $P/state/vallock $P/logs/val
if flock -n $P/state/build.lock true; then SLOTS=5; else SLOTS=2; fi
running=$(pgrep -fc "^python3 $P/code/qval.py")
free=$((SLOTS - running)); [ $free -le 0 ] && exit 0
python3 - <<'PY' > $P/state/valq.todo
import json, os
P = "/scratch/trazzaque/SLICE/boom-research/p7-sweep"
p = json.load(open(f"{P}/state/plan.json"))
todo = [("p7stock", "548.exchange2_r")]   # the per-boot drift control binary is validated too
todo += [(j["label"], j["bench"]) for j in p["jobs"] if j["status"] == "waiting" and j.get("why") == "qemu-validation"]
seen = set()
for l, b in todo:
    if (l, b) in seen: continue
    seen.add((l, b))
    v = f"{P}/state/val/{l}/{b}.json"
    if l == "p7stock" and b == "548.exchange2_r" and json.load(open(v)).get("status") in ("PASS", "FAIL") if os.path.exists(v) else False: continue
    print(l, b)
PY
while read -r L B; do
  [ $free -le 0 ] && break
  pgrep -f "^python3 $P/code/qval.py $L $B\$" > /dev/null && continue
  lk=$P/state/vallock/${L}__$B.lock
  flock -n $lk true || continue
  setsid nohup flock -n $lk nice -n 15 python3 $P/code/qval.py $L $B >> $P/logs/val/${L}__$B.log 2>&1 < /dev/null 8>&- 9>&- &
  free=$((free - 1))
done < $P/state/valq.todo

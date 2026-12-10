#!/bin/bash
D=/scratch/trazzaque/SLICE/boom-research/p8-bench/exchange2_r; cd $D; date
echo "-- bq: $(tail -1 results/bq.log | cut -c1-110)"; echo "   queued: $(grep -c . results/bq.q)"
echo "-- sq: $(tail -1 results/sq.log | cut -c1-110)"; echo "   queued: $(grep -c . results/sq.q)"
echo "-- windows done:"; for j in jobs/*/rtl-hpm; do n=$(grep -l RVS-END $j/s*.log 2>/dev/null | wc -l); echo "   $(basename $(dirname $j)): $n"; done
echo "-- loop cands:"; for c in runs/L1/exchange2/cands/*; do echo "   $(basename $c) $(python3 -c "import json;d=json.load(open('$c/state.json'));print(d.get('state'),d.get('waiting',''))" 2>/dev/null) $(python3 -c "import json;print(json.load(open('$c/decision.json')).get('ratio'))" 2>/dev/null)"; done

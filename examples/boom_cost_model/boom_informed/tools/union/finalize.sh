#!/bin/bash
# finalize.sh : detached post-processing; re-runnable. Waits (<= 8 h) for validations, regenerates fpga_requests.json, appends tables to results/.
P=/scratch/trazzaque/SLICE/boom-research/p9-union; cd $P
for i in $(seq 1 2880); do
  t=0; for l in p9U2:10 p9U2sh:8 p9U2gfs:8 p7stock_s1:4 p7stock_s2:4 p9U1s1:9 p9U1s2:9; do n=$(ls state/val/${l%%:*} 2>/dev/null | wc -l); [ $n -lt ${l##*:} ] && t=1; done
  python3 -B code/mkreq.py > logs/mkreq.out 2>&1
  [ $t = 0 ] && break; sleep 10
done
python3 -B code/ratios.py > results/ratios_$(date +%m%d_%H%M).txt 2>&1
( cd jobs && python3 -B ../code/pcmp.py /scratch/trazzaque/SLICE/boom-research/p8-bench/exchange2_r/jobs/refs/ex2s_ref.json:rtl-hpm U2ex2.json:rtl-hpm --from 200000 > ../results/pcmp_U2ex2_$(date +%m%d_%H%M).txt 2>&1 )
echo "$(date '+%F %T') finalize done t=$t" >> logs/finalize.log

#!/bin/bash
# Headless: regenerate poster tables/figures/numbers after new FPGA rows land (run from cron). One instance at a time.
exec 9> /scratch/trazzaque/SLICE/boom-research/p8-poster/.refresh.lock; flock -n 9 || exit 0
cd /scratch/trazzaque/SLICE/boom-research/p8-poster/code || exit 0
T=/scratch/trazzaque/SLICE/boom-research/p4-fpga-spec/results/fpga_results.tsv
M=/scratch/trazzaque/SLICE/boom-research/p8-poster/.last_rows
n=$(wc -l < $T); [ "$n" = "$(cat $M 2>/dev/null)" ] && exit 0
PATH=/usr/local/bin:/usr/bin:/bin bash make_all.sh >> ../refresh.log 2>&1 && echo "$n" > $M && echo "$(date -u +%FT%TZ) refreshed rows=$n" >> ../refresh.log

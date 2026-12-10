#!/bin/bash
# status.sh : request-file mtimes + current boot progress on my instance
ls -la --time-style=+%m%d-%H%M /scratch/trazzaque/SLICE/boom-research/p[568]-*/fpga_requests.json p8-bench/*/fpga_requests.json | awk '{print $6,$7}' | sed 's#/scratch/trazzaque/SLICE/boom-research/##'
$(dirname $0)/inst.sh 'tail -1 ~/results/queue.log; grep -a P4R ~/sim/uartlog | tail -1; grep -a P4 ~/sim/uartlog | tail -1'

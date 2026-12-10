#!/usr/bin/env bash
# run_rtl.sh ELF OUTPREFIX [MAXCYCLES] [extra plusargs...]: run one restore ELF on the Verilator MegaBoomV3 sim
# (or on spike for functional checks when RVS_SPIKE=/path/to/spike is set).
# Global concurrency: at most $(cat $RVS_SLOTFILE) (default 4) simulator runs hold a slot lock at a time.
set -u
ELF=$1; OUT=$2; MAXC=${3:-400000000}; shift 3 || shift $#
SIM=${RVS_SIM:-/scratch/trazzaque/megaboom-hw/verilator/simulator-chipyard.harness-MegaBoomV3Config}
export LD_LIBRARY_PATH=${RVS_SIM_LIB:-/scratch/trazzaque/megaboom-hw/verilator/lib}
LOCKDIR=${RVS_LOCKDIR:-$(dirname "$0")/../locks}
SLOTFILE=${RVS_SLOTFILE:-$LOCKDIR/nslots}
mkdir -p "$LOCKDIR"
run() {
  t0=$(date +%s.%N)
  if [ -n "${RVS_SPIKE:-}" ]; then
    nice -n 15 $RVS_SPIKE --isa=rv64gc -m0x80000000:0x10000000 $ELF > $OUT.log 2> $OUT.err
  else
    nice -n 15 $SIM +permissive +max-cycles=$MAXC "$@" +loadmem=$ELF +permissive-off $ELF > $OUT.log 2> $OUT.err
  fi
  rc=$?
  t1=$(date +%s.%N)
  echo "rc=$rc wall_s=$(echo "$t1 - $t0" | bc) elf=$ELF args=$*" > $OUT.info
}
if [ -n "${RVS_SPIKE:-}" ]; then run "$@"; exit 0; fi
# FIFO fairness: queue a ticket; only the oldest live ticket may try to take a free slot
Q="$LOCKDIR/queue"; mkdir -p "$Q"
TICKET="$Q/${RVS_PRIO:-5}.$(date +%s%N).$$"
: > "$TICKET"
trap 'rm -f "$TICKET"' EXIT
while true; do
  for t in $(ls "$Q" 2>/dev/null | sort); do
    pid=${t##*.}; kill -0 "$pid" 2>/dev/null && break || rm -f "$Q/$t"
  done
  if [ "$Q/$t" = "$TICKET" ]; then
    n=$(cat "$SLOTFILE" 2>/dev/null || echo 4)
    for ((i = 0; i < n; i++)); do
      exec 9>"$LOCKDIR/slot$i"
      if flock -n 9; then rm -f "$TICKET"; run "$@"; exit 0; fi
      exec 9>&-
    done
  fi
  sleep 5
done

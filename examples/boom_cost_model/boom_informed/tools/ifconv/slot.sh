#!/bin/bash
# slot.sh PREFIX N cmd...: run cmd while holding any one of N lock slots (PREFIX.1..N); wait (poll) until one is free.
P=$1; N=$2; shift 2
while true; do
  for i in $(seq 1 $N); do
    flock -n -E 99 $P.$i "$@"; rc=$?
    [ $rc -ne 99 ] && exit $rc
  done
  sleep $((20 + RANDOM % 20))
done

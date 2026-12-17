#!/bin/sh
set -eu
ROOT=/root/saturn-generic-c
RESULT="$ROOT/result"
test ! -e "$RESULT"
mkdir -p "$RESULT/variants" "$ROOT/work"
printf '%s\n' '{"workload_id": "arithmetic-autovec-boundary-cycle-v1"}' > "$RESULT/identity.json"
cat /proc/cpuinfo > "$RESULT/cpuinfo.txt"
uname -a > "$RESULT/uname.txt"
sha256sum "$ROOT/rvv-probe" > "$RESULT/probe.sha256"
"$ROOT/rvv-probe" > "$RESULT/probe.txt" 2>&1
failures=0
mkdir -p /root/saturn-generic-c/work/parent
cp /root/saturn-generic-c/bundle/programs/parent /root/saturn-generic-c/work/parent/program
chmod 500 /root/saturn-generic-c/work/parent/program
printf '%s  %s\n' 2a4a753cd971e8863aa5c8d053ec1e9fb73f01772e741c079c90db2c92399cff /root/saturn-generic-c/work/parent/program | sha256sum -c - >/dev/null
set +e
(cd /root/saturn-generic-c/work/parent && ./program) > /root/saturn-generic-c/result/variants/parent.stdout 2> /root/saturn-generic-c/result/variants/parent.stderr
status=$?
set -e
printf '%s\n' "$status" > /root/saturn-generic-c/result/variants/parent.status
sha256sum /root/saturn-generic-c/work/parent/program > /root/saturn-generic-c/result/variants/parent.elf.sha256
if [ "$status" -ne 0 ]; then failures=1; fi
mkdir -p /root/saturn-generic-c/work/candidate
cp /root/saturn-generic-c/bundle/programs/candidate /root/saturn-generic-c/work/candidate/program
chmod 500 /root/saturn-generic-c/work/candidate/program
printf '%s  %s\n' 81e06bb80ca46ee32e6f4fd80becafc222687244a4a2b90ed040efefa111a600 /root/saturn-generic-c/work/candidate/program | sha256sum -c - >/dev/null
set +e
(cd /root/saturn-generic-c/work/candidate && ./program) > /root/saturn-generic-c/result/variants/candidate.stdout 2> /root/saturn-generic-c/result/variants/candidate.stderr
status=$?
set -e
printf '%s\n' "$status" > /root/saturn-generic-c/result/variants/candidate.status
sha256sum /root/saturn-generic-c/work/candidate/program > /root/saturn-generic-c/result/variants/candidate.elf.sha256
if [ "$status" -ne 0 ]; then failures=1; fi
printf "%s\n" "$failures" > "$RESULT/job.status"
printf "%s\n" "$failures" > "$RESULT/collection.status"
printf "SATURN_GENERIC_C_COLLECTION=%s\n" "$failures"
sync

#!/bin/bash
# gate_wrap.sh (installed as riscv64-unknown-linux-gnu-{gcc,g++,gfortran} in private/bin_gate): TU-level pattern gate.
# For every compile (-c ... -o X): compile with the U1 compiler (megaboom-ru). Then compile again with lop0 + boom_condinc (ci2, verbose);
# keep the second object only if the plugin converted >= 1 site in this TU, otherwise keep the U1 object byte-for-byte.
# Link / non-compile invocations pass through to U1. Decisions are appended to $GATE_LOG (tu, converted).
P=/scratch/trazzaque/SLICE/boom-research/p9-union
tool=$(basename "$0"); BASE=$P/private/bin_Fru/$tool
PLUG=$P/private/plug/boom_condinc.so
LOG=${GATE_LOG:-$P/logs/gate_decisions.tsv}
c=0; out=""; args=("$@")
for ((i=0;i<${#args[@]};i++)); do
  a=${args[i]}
  [ "$a" = "-c" ] && c=1
  [ "$a" = "-o" ] && out=${args[i+1]}
done
if [ $c = 0 ] || [ -z "$out" ]; then exec $BASE "$@"; fi
$BASE "$@" || exit $?
cp -p "$out" "$out.p9plain"
err=$($BASE "$@" --param=logical-op-non-short-circuit=0 -fplugin=$PLUG -fplugin-arg-boom_condinc-verbose=1 2>&1 >/dev/null)
rc=$?
n=$(printf '%s\n' "$err" | sed -n 's/^boom_condinc: converted=\([0-9]*\).*/\1/p' | tail -1)
printf '%s\n' "$err" | grep -v '^boom_condinc' >&2
if [ $rc != 0 ]; then mv "$out.p9plain" "$out"; echo "gate: lop0 compile failed rc=$rc, kept U1 object for $out" >&2; n=fail; fi
if [ "${n:-0}" = 0 ] || [ "$n" = fail ]; then [ -f "$out.p9plain" ] && mv "$out.p9plain" "$out"; else rm -f "$out.p9plain"; fi
( flock 9; printf '%s\t%s\n' "$out" "${n:-0}" >> "$LOG" ) 9>>"$LOG.lock"
exit 0

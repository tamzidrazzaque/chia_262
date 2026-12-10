#!/bin/bash
# mklayout.sh BUILD_DIR EXE_NAME PROF.json OUT_EXE STRATEGY [hwplace order options...] : order + pad object + relink (no SPEC material)
set -e
H=$(dirname $(readlink -f $0))/layout/hwplace.py
BD=$1; N=$2; P=$3; O=$4; S=$5; shift 5
mkdir -p $(dirname $O); ORD=$O.ord
np=$(python3 $H order $P $S $ORD "$@" | tee $O.orderlog | sed -n 's/.*pads \([0-9]*\).*/\1/p')
if [ "$np" -gt 0 ]; then [ -f $O.pad.o ] || python3 $H padobj $np $O.pad.o; nice -n 15 python3 $H link $BD $N $ORD $O --pad-obj $O.pad.o
else nice -n 15 python3 $H link $BD $N $ORD $O; fi
echo "$O $(sha256sum $O | cut -c1-16) $(cat $O.orderlog)"

#!/bin/bash
# fdo_resume.sh BENCH : continue fdo_manual.sh after its generate build (exe-name parse bug: trailing spaces on the link line).
# Runs the instrumented exe on the SPEC TEST input under QEMU, then -fprofile-use rebuild in the same dir. Paths only.
set -eu
B=$1; D=/scratch/trazzaque/SLICE/boom-research/p6-icache-layout; I=/home/eecs/trazzaque/spec2017-research/install
QS=/home/eecs/trazzaque/spec2017-research/qemu/root/usr/bin/qemu-riscv64-static
W=$D/private/fdo/$B; OPT="-O3 -ffunction-sections"
spm() { env -i HOME=$HOME PATH=/usr/bin:/bin bash -c "cd $I && . ./shrc && cd $1 && nice -n 15 specmake clean >/dev/null 2>&1; nice -n 15 specmake -j1 OPTIMIZE='$2' > make.fdo.out 2>&1"; }
EXE=$(grep -oE -- '-o [^ ]+ *$' $W/b/make.fdo.out | tail -1 | awk '{print $2}'); echo "exe $EXE"
[ -x $W/b/$EXE ] || { echo "no gen exe"; exit 1; }
rm -rf $W/prof $W/run; mkdir -p $W/run; T=$I/benchspec/CPU/$B/data
[ -d $T/all/input ] && cp -r $T/all/input/. $W/run/; cp -r $T/test/input/. $W/run/
cp $W/b/$EXE $W/gen.exe; E=$W/gen.exe; cd $W/run
case $B in
  523.xalancbmk_r) nice -n 15 $QS $E -v test.xml xalanc.xsl > o1 2> e1 ;;
  500.perlbench_r) nice -n 15 $QS $E -I. -I./lib makerand.pl > o1 2> e1; nice -n 15 $QS $E -I. -I./lib test.pl > o2 2> e2 || true ;;
  502.gcc_r) nice -n 15 $QS $E t1.c -O3 -finline-limit=50000 -o t1.s > o1 2> e1 ;;
  541.leela_r) nice -n 15 $QS $E test.sgf > o1 2> e1 ;;
esac
echo "gcda files: $(find $W/prof -name '*.gcda' | wc -l)"
spm $W/b "$OPT -fprofile-use=$W/prof -Wno-missing-profile"
cp $W/b/$EXE $W/$EXE.fdo; sha256sum $W/$EXE.fdo

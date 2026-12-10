#!/bin/bash
# fdo_manual.sh BENCH : GCC FDO (-fprofile-generate / -fprofile-use, both with the p6fs flags -O3 -ffunction-sections)
# re-using the runcpu p6fs base build dir (copied), TRAINED ON THE SPEC TEST INPUT ONLY (measurement is on train -> no leakage).
# Result: private/fdo/<BENCH>/<exe>.fdo. GCC's own placement (-freorder-functions: .text.hot/.text.unlikely) is left at default.
# Paths/commands only; no SPEC material.
set -eu
B=$1; D=/scratch/trazzaque/SLICE/boom-research/p6-icache-layout; I=/home/eecs/trazzaque/spec2017-research/install
QS=/home/eecs/trazzaque/spec2017-research/qemu/root/usr/bin/qemu-riscv64-static
SRC=$(ls -d $D/private/spec-out/p6fs/benchspec/CPU/$B/build/build_base_p6fs.0000)
W=$D/private/fdo/$B; mkdir -p $W; rm -rf $W/b $W/prof $W/run
OPT="-O3 -ffunction-sections"
spm() { env -i HOME=$HOME PATH=/usr/bin:/bin bash -c "cd $I && . ./shrc && cd $1 && nice -n 15 specmake clean >/dev/null 2>&1; nice -n 15 specmake -j1 OPTIMIZE='$2' > make.fdo.out 2>&1"; }
mkdir -p $W/b; (cd $SRC && tar cf - --exclude='*.o' --exclude='*.gcda' .) | (cd $W/b && tar xf -)   # same dir for gen and use: gcda names encode the object path
spm $W/b "$OPT -fprofile-generate=$W/prof -fprofile-update=single"
EXE=$(cd $W/b && grep -o -- '-o [^ ]*$' make.fdo.out | tail -1 | cut -c4-); echo "exe $EXE"
mkdir -p $W/run; T=$I/benchspec/CPU/$B/data
[ -d $T/all/input ] && cp -r $T/all/input/. $W/run/; cp -r $T/test/input/. $W/run/
cd $W/run; cp $W/b/$EXE $W/gen.exe; E=$W/gen.exe
case $B in
  523.xalancbmk_r) $QS $E -v test.xml xalanc.xsl > o1 2> e1 ;;
  500.perlbench_r) $QS $E -I. -I./lib makerand.pl > o1 2> e1; $QS $E -I. -I./lib test.pl > o2 2> e2 ;;
  502.gcc_r) $QS $E t1.c -O3 -finline-limit=50000 -o t1.s > o1 2> e1 ;;
  541.leela_r) $QS $E test.sgf > o1 2> e1 ;;
esac
ls $W/prof | head -3; echo "gcda files: $(find $W/prof -name '*.gcda' | wc -l)"
spm $W/b "$OPT -fprofile-use=$W/prof -Wno-missing-profile"
cp $W/b/$EXE $W/$EXE.fdo; sha256sum $W/$EXE.fdo

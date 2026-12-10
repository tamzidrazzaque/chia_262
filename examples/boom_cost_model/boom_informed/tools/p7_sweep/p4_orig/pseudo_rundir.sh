#!/bin/bash
# pseudo_rundir.sh LABEL BENCH EXE SHA256 [BASE=p4stock] [SIZE=train]
# Make private/spec-out/LABEL/.../run_base_SIZE_LABEL.0000 from BASE's run dir (same inputs, speccmds.cmd,
# compare.cmd) with the main executable replaced by EXE (bare binary from another stream). Helper exes of BASE
# (x264 ldecod/imagevalidate) are kept, renamed to the new label. Refuses on sha256 mismatch.
set -e
P=/scratch/trazzaque/SLICE/boom-research/p4-fpga-spec
L=$1; B=$2; EXE=$3; SHA=$4; BASE=${5:-p4stock}; SZ=${6:-train}
rd=$SZ; [ $SZ = ref ] && rd=refrate
got=$(sha256sum "$EXE" | cut -d' ' -f1)
[ "$got" = "$SHA" ] || { echo "SHA MISMATCH $L $EXE: $got != $SHA"; exit 4; }
src=$(dirname $(ls -d $P/private/spec-out/$BASE/benchspec/CPU/$B/run/run_base_${rd}_$BASE.*/speccmds.cmd | sort | tail -1))
dst=$P/private/spec-out/$L/benchspec/CPU/$B/run/run_base_${rd}_$L.0000
rm -rf $dst; mkdir -p $(dirname $dst); cp -a $src $dst
olds=$(cd $dst && for f in *_base.$BASE; do [ -f $f -a -x $f ] && echo $f; done; true)
[ -n "$olds" ] || { echo "no base exe in $src"; exit 5; }
if [ $(echo "$olds" | wc -l) -eq 1 ]; then main=$olds; else main=$(echo "$olds" | grep "^${B#*.}_base\." || true); fi
[ -n "$main" ] && [ $(echo "$main" | wc -l) -eq 1 ] || { echo "cannot pick main exe among: $olds"; exit 6; }
for f in $olds; do mv $dst/$f $dst/${f%.$BASE}.$L; done
new=${main%.$BASE}.$L
cp "$EXE" $dst/$new; chmod 755 $dst/$new
sed -i "s/$BASE/$L/g" $dst/speccmds.cmd $dst/compare.cmd
echo "$L $B $new sha256 OK ($SHA)"

#!/bin/bash
# make_campaign.sh NAME SIZE LABELS(comma) "JOBLINES" BENCH...
# Stage + image for one FireSim boot. JOBLINES: newline-separated "JOBID SIZE BENCH LABEL".
# Output: private/img/NAME.img and private/img/NAME.img.zst. SPEC-derived content stays private.
set -e
P=/scratch/trazzaque/SLICE/boom-research/p4-fpga-spec
NAME=$1; SIZE=$2; LABELS=$3; JOBS=$4; shift 4
ST=$P/private/stage/$NAME; rm -rf $ST; mkdir -p $ST/p4 $ST/etc/init.d
python3 $P/code/make_stage.py $ST $SIZE $LABELS "$@"
cp $P/code/guest/p4run.sh $ST/p4/; cp $P/private/guest/cyc $ST/p4/; cp $P/code/guest/S99run $ST/etc/init.d/
chmod 755 $ST/p4/p4run.sh $ST/etc/init.d/S99run
printf '%s\n' "$JOBS" > $ST/p4/jobs.txt
# every job must have its run script (a label without a run dir is skipped by make_stage.py)
while read -r j sz b l t; do [ -z "$j" ] && continue; [ -x $ST/p4/$sz/$b/run_$l.sh ] || { echo "MISSING run_$l.sh for $j"; exit 3; }; done < $ST/p4/jobs.txt
# no host paths may leak into guest run scripts (a host submit wrapper gives rc=127 in the guest)
if grep -l -E '(^|[ ;])/(scratch|home)/' $ST/p4/*/*/run_*.sh; then echo "HOST PATH in run script"; exit 4; fi
need=$(du -sm $ST | cut -f1)
# guest /p4out keeps every job's outputs.tar (~ size of the bench dir, since all copied files look new): reserve 2x per job
outs=0; while read -r j sz b l t; do [ -z "$j" ] && continue; outs=$(( outs + 2 * $(du -sm $ST/p4/$sz/$b | cut -f1) + 50 )); done < $ST/p4/jobs.txt
size=$(( 600 + need * 3 + outs ))
cd $ST
python3 $P/code/mkimg.py /scratch/trazzaque/SLICE/FireMarshal/images/firechip/br-base/br-base.img $P/private/img/$NAME.img $size p4:/p4 etc/init.d:/etc/init.d
zstd -q -f -T4 $P/private/img/$NAME.img -o $P/private/img/$NAME.img.zst
sha256sum $ST/p4/$SIZE/*/*base* | sed "s#$ST/p4/##" > $P/private/img/$NAME.exe.sha256
ls -la $P/private/img/$NAME.img.zst

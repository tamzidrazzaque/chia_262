#!/bin/bash
# icount.sh EXE RUNDIR OUT args... : exact instruction count of the whole run (bpstat inline mode) [qemu-icount]; output md5 for correctness
Q=/scratch/trazzaque/SLICE/boom-research/p3-anish-ablation/qemu-build; exe=$1; rd=$2; out=$3; shift 3
t=$(mktemp -d /tmp/claude-200366/-scratch-trazzaque/31af023b-5761-4394-876f-37fad2d60a90/scratchpad/p6-bulk/branch-form/cnt.XXXX); cp -r $rd/. $t/; cd $t
nice -n 15 $Q/qemu-riscv64 -plugin $Q/libbpstat.so,outfile=$t/bp.out,mode=inline $exe "$@" > stdout.txt 2> stderr.txt
echo "$(grep '^I' bp.out) out_md5=$(cat stdout.txt *.out 2>/dev/null | md5sum | cut -c1-12)" > $out; cd /; rm -rf $t

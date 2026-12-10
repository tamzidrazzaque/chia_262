#!/bin/bash
# valrev.sh: functional check of the relinked stock deepsjeng (layout control): train output must equal the SPEC reference output
D=/scratch/trazzaque/SLICE/boom-research/p6-branch-form; cd $D/private/runs/dj_rev
nice -n 15 /scratch/trazzaque/SLICE/boom-research/p3-rtl-spec-sampling/qemu/qemu-9.2.4/build/qemu-riscv64 ./deepsjeng_rev train.txt > rev_train.out 2>/dev/null
ref=/home/eecs/trazzaque/spec2017-research/install/benchspec/CPU/531.deepsjeng_r/data/train/output/train.out
echo "$(date) dj_rev train output vs SPEC reference: $(cmp -s rev_train.out $ref && echo IDENTICAL || echo DIFFERENT)" >> $D/logs/build_status.txt

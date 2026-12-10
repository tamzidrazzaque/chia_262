#!/bin/bash
# collect_new.sh QDIR... : pull ONLY the named boot dirs (+queue.log, prev uartlogs) from my instance via the manager
# (~/megaboom-driver/results), verify md5 of every file against the manager copy, then summarize.py. Single-writer temp names.
set -e
P=/scratch/trazzaque/SLICE/boom-research/p4-fpga-spec
K="-i ${F2_SSH_KEY:-$HOME/.ssh/f2_manager_key}"; M=ubuntu@${F2_MANAGER_HOST}
D="$*"; T=$P/private/pull.$$; mkdir -p $T
ssh $K $M "cd ~/megaboom-driver/results && for d in $D; do rsync -a -e 'ssh -i ${F2_FIRESIM_KEY:-~/firesim.pem} -o UserKnownHostsFile=~/megaboom-driver/known_hosts' ubuntu@192.168.1.82:/home/ubuntu/results/\$d/ \$d/; done && rsync -a -e 'ssh -i ${F2_FIRESIM_KEY:-~/firesim.pem} -o UserKnownHostsFile=~/megaboom-driver/known_hosts' --include='queue.log' --include='prev_*.uartlog' --exclude='*' ubuntu@192.168.1.82:/home/ubuntu/results/ ./" 2>&1 | grep -v '^Agent pid' || true
ssh $K $M "cd ~/megaboom-driver/results && tar -cf - queue.log prev_*.uartlog $D | zstd -q -3 -T4" > $T/raw
python3 - $T/raw $T/t.zst <<'PY'
import sys
b = open(sys.argv[1], 'rb').read()
while b.startswith(b'Agent pid'):
    b = b[b.index(b'\n') + 1:]
open(sys.argv[2], 'wb').write(b)
PY
rm -f $T/raw; zstd -dc $T/t.zst | tar -C $P/private/results -xf -; rm -rf $T
ssh $K $M "cd ~/megaboom-driver/results && find $D -type f | sort | xargs md5sum" 2>&1 | grep -v '^Agent pid' > $P/private/pull_mgr.md5
(cd $P/private/results && find $D -type f | sort | xargs md5sum) > $P/private/pull_loc.md5
if diff -q <(LC_ALL=C sort -k2 $P/private/pull_mgr.md5) <(LC_ALL=C sort -k2 $P/private/pull_loc.md5) >/dev/null; then echo "md5 OK $(wc -l < $P/private/pull_loc.md5) files"; else echo "MD5 MISMATCH"; exit 3; fi
python3 $P/code/summarize.py > /dev/null
wc -l $P/results/fpga_results.tsv

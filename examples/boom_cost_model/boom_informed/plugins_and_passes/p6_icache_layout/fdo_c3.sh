#!/bin/bash
# fdo_c3.sh : FDO objects (profile=TEST) relinked with the C3 order; ordering patterns extended to .text.hot./.text.unlikely./.text.startup. variants
set -e
D=/scratch/trazzaque/SLICE/boom-research/p6-icache-layout; BD=$D/private/fdo/523.xalancbmk_r/b
O=$D/private/xal/fdo_c3
sed -E 's/^( *)\*\(\.text\.([^)]*)\)/\1*(.text.\2) *(.text.hot.\2) *(.text.unlikely.\2) *(.text.startup.\2)/' $D/private/ord/c3.ord > $O.ord
python3 - <<P
import shlex,os
line=None
for ln in open("$BD/make.fdo.out",errors='replace'):
    t=shlex.split(ln)
    if '-o' in t and t[t.index('-o')+1]=='cpuxalan_r' and '-c' not in t and sum(x.endswith('.o') for x in t)>1: line=t
i=line.index('-o'); line[i+1]="$O"
line=line[:i]+['-Wl,--section-ordering-file=$O.ord']+line[i:]
import subprocess; subprocess.run(line,cwd="$BD",check=True)
P
sha256sum $O; riscv64-unknown-linux-gnu-nm -n $O >/dev/null 2>&1 || true

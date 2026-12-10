#!/usr/bin/env python3
# For every row of fpga_results.tsv: find run dir(s) private/results/*/p4out/<job>, files present, uartlog P4START evidence.
import glob, os, re, csv, collections
P="/scratch/trazzaque/SLICE/boom-research/p4-fpga-spec"
rows=[r for r in csv.reader(open(f"{P}/results/fpga_results.tsv"),delimiter="\t") if r and not r[0].startswith("#")]
hdr,rows=rows[0],rows[1:]
ids=collections.Counter(r[0] for r in rows)
start={}
for up in glob.glob(f"{P}/private/results/*/uartlog"):
    boot=up.split("/")[-2]
    for l in open(up,errors="replace"):
        m=re.search(r"P4START (\S+) (\S+) (\S+) (\S+)",l)
        if m: start.setdefault(m.group(1),[]).append((boot,)+m.groups()[1:])
print("job\tbench\tlabel\tboot\trundir\tfiles_ok\tuart_start\tuart_match\tnote")
bad=0
for r in rows:
    j,b,s,l=r[:4]
    dirs=glob.glob(f"{P}/private/results/*/p4out/{j}")
    boot=dirs[0].split("/")[-3] if dirs else "-"
    ok=all(os.path.exists(f"{dirs[0]}/{f}") and os.path.getsize(f"{dirs[0]}/{f}")>0 for f in ("done","time.txt","cyc.txt")) if dirs else False
    # done may be empty
    ok=all(os.path.exists(f"{dirs[0]}/{f}") for f in ("done","time.txt","cyc.txt")) if dirs else False
    st=start.get(j,[])
    match=any(x[1:]==(s,b,l) for x in st)
    note=[]
    if ids[j]>1: note.append("dup_jobid")
    if len(dirs)!=1: note.append(f"ndirs={len(dirs)}")
    if not ok: note.append("files_missing")
    if not st: note.append("no_uart_P4START")
    elif not match: note.append("uart_meta_mismatch")
    if r[11]!="PASS": note.append("status="+r[11])
    print(f"{j}\t{b}\t{l}\t{boot}\t{len(dirs)}\t{ok}\t{bool(st)}\t{match}\t{','.join(note)}")

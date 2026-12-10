import re,sys
def load(f):
    d={}
    for l in open(f):
        m=re.match(r'UB k=(\S+) it=(\d+) cyc=([\d,]+) ins=([\d,]+) .* ok=(\d)',l)
        if m: c=[int(x) for x in m.group(3).split(',')]; d[m.group(1)]=(min(c[1:])/int(m.group(2)),max(c[1:])/min(c[1:])-1,int(m.group(4).split(',')[0])/int(m.group(2)),m.group(5))
    return d
a=load(sys.argv[1]); b=load(sys.argv[2]); PN=['const','hot90','hot70','unif','cyc','per16']
print('kernel pat | jt cyc/it | nojt cyc/it | nojt/jt | insn/it jt,nojt | rep spread jt,nojt')
for k in a:
    n=k.split('_'); pat=PN[int(n[2][1:])]
    print('%-6s %-6s %7.2f %7.2f  %5.2f  %5.1f %5.1f  %.3f %.3f'%(n[0],pat,a[k][0],b[k][0],b[k][0]/a[k][0],a[k][2],b[k][2],a[k][1],b[k][1]))

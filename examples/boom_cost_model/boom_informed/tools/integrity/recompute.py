#!/usr/bin/env python3
# Independent recompute of poster numbers from fpga_results.tsv (does not import p8-poster code)
import csv, math, statistics as st, collections
T="/scratch/trazzaque/SLICE/boom-research/p4-fpga-spec/results/fpga_results.tsv"
R=[r for r in csv.reader(open(T),delimiter="\t") if r and not r[0].startswith("#")]
h=R[0]; rows=[dict(zip(h,r)) for r in R[1:]]
ok=[r for r in rows if r["rc"]=="0" and r["spec_verify"]=="PASS" and r["real_s"]!="NA"]
print("rows",len(rows),"valid",len(ok))
D=collections.defaultdict(list)
for r in ok: D[(r["bench"],r["size"],r["label"])].append(float(r["real_s"]))
INT=["500.perlbench_r","502.gcc_r","505.mcf_r","520.omnetpp_r","523.xalancbmk_r","525.x264_r","531.deepsjeng_r","541.leela_r","548.exchange2_r","557.xz_r"]
def t(b,l,size="train"):
    v=D.get((b,size,l)); return (v[0], v) if v else (None,None)
def gm(x): return math.exp(sum(map(math.log,x))/len(x))
for lab in ["p4A","pFss","pFru","pFlop","pMhw","pFmut2","pSur","p4Ap"]:
    rat={}
    for b in INT:
        a,_=t(b,lab); s,sv=t(b,"p4stock")
        if a and s: rat[b]=a/s
    # stock spread for repeated exchange2
    print(lab, "n=%d"%len(rat), "geomean %.4f"%gm(rat.values()) if rat else "", "nonex2 %.4f"%gm([v for k,v in rat.items() if "exchange2" not in k]) if len(rat)>1 else "")
    if lab in("p4A","pFss","pFru"):
        print("   ", {k.split(".")[0]+k.split(".")[1][:5]:round(v,4) for k,v in rat.items()})
# stock exchange2 repeats
print("ex2 stock train repeats", D[("548.exchange2_r","train","p4stock")])
# exchange2 train vs ref
for size in ("train","ref"):
    s=D[("548.exchange2_r",size,"p4stock")]; a=D[("548.exchange2_r",size,"p4A")]
    print("ex2",size,"A/stock",a[0]/s[0], s, a)
# Slc at seeds
for l in ["p5_Slc","p6_ex2_Slc_s1","p6_ex2_Slc_s2"]:
    print(l, D[("548.exchange2_r","train",l)])
for l in ["p6_ex2_S_s1","p6_ex2_S_s2","p4stock"]:
    print(l, D[("548.exchange2_r","train",l)])
print("Slc/stock s0 %.3f s1 %.3f s2 %.3f"%(65.71/76.79, D[("548.exchange2_r","train","p6_ex2_Slc_s1")][0]/D[("548.exchange2_r","train","p6_ex2_S_s1")][0], D[("548.exchange2_r","train","p6_ex2_Slc_s2")][0]/D[("548.exchange2_r","train","p6_ex2_S_s2")][0]))
# F** with exchange2 replaced by Flop+condinc (lHP=p6_ex2_lHP)
rat=[]
for b in INT:
    a=D.get((b,"train","pFss"));s=D.get((b,"train","p4stock"))
    if b=="548.exchange2_r": a=D[(b,"train","p6_ex2_lHP")]
    rat.append(a[0]/s[0])
print("F** w/ ex2=lHP geomean %.4f"%gm(rat))
print("lHP/stock %.3f"%(64.99/76.79))
print("idj01",D[("523.xalancbmk_r","train","p6x_hot")],"idj02",D[("523.xalancbmk_r","train","p6x_rand2")],"static rows",[r["job"] for r in rows if "static" in r["label"]],"idj03 rows",[r["job"] for r in rows if r["job"]=="idj03"])
# leela A
print("leela A/stock %.3f"%(318.11/276.73))

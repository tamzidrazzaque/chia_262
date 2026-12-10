#!/usr/bin/env python3
"""Fresh-operand mirror kernels (v2; answers the 'repeated operand array' confound of mk_gen.py).

usage: mk_gen2.py DETAIL_JSON OUTDIR NAME=PROG|SITE[:form] ...
  form: ind | chain | dind | dchain   (d* = same divide amid ~15 independent ALU/mul ops per element: high-IPC context)
Each site gets a POOL of KM_P*KM_N i.i.d. operand pairs; call c of an entry uses slice km_slice (set by the harness),
so every timed call sees operands the branch predictor has never seen (warmup slice 0, timed slices 1..KM_P-1).
Only the operand distribution comes from the profile (no SPEC code or data).
"""
import json, random, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mk_gen import sample_site  # same sampler as v1

N = 256
P = 4

DENSE = """    h1 = (h1 ^ (u64)a[i]) * 0x9E37u; h1 ^= h1 >> 7; h1 += (u64)i; h1 ^= h1 << 3;
    h2 = (h2 + (u64)d[i]) * 0x85EBu; h2 ^= h2 >> 5; h2 += (u64)a[i]; h2 ^= h2 << 2;
    h3 = (h3 ^ (u64)i) * 0xC2B2u; h3 ^= h3 >> 9; h3 += (u64)d[i]; h3 ^= h3 << 4;"""


def main():
    det = json.load(open(sys.argv[1]))
    outdir = sys.argv[2]
    specs = sys.argv[3:]
    rng = random.Random(54321)
    data = ['#include "rk.h"', '#include "km.h"']
    hdr = ['#define KM_N %d' % N, '#define KM_P %d' % P, 'extern unsigned km_slice;']
    ker = ['/* fresh-operand mirror kernels (mk_gen2.py; operand distributions from bdprof profiles) */',
           '#include "rk.h"', '#include "km.h"', 'extern u64 km_tab[1024];']
    ents = []
    cache = {}
    for sp in specs:
        name, rest = sp.split("=", 1)
        form = "ind"
        if rest.rsplit(":", 1)[-1] in ("ind", "chain", "dind", "dchain"):
            rest, form = rest.rsplit(":", 1)
        d = det[rest]
        w64 = ((d["flags"] >> 8) & 255) == 64
        signed = bool(d["flags"] & 1)
        ty = ("s64" if signed else "u64") if w64 else ("s32" if signed else "u32")
        op = "%" if (d["flags"] & 2) else "/"
        if rest not in cache:
            arr = "k%d" % len(cache)
            pairs = sample_site(d, N * P, rng, signed)
            cache[rest] = arr
            hdr.append(f"extern const {ty} kmA_{arr}[KM_N*KM_P], kmD_{arr}[KM_N*KM_P];")
            data.append(f"const {ty} kmA_{arr}[KM_N*KM_P] = {{" + ",".join(str(a) for a, _ in pairs) + "};")
            data.append(f"const {ty} kmD_{arr}[KM_N*KM_P] = {{" + ",".join(str(b) for _, b in pairs) + "};")
            qs = [sum(1 for a, b in pairs[j*N:(j+1)*N] if abs(a) < b) / N for j in range(P)]
            ker.append(f"/* {arr} = {rest}: n={d['n']} q0(profile)={d['q0']/d['n']:.3f} q0(slices)={','.join('%.3f'%q for q in qs)} */")
        arr = cache[rest]
        dense = form.startswith("d")
        hd = "u64 h1 = 1, h2 = 2, h3 = 3;" if dense else ""
        body = DENSE if dense else ""
        tail = " + (h1 ^ h2 ^ h3)" if dense else ""
        pre = f"const {ty} *a = kmA_{arr} + km_slice * KM_N, *d = kmD_{arr} + km_slice * KM_N; u64 s = 0, z = 0; (void)z; {hd} TSTART(tm);"
        if form in ("ind", "dind"):
            loop = f"""  for (int i = 0; i < KM_N; i++) {{
{body}
    s += (u64)(a[i] {op} d[i]);
  }}"""
        else:
            loop = f"""  for (int i = 0; i < KM_N; i++) {{
{body}
    {ty} r = (({ty})(a[i] + ({ty})z)) {op} d[i]; u64 t = km_tab[(u64)r & 1023]; z = t >> 40; s += t;
  }}"""
        ker.append(f"""__attribute__((noinline)) u64 F({name})(u64 *tm) {{ {pre}
{loop}
  TSTOP(tm); return s{tail}; }}""")
        ents.append(name)
    data.append("u64 km_tab[1024];")
    data.append("void rk_data_init(void) { for (int i = 0; i < 1024; i++) km_tab[i] = (u64)i * 2654435761u % 1000003u; }")
    os.makedirs(os.path.join(outdir, "common"), exist_ok=True)
    os.makedirs(os.path.join(outdir, "kernels"), exist_ok=True)
    open(os.path.join(outdir, "common", "km_data.c"), "w").write("\n".join(data) + "\n")
    open(os.path.join(outdir, "common", "km.h"), "w").write("\n".join(hdr) + "\n")
    open(os.path.join(outdir, "kernels", "km.c"), "w").write("\n".join(ker) + "\n")
    open(os.path.join(outdir, "kernels", "km.ents"), "w").write(" ".join(ents) + "\n")


if __name__ == "__main__":
    main()

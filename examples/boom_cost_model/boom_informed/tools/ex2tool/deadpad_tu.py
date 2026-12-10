#!/usr/bin/env python3
"""deadpad_tu.py IN.s OUT.s SEED [P] : layout-only perturbation of a WHOLE translation unit.
After every unconditional transfer (j/jr/ret/tail) directly followed by a local label, insert with probability P
(default 0.3) 1-3 c.nop (2 bytes each). The inserted bytes are dead (never executed), so the dynamic instruction
stream is identical; only the byte addresses of later code change (fetch-packet boundaries, BTB/TAGE PC bits,
I-cache set mapping). One seed = one random draw from the layout distribution of the same compiled code."""
import sys, re, random
src, out, seed = sys.argv[1], sys.argv[2], int(sys.argv[3]); P = float(sys.argv[4]) if len(sys.argv) > 4 else 0.3
rng = random.Random(seed); L = open(src).read().split('\n'); o = []; ins = 0; nb = 0
for i, l in enumerate(L):
    o.append(l)
    if re.match(r'^\t(j|jr|ret|tail)(\t|$)', l) and i + 1 < len(L) and re.match(r'^\.L\w+:', L[i + 1]):
        if rng.random() < P:
            k = rng.randint(1, 3); o.append('\t.option push\n\t.option rvc\n' + '\tc.nop\n' * k + '\t.option pop'); ins += 1; nb += 2 * k
open(out, 'w').write('\n'.join(o))
print('deadpad_tu: %d sites, %d bytes' % (ins, nb), file=sys.stderr)

#!/usr/bin/env python3
"""mech.py PROFILE.json [N]: per-loop mechanism table from a p6prof profile: per entry, rolled in-loop mispredicts (exit test / all),
what-if x2/x4/x8 in-loop + dispatch mispredicts, trip statistics. [model] predictor = MegaBOOM TAGE geometry, on [qemu-icount] streams."""
import json, sys, math
d = json.load(open(sys.argv[1])); N = int(sys.argv[2]) if len(sys.argv) > 2 else 15
L = sorted(d['loops'], key=lambda l: -l['entries'])[:N]
print('%-44s %9s %5s %5s %5s %4s | %6s %6s | %6s %6s %6s | %6s %6s %6s' % ('loop', 'entries', 'trips', 'n', 'sameN', 'H8', 'mR/E', 'mxR/E',
      'm2/E', 'm4/E', 'm8/E', 'd2/E', 'd4/E', 'd8/E'))
for l in L:
    E = l['entries']; m8 = l['m8']; H = -sum(c / E * math.log2(c / E) for c in m8 if c)
    print('%-44s %9d %5.1f %5.1f %5.2f %4.2f | %6.2f %6.2f | %6.2f %6.2f %6.2f | %6.2f %6.2f %6.2f' % (l['key'][:44], E, l['iters'] / E, l['sumn'] / E,
          l['same'] / max(1, E - 1), H, (l['mR'] + l['postR']) / E, l['mxR'] / E, *[(l['mU'][i] + l['postU'][i]) / E for i in range(3)], *[l['dU'][i] / E for i in range(3)]))

#!/usr/bin/env python3
"""mkreq.py: write fpga_requests.json from validated layouts (results/val_*/<name>.val: sha256 + specdiff ALL PASS). No SPEC material."""
import json, os, sys
D = '/scratch/trazzaque/SLICE/boom-research/p6-icache-layout'
CTRL = 'Layout controls: fs_def (default link order of the same objects) + fs_rand1/fs_rand2 (random order of the same compact hot set) + F2 rows already measured for 4 object-order relinks of p4stock (xS1-xS3, c2j03) = seed distribution; each candidate also has a +1424 B whole-region shift twin (moves every hot function to another I$ set / BTB set / ebtb index).'
R = [  # label, bench, size, exe, pred, ci, why, priority
 ('p6x_def', '523.xalancbmk_r', 'private/xal/fs_def', 1.00, None, 'baseline: -O3 -ffunction-sections (p4stock flags), default link order; all ratios below are vs this', 1),
 ('p6x_c3', '523.xalancbmk_r', 'private/xal/fs_c3', 0.93, [0.86, 1.00], 'PROGRAM-ONLY: C3/hfsort call-chain clustering of the TEST-profiled hot set (existing practice: lld/BOLT); model says it removes unrelaxed far calls (-0.2% insns) and most ebtb aliasing of xalanc JALRs', 1),
 ('p6x_c3_sh1424', '523.xalancbmk_r', 'private/xal/fs_c3_sh1424', 0.93, [0.86, 1.00], 'layout-control twin of p6x_c3 (+1424 B shift)', 1),
 ('p6x_c3pad', '523.xalancbmk_r', 'private/xal/fs_c3pad', 0.92, [0.85, 1.00], 'BOTH: c3 + filler pads chosen by a MegaBOOM I$/BTB/ebtb geometry model search (RTL-derived geometry) on the TEST profile', 1),
 ('p6x_c3pad_sh1424', '523.xalancbmk_r', 'private/xal/fs_c3pad_sh1424', 0.92, [0.85, 1.00], 'layout-control twin of p6x_c3pad', 1),
 ('p6x_hot_sh1424', '523.xalancbmk_r', 'private/xal/fs_hot_sh1424', 0.96, [0.90, 1.02], 'PROGRAM-ONLY plain profile order (hot functions by weight, no call-graph, no geometry), shifted twin', 1),
 ('p6x_hot', '523.xalancbmk_r', 'private/xal/fs_hot', 0.96, [0.90, 1.02], 'PROGRAM-ONLY plain profile order', 1),
 ('p6x_rand1', '523.xalancbmk_r', 'private/xal/fs_rand1', 1.00, [0.93, 1.07], 'CONTROL: compact hot set in random order (seed 1)', 1),
 ('p6x_rand2', '523.xalancbmk_r', 'private/xal/fs_rand2', 1.00, [0.93, 1.07], 'CONTROL: compact hot set in random order (seed 2)', 1),
 ('p6x_static', '523.xalancbmk_r', 'private/xal/fs_static', 1.00, [0.95, 1.06], 'HARDWARE-ONLY: static call graph clustered with the 4 KiB BTB-offset reach, no profile', 2),
 ('p6x_a64', '523.xalancbmk_r', 'private/xal/fs_a64', 1.00, [0.94, 1.06], 'EXISTING GCC: -falign-functions=64 (default order)', 2),
 ('p6x_c3pad_sh2896', '523.xalancbmk_r', 'private/xal/fs_c3pad_sh2896', 0.92, [0.85, 1.00], 'second shift twin of c3pad', 2),
 ('p6x_rand3', '523.xalancbmk_r', 'private/xal/fs_rand3', 1.00, [0.93, 1.07], 'CONTROL: compact hot set in random order (seed 3); extends the code-only null to n=4 (data layout fixed)', 1),
 ('p6x_rand4', '523.xalancbmk_r', 'private/xal/fs_rand4', 1.00, [0.93, 1.07], 'CONTROL: compact hot set in random order (seed 4)', 1),
 ('p6x_fdo_c3', '523.xalancbmk_r', 'private/xal/fdo_c3', 0.93, [0.86, 1.01], 'EXISTING GCC -fprofile-use (TEST profile) + C3 function order (patterns extended to .text.hot./.text.unlikely.): FDO+c3 arm', 1),
 ('p6x_fdo', '523.xalancbmk_r', 'private/fdo/523.xalancbmk_r/cpuxalan_r.fdo', 0.97, [0.90, 1.04], 'EXISTING GCC: -fprofile-use (TEST profile) incl. -freorder-functions hot/unlikely split; changes code too', 2),
]
R = [r + (os.path.basename(r[2]),) for r in R]
for b, sb, dd, fdo in [('541.leela_r', 'leela', 'private/leela', 'private/fdo/541.leela_r/leela_r.fdo'), ('500.perlbench_r', 'perl', 'private/perl', 'private/fdo/500.perlbench_r/perlbench_r.fdo'), ('502.gcc_r', 'gcc', 'private/gcc', 'private/fdo/502.gcc_r/cpugcc_r.fdo')]:
    pc = {'541.leela_r': (0.995, [0.985, 1.005]), '500.perlbench_r': (1.00, [0.97, 1.03]), '502.gcc_r': (0.99, [0.96, 1.02])}[b]
    for n, why, pred in [('fs_def', 'baseline default order (same objects)', (1.0, None)), ('c3', 'PROGRAM-ONLY C3 call-chain clustering (TEST profile)', pc), ('c3_sh1424', 'shift twin of c3', pc),
                         ('rand1', 'CONTROL random hot-set order', (1.0, [0.97, 1.03])), ('rand2', 'CONTROL random hot-set order', (1.0, [0.97, 1.03])),
                         ('static', 'HARDWARE-ONLY static call graph, 4 KiB BTB-reach clustering', (1.0, [0.97, 1.03])), ('hot', 'PROGRAM-ONLY plain hot order', (1.0, [0.97, 1.03]))]:
        R.append(('p6%s_%s' % (sb, n), b, dd + '/' + n, pred[0], pred[1], why, 2, b[:3] + '_' + n))
    R.append(('p6%s_fdo' % sb, b, fdo, 0.99, [0.95, 1.03], 'EXISTING GCC: -fprofile-use (TEST profile)', 2, b[:3] + '_' + os.path.basename(fdo)))
out = []
for lab, b, exe, p, ci, why, pr, vn in R:
    v = os.path.join(D, 'results/val_train', vn + '.val')
    if not os.path.exists(v): continue
    t = open(v).read()
    if 'ALL PASS' not in t: continue
    sha, path = t.split()[0], t.split()[1]
    new = lab not in ('p6x_def','p6x_c3','p6x_c3_sh1424','p6x_c3pad','p6x_c3pad_sh1424','p6x_hot_sh1424','p6x_hot','p6x_rand1','p6x_rand2','p6x_static','p6x_a64','p6x_c3pad_sh2896','p6x_fdo')
    out.append({'status': 'NEW (added 2026-12-05 session 4; low priority if leela: predicted effect ~0.5% is below relink noise)' if new else 'already forwarded and queued (qe3* images, see p4-fpga-spec log)', 'label': lab, 'priority': pr, 'compiler_path_or_config': 'stock GCC 15.1 (/home/eecs/trazzaque/spec2017-research/toolchain), config ' + D + '/private/cfg/p6fs.cfg; relinked with GNU ld --section-ordering-file (code/layout/hwplace.py)',
                'flags': '-O3 -g -static -march=rv64gc -mabi=lp64d -ffunction-sections (+ p4 SPEC portability flags)', 'benchmarks': [b], 'size': 'train',
                'binaries': {b: {'exe': path, 'sha256': sha, 'validated': '[qemu-functional] train specdiff ALL PASS ' + v}},
                'why': why, 'layout_controls': CTRL,
                'predicted_ratio_vs_stock': {b: p, 'ci': ci, 'reference': 'cycles vs p6x_def (same objects); p6x_def vs p4stock s0 predicted 1.00 [0.92,1.08] (a relink draw)'},
                'prediction_time': ('2026-12-05 19:45 (log.md)' if new else '2026-12-05 18:40 (log.md)') + ', before any F2 run of these binaries'})
json.dump(out, open(os.path.join(D, 'fpga_requests.json'), 'w'), indent=1)
print(len(out), 'requests:', ' '.join(r['label'] for r in out))

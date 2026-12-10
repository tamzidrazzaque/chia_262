#!/usr/bin/env python3
"""mkreq_relink.py : append F2 request entries for the relink-seed panel (deepsjeng / leela / mcf).
Only binaries whose QEMU train validation line in logs/relval.txt says OK with the SAME sha256 are added; seed-0 candidates use
the SPEC-validated run-dir exe (logs/build_status.txt Success). Binaries are copied to private/fpga_bin (frozen) and their sha256
appended to private/fpga_bin/SHA256SUMS. Idempotent: existing labels are left unchanged. Predictions = log.md PRE-REGISTRATION 17:05.
No SPEC material in this script."""
import json, os, hashlib, shutil, re
D = '/scratch/trazzaque/SLICE/boom-research/p6-branch-form'
REQ = D + '/fpga_requests.json'
B = {'dj': ('531.deepsjeng_r', 'deepsjeng'), 'leela': ('541.leela_r', 'leela'), 'mcf': ('505.mcf_r', 'mcf')}
PRED = {('dj', 'P'): (0.986, [0.965, 1.005]), ('dj', 'HP'): (0.990, [0.970, 1.010]), ('dj', 'x_fdo'): (0.976, [0.955, 0.995]),
        ('dj', 'FHP'): (0.974, [0.952, 0.995]), ('dj', 'stock'): (1.0, [0.985, 1.015]),
        ('leela', 'P'): (0.995, [0.980, 1.010]), ('leela', 'HP'): (0.997, [0.980, 1.012]), ('leela', 'stock'): (0.990, [0.975, 1.005]),
        ('mcf', 'P'): (0.999, [0.975, 1.020]), ('mcf', 'HP2'): (0.990, [0.965, 1.015]), ('mcf', 'H'): (1.005, [0.980, 1.030]),
        ('mcf', 'x_fdo'): (1.03, [0.99, 1.06]), ('mcf', 'stock'): (1.0, [0.98, 1.02])}
WHY = {'P': 'program-only branch-form selection (bform: TAGE-model miss rate on the TEST input > 10%, no cost model)',
       'HP': 'both: bform per-site decision = model miss rate x exposed cycles/miss (RTL-validated trace model) - added issue slots',
       'HP2': 'both + relocation rule (no select whose value feeds a branch/return) + merge-resolution delay term',
       'H': 'hardware-only: static GCC probabilities x 12.5-cycle refill, no profile',
       'x_fdo': 'GCC FDO (-fprofile-generate on TEST, -fprofile-use), program-only existing mechanism',
       'FHP': 'GCC FDO base + bform HP decisions profiled on the FDO binary (TEST input)',
       'stock': 'LAYOUT CONTROL: identical stock objects relinked in another order (same instruction stream)'}
FL = {'P': 'bform mode=use dec=%s_P.dec', 'HP': 'bform mode=use dec=%s_HP.dec', 'HP2': 'bform mode=use dec=%s_HP2.dec',
      'H': 'bform mode=use dec=%s_H.dec', 'x_fdo': '-fprofile-use (TEST-trained)', 'FHP': '-fprofile-use + bform dec=%s_FHP.dec',
      'stock': '(none)'}
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
val = {}
for l in open(D + '/logs/relval.txt'):
    f = l.split()
    if len(f) >= 5 and f[3] == 'OK': val[os.path.basename(f[2])] = f[4].split('=')[1]
req = json.load(open(REQ)); have = {e['label'] for e in req}
os.makedirs(D + '/private/fpga_bin', exist_ok=True)
added = []
for n in sorted(os.listdir(D + '/private/relink')):
    m = re.match(r'(dj|leela|mcf)_(.+)_r(-?\d+)$', n)
    if not m: continue
    b, arm, seed = m.group(1), m.group(2), int(m.group(3))
    if (b, arm) not in PRED: continue
    p = D + '/private/relink/' + n; h = sha(p)
    if val.get(n) != h: continue
    lab = 'p6_%s_%s_r%s' % (b, arm, str(seed).replace('-', 'm'))
    if lab in have: continue
    dst = D + '/private/fpga_bin/' + n; shutil.copy2(p, dst); assert sha(dst) == h
    open(D + '/private/fpga_bin/SHA256SUMS', 'a').write('%s  %s\n' % (h, n))
    bench, s = B[b]; pr, ci = PRED[(b, arm)]
    req.append(dict(label=lab, priority=2 if b != 'leela' else 3, compiler_path_or_config=
        'stock GCC 15.1 -O3 -g -mtune=rocket%s; objects of spec/out-u_%s_%s, relinked by code/relink.py seed %d' %
        ('' if arm == 'stock' else ' + ' + (FL[arm] % s if '%s' in FL[arm] else FL[arm]), s, arm, seed),
        flags=FL[arm] % s if '%s' in FL[arm] else FL[arm], benchmarks=[bench], size='train', binary=dst, sha256=h,
        validated='QEMU train: every SPEC reference output byte-identical (logs/relval.txt); objects SPEC-validated in the seed-0 build',
        layout='relink seed %d (%s object order); seed 0 = the SPEC link order' % (seed, 'reversed' if seed == -1 else 'shuffled'),
        why=WHY[arm], predicted_ratio_vs_stock=pr, predicted_ci=ci,
        pair_with='stock relinked with the SAME seed (p6_%s_stock_r%s); seed 0 stock = p4stock (.text identical)' % (b, str(seed).replace('-', 'm')),
        run='rundir: copy of p4stock %s train run dir; only the exe differs' % bench))
    added.append(lab)
# seed-0 candidates (SPEC-validated run-dir exes) not yet requested
for b, arm in [('mcf', 'P'), ('mcf', 'HP2'), ('mcf', 'H'), ('mcf', 'x_fdo'), ('dj', 'x_fdo'), ('dj', 'FHP'), ('leela', 'P'), ('leela', 'HP')]:
    bench, s = B[b]; lab = 'p6_%s_%s_r0' % (b, arm)
    if lab in have or (b == 'dj' and arm in ('P', 'HP')): continue
    L = 'u_%s_%s' % (s, arm)
    st = [l for l in open(D + '/logs/build_status.txt') if (' %s val train' % L) in l and 'Success' in l]
    if not st: continue
    rd = '%s/spec/out-%s/benchspec/CPU/%s/run/run_base_train_%s.0000' % (D, L, bench, L)
    exe = '%s/%s_r_base.%s' % (rd, s, L)
    if not os.path.exists(exe): continue
    h = sha(exe); dst = D + '/private/fpga_bin/%s_r_base.%s' % (s, L); shutil.copy2(exe, dst); assert sha(dst) == h
    open(D + '/private/fpga_bin/SHA256SUMS', 'a').write('%s  %s\n' % (h, os.path.basename(dst)))
    pr, ci = PRED[(b, arm)]
    req.append(dict(label=lab, priority=2 if b != 'leela' else 3, compiler_path_or_config='stock GCC 15.1 -O3 -g -mtune=rocket + %s; config spec/configs/%s.cfg' % (FL[arm] % s if '%s' in FL[arm] else FL[arm], L),
        flags=FL[arm] % s if '%s' in FL[arm] else FL[arm], benchmarks=[bench], size='train', binary=dst, sha256=h,
        validated='SPEC train Success under QEMU (logs/build_status.txt: %s)' % st[-1].split(' ::')[0].strip(),
        layout='seed 0 (SPEC link order)', why=WHY[arm], predicted_ratio_vs_stock=pr, predicted_ci=ci,
        pair_with='p4stock %s train (seed 0, .text identical to u_%s_stock)' % (bench, s),
        run='rundir: copy of p4stock %s train run dir; only the exe differs' % bench))
    added.append(lab)
json.dump(req, open(REQ + '.tmp', 'w'), indent=1); os.replace(REQ + '.tmp', REQ)
print('added', len(added), added)

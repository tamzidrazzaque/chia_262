#!/usr/bin/env python3
"""mkf2req.py SPEC.json: build <dir>/fpga_requests.json for the F2 lane agent (instance .82) from a spec list; nothing here touches AWS/F2.
Each spec: {label, recipe (cands/*.json or 'single:S'), seed, size (train|ref), prediction, ci, why, priority, pair_with}
For every entry the binary is rebuilt/located, QEMU-validated (SPEC compare, cached) and its sha256 + validation line recorded; the exe is
copied to private/fpga_bin/<label> and the request carries that frozen path."""
import hashlib, json, os, shutil, sys, time
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, D + '/code')
import ex2tool

stock_ic = None


def one(sp):
    os.makedirs(D + '/private/fpga_bin', exist_ok=True)
    seed = int(sp.get('seed', 0))
    if sp.get('exe_from'):
        b = {'exe': sp['exe_from'], 'dir': os.path.dirname(sp['exe_from'])}
    elif sp['recipe'] == 'single:S':
        b = ex2tool.build('req_' + sp['label'], 'S', [], 'none', seed)
    else:
        r = json.load(open(D + '/cands/%s.json' % sp['recipe'])) if not sp['recipe'].startswith('{') else json.loads(sp['recipe'])
        b = ex2tool.build_split('req_' + sp['label'], r, seed)
    dst = D + '/private/fpga_bin/' + sp['label']
    shutil.copy(b['exe'], dst)
    sha = hashlib.sha256(open(dst, 'rb').read()).hexdigest()
    v = ex2tool.validate(dst, 'train', icount=True)
    assert v['ok'], 'QEMU validation failed for %s' % sp['label']
    return {
        'label': sp['label'], 'priority': sp.get('priority', 1),
        'compiler_path_or_config': sp.get('config', sp['recipe']), 'flags': open(os.path.join(b['dir'], 'flags.txt')).read(),
        'benchmarks': ['548.exchange2_r'], 'size': sp.get('size', 'train'), 'binary': dst, 'sha256': sha,
        'validated': 'QEMU train: s.txt byte-identical to SPEC reference output; icount %d [qemu-icount]; %s' % (v['icount'], time.strftime('%F %T')),
        'layout': 'seed %d: per-TU dead-pad draw (deadpad_tu.py, P=0.3)' % seed if seed else 'seed 0: no perturbation',
        'why': sp['why'], 'predicted_ratio_vs_stock': sp['prediction'], 'predicted_ci': sp['ci'],
        'pair_with': sp.get('pair_with', 'p4stock exchange2 train 76.79 s (seed 0); p6_ex2_S_s1/S_s2 for same-seed pairs'),
        'run': 'rundir: copy of p4stock 548.exchange2_r %s run dir (puzzles.txt, control=%s); only the exe differs' % (sp.get('size', 'train'), '6' if sp.get('size') == 'ref' else '1')}


if __name__ == '__main__':
    specs = json.load(open(sys.argv[1]))
    out = []
    f = D + '/fpga_requests.json'
    if os.path.exists(f):
        out = json.load(open(f))
    have = {e['label'] for e in out}
    for sp in specs:
        if sp['label'] in have:
            continue
        out.append(one(sp)); print('request', sp['label'], flush=True)
        json.dump(out, open(f + '.tmp', 'w'), indent=1); os.replace(f + '.tmp', f)

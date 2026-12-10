#!/usr/bin/env python3
"""spec_static.py: for TUs where the p9 gate kept the lop0+condinc object (plugin converted >= 1 site), compile the TU (-S) with the U1 compiler
(MegaBOOM tune: branch_cost 12 already) under existing-mechanism variants and report static hammock stats. SPEC-derived outputs stay in private/.
variants: base(U1) / lopc (lop0+condinc) / lop (lop0) / lopt (lop0+tlic) / m (-mmovcc) / lopm (lop0 -mmovcc) / rtlp (rtl-ifc params + bc 12).  [static-asm]"""
import sys, os, re, glob, shlex, subprocess, json
P9 = '/scratch/trazzaque/SLICE/boom-research/p9-union'
D = '/scratch/trazzaque/SLICE/boom-research/p10-ifconv'
PLUG = P9 + '/private/plug/boom_condinc.so'
LOP = '--param=logical-op-non-short-circuit=0'
RTLP = ['--param=max-rtl-if-conversion-insns=99', '--param=max-rtl-if-conversion-predictable-cost=200', '--param=max-rtl-if-conversion-unpredictable-cost=200']
VAR = {'base': [], 'lop': [LOP], 'lopc': [LOP, '-fplugin=' + PLUG, '-fplugin-arg-boom_condinc-verbose=1'], 'lopt': [LOP, '-ftree-loop-if-convert'],
       'mov': ['-mmovcc'], 'lopm': [LOP, '-mmovcc'], 'rtlp': RTLP + ['-mbranch-cost=12']}
sys.path.insert(0, D + '/code'); import static_sweep as SS
def cmds():
    gate = [l.split('\t')[0] for l in open(P9 + '/logs/gate_decisions.tsv') if l.strip().endswith('\t1') or l.strip().split('\t')[-1].isdigit() and int(l.strip().split('\t')[-1]) > 0]
    tab = {}
    for mo in glob.glob(P9 + '/work/bulk/spec-out/p9U2gfs/benchspec/CPU/*/build/build_base*/make.out'):
        bench = mo.split('/CPU/')[1].split('/')[0]; bdir = os.path.dirname(mo)
        for ln in open(mo, errors='replace'):
            if 'bin_gate/' in ln and ' -c ' in ln and not ln.startswith('#'):
                m = re.search(r' -o (\S+\.o)', ln)
                if m: tab.setdefault(m.group(1), []).append((bench, bdir, ln.strip()))
    return gate, tab
if __name__ == '__main__':
    gate, tab = cmds(); out = []
    sel = sys.argv[1:]
    for g in gate:
        for bench, bdir, ln in tab.get(g, []):
            if sel and not any(s in bench for s in sel): continue
            out.append((bench, g, bdir, ln))
    print(len(out), 'TUs', flush=True)
    res = {}; rf = D + '/private/spec_static.json'
    if os.path.exists(rf): res = json.load(open(rf))
    for bench, g, bdir, ln in out:
        key = bench + '/' + g
        if key in res: continue
        toks = shlex.split(ln); toks[0] = P9 + '/private/bin_Fru/' + os.path.basename(toks[0])
        i = toks.index('-c'); toks[i] = '-S'; j = toks.index('-o'); r = {}
        for v, fl in VAR.items():
            t = list(toks); t[j + 1] = '/tmp/claude-200366/-scratch-trazzaque/17a131c5-be9f-4f54-82d1-89cdef5a3d36/scratchpad/p10-bulk/ifconv/spec_%s_%d.s' % (v, os.getpid())
            p = subprocess.run(['nice', '-n', '15', *t, *fl], cwd=bdir, capture_output=True, text=True)
            if p.returncode: r[v] = 'FAIL ' + p.stderr[-120:]; continue
            r[v] = SS.stats(t[j + 1]); os.remove(t[j + 1])
            if v == 'lopc':
                m = re.findall(r'converted=(\d+)', p.stderr); r['plugin_converted'] = int(m[-1]) if m else None
        res[key] = r; json.dump(res, open(rf, 'w'), indent=1)
        b = r.get('base'); c = r.get('lopc')
        if isinstance(b, dict) and isinstance(c, dict): print(key, 'ham base', b['ham_addiw'], 'lopc', c['ham_addiw'], 'insn', b['insn'], c['insn'], flush=True)
        else: print(key, r, flush=True)

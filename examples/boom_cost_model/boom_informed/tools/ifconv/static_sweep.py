#!/usr/bin/env python3
"""static_sweep.py MODULE VARIANT...: compile one split module with the variant flags, report static-asm hammock statistics. [static-asm]"""
import sys, os, re, subprocess, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ex2tool as X, variants as VV
BULK = X.BULK
def stats(s):
    L = [l.strip() for l in open(s) if l.strip() and not l.strip().startswith(('.', '#')) and not l.strip().endswith(':')]
    insn = len(L); br = sum(1 for l in L if re.match(r'(beq|bne|blt|bge|bltu|bgeu|beqz|bnez|bltz|bgez|blez|bgtz|bgt|ble|bgtu|bleu)\b', l))
    setcc = sum(1 for l in L if re.match(r'(snez|seqz|sltz|sgtz|slt|sltu|slti|sltiu|xori)\b', l))
    # hammock: cond branch ; addiw/addi r,r,+-1 ; (label)  -> count in raw lines
    raw = [l.strip() for l in open(s)]
    ham = 0
    for i in range(len(raw) - 2):
        if re.match(r'(b\w+)\s', raw[i]) and re.match(r'addi?w?\s+(\w+),\1,-?1$', raw[i + 1]) and raw[i + 2].endswith(':'):
            ham += 1
    add = sum(1 for i in range(len(raw) - 1) if re.match(r'(snez|seqz|sltu?|sgtz|sltz|slti|sltiu)\s+(\w+),', raw[i]) and re.match(r'addw?\s+', raw[i + 1]))
    cmov = sum(1 for l in L if re.match(r'(czero|vt\.maskc|vt\.maskcn|czero\.eqz|czero\.nez)', l))
    return dict(insn=insn, condbr=br, setcc=setcc, ham_addiw=ham, setcc_add=add, czero=cmov)
if __name__ == '__main__':
    mod = sys.argv[1]; out = {}
    for v in sys.argv[2:]:
        c = VV.V[v]; O = os.path.join(BULK, 'static', v); os.makedirs(O, exist_ok=True); md = os.path.join(O, 'mod'); os.makedirs(md, exist_ok=True)
        fl = list(c.get('flags', []))
        if c.get('plugin') == 'condinc': fl.append('-fplugin=' + X.CI_P3)
        src = X.SPLIT[mod]
        if mod != 'logic':   # brute/main need the logic module's .mod
            pass
        s = os.path.join(O, mod + '.s'); t0 = time.time()
        cmd = ['nice', '-n', '15', X.FCS, '-march=rv64gc', '-mabi=lp64d', '-static', '-mtune=rocket', '-O3', '-g0', *fl, '-J', md, '-I', md, '-S', src, '-o', s]
        if mod != 'logic':
            subprocess.run(['nice','-n','15', X.FCS, '-march=rv64gc','-mabi=lp64d','-mtune=rocket','-O3','-g0',*fl,'-J',md,'-I',md,'-S',X.SPLIT['logic'],'-o',os.path.join(O,'logic.s')],capture_output=True)
        p = subprocess.run(cmd, capture_output=True, text=True)
        if p.returncode: print(v, 'FAIL', p.stderr[-300:]); continue
        r = stats(s); r['t'] = round(time.time() - t0); out[v] = r
        print(v, json.dumps(r), flush=True)
    json.dump(out, open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'results', 'static_%s_%d.json' % (mod, os.getpid())), 'w'), indent=1)

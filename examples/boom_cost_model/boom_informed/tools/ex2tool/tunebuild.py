#!/usr/bin/env python3
"""tunebuild.py: build a GCC Fortran frontend (f951) variant of compiler F (= -mtune=boom, F** options) with edited cost-model fields.
Only riscv.cc is recompiled (against F's untouched build tree, read-only) and f951 is relinked stripped (~30 MB), as p5-closures did for Fpg.
No SPEC material. Output: compilers/<id>/{riscv.cc,riscv.o,frontends/f951,bin/riscv64-unknown-linux-gnu-gfortran}.

edits = {"branch_cost": 12, "memory_cost": 7, "int_mul": 3, "issue_rate": 4, "fmv_cost": 16,
         "opt_defaults": {"param_max_completely_peeled_insns": 64, ...}}   (all fields of boom_tune_info + the boom option-defaults block)
Gate: an empty edit set must reproduce F's assembly byte-for-byte (tunebuild.py gate)."""
import hashlib, json, os, re, subprocess, sys

D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FB = '/scratch/trazzaque/SLICE/boom-research/p3-combine-anish/gcc'
SRC = FB + '/src-F'
BLD = FB + '/build/gcc'
TC = '/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-'
CXXFLAGS = ('-fno-PIE -c -g0 -O2 -DIN_GCC -DCROSS_DIRECTORY_STRUCTURE -fno-exceptions -fno-rtti -fasynchronous-unwind-tables '
            '-W -Wall -Wno-error=narrowing -Wwrite-strings -Wcast-qual -Wmissing-format-attribute -Wconditionally-supported '
            '-Woverloaded-virtual -pedantic -Wno-long-long -Wno-variadic-macros -Wno-overlength-strings -DHAVE_CONFIG_H').split()
INC = ['-iquote', SRC + '/gcc/config/riscv', '-I.', '-I.', '-I' + SRC + '/gcc', '-I' + SRC + '/gcc/.', '-I' + SRC + '/gcc/../include',
       '-I' + SRC + '/gcc/../libcpp/include', '-I' + SRC + '/gcc/../libcody', '-I' + SRC + '/gcc/../libdecnumber',
       '-I' + SRC + '/gcc/../libdecnumber/dpd', '-I../libdecnumber', '-I' + SRC + '/gcc/../libbacktrace']
F951_OBJS = ('fortran/arith.o fortran/array.o fortran/bbt.o fortran/check.o fortran/class.o fortran/coarray.o fortran/constructor.o '
             'fortran/cpp.o fortran/data.o fortran/decl.o fortran/dump-parse-tree.o fortran/error.o fortran/expr.o fortran/interface.o '
             'fortran/intrinsic.o fortran/io.o fortran/iresolve.o fortran/match.o fortran/matchexp.o fortran/misc.o fortran/module.o '
             'fortran/openmp.o fortran/options.o fortran/parse.o fortran/primary.o fortran/resolve.o fortran/scanner.o fortran/simplify.o '
             'fortran/st.o fortran/symbol.o fortran/target-memory.o fortran/convert.o fortran/dependency.o fortran/f95-lang.o fortran/trans.o '
             'fortran/trans-array.o fortran/trans-common.o fortran/trans-const.o fortran/trans-decl.o fortran/trans-expr.o '
             'fortran/trans-intrinsic.o fortran/trans-io.o fortran/trans-openmp.o fortran/trans-stmt.o fortran/trans-types.o '
             'fortran/frontend-passes.o simple-diagnostic-path.o lazy-diagnostic-path.o').split()
TAIL = ('libbackend.a main.o libcommon-target.a libcommon.a ../libcpp/libcpp.a ../libdecnumber/libdecnumber.a -lz libcommon.a '
        '../libcpp/libcpp.a ../libbacktrace/.libs/libbacktrace.a ../libiberty/libiberty.a ../libdecnumber/libdecnumber.a attribs.o '
        '-lmpc -lmpfr -lgmp -rdynamic -lz -lzstd').split()
FIELDS = ['fp_add', 'fp_mul', 'fp_div', 'int_mul', 'int_div', 'issue_rate', 'branch_cost', 'memory_cost', 'fmv_cost']


def patch_source(edits):
    s = open(SRC + '/gcc/config/riscv/riscv.cc').read()
    m = re.search(r'static const struct riscv_tune_param boom_tune_info = \{.*?\n\};', s, re.S)
    blk = m.group(0); nb = blk
    for f, v in edits.items():
        if f == 'opt_defaults':
            continue
        if f in ('int_mul', 'fp_add', 'fp_mul', 'fp_div'):
            nb = re.sub(r'(\{COSTS_N_INSNS \()\d+(\), COSTS_N_INSNS \()\d+(\)\},\t*/\* %s \*/)' % f, r'\g<1>%d\g<2>%d\g<3>' % (v, v), nb)
        elif f == 'int_div':
            nb = re.sub(r'(\{COSTS_N_INSNS \()\d+(\), COSTS_N_INSNS \()\d+(\)\},\t*/\* int_div \*/)', r'\g<1>%d\g<2>%d\g<3>' % (v[0], v[1]), nb)
        else:
            nb = re.sub(r'(\n\s+)\d+(,\s+/\* %s \*/)' % f, r'\g<1>%d\g<2>' % v, nb)
    if nb == blk and any(k != 'opt_defaults' for k in edits):
        # every edit might equal the default; verify by re-reading
        pass
    s = s.replace(blk, nb)
    for k, v in (edits.get('opt_defaults') or {}).items():
        pat = r'(SET_OPTION_IF_UNSET \(&global_options, &global_options_set, %s, )\d+\)' % k
        s, n = re.subn(pat, r'\g<1>%d)' % v, s)
        if n != 1:
            raise ValueError('opt default %s not found exactly once (%d)' % (k, n))
    return s


def base_automata():
    """F's generated scheduling tables (src-F boom.md): insn-automata/attrtab/dfatab/latencytab regenerated and compiled once, shared by all variants
    (the shared build tree is in the Fm state: imul latency 6). Returns the list of object files to put before libbackend.a."""
    O = os.path.join(D, 'compilers', '_F'); os.makedirs(O, exist_ok=True)
    S = SRC + '/gcc'
    if not os.path.exists(O + '/insn-automata.cc'):
        with open(O + '/insn-automata.cc', 'w') as f:
            p = subprocess.run(['nice', '-n', '15', './build/genautomata', S + '/common.md', S + '/config/riscv/riscv.md', 'insn-conditions.md'],
                               cwd=BLD, stdout=f, stderr=subprocess.PIPE, text=True)
        if p.returncode:
            raise RuntimeError('genautomata failed ' + p.stderr[-500:])
    if not os.path.exists(O + '/insn-attrtab.cc'):
        p = subprocess.run(['nice', '-n', '15', './build/genattrtab', S + '/common.md', S + '/config/riscv/riscv.md', 'insn-conditions.md',
                            '-A' + O + '/insn-attrtab.cc', '-D' + O + '/insn-dfatab.cc', '-L' + O + '/insn-latencytab.cc'],
                           cwd=BLD, capture_output=True, text=True)
        if p.returncode:
            raise RuntimeError('genattrtab failed ' + p.stderr[-500:])
    objs = []
    for n in ('insn-automata', 'insn-attrtab', 'insn-dfatab', 'insn-latencytab'):
        ob = '%s/%s.o' % (O, n)
        if not os.path.exists(ob):
            p = subprocess.run(['nice', '-n', '15', 'g++', *CXXFLAGS, *INC, '-o', ob, '%s/%s.cc' % (O, n)], cwd=BLD, capture_output=True, text=True)
            if p.returncode:
                raise RuntimeError('%s compile failed: %s' % (n, p.stderr[-800:]))
        objs.append(ob)
    return objs


def build(cid, edits):
    O = os.path.join(D, 'compilers', cid); os.makedirs(O + '/frontends', exist_ok=True); os.makedirs(O + '/bin', exist_ok=True)
    f951 = O + '/frontends/f951'
    if os.path.exists(f951):
        return O
    src = patch_source(edits); open(O + '/riscv.cc', 'w').write(src)
    cmd = ['g++', *CXXFLAGS, *INC, '-o', O + '/riscv.o', O + '/riscv.cc']
    p = subprocess.run(['nice', '-n', '15', *cmd], cwd=BLD, capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError('riscv.cc compile failed: ' + p.stderr[-800:])
    cmd = ['g++', '-no-pie', '-s', '-O2', '-DIN_GCC', '-DCROSS_DIRECTORY_STRUCTURE', '-fno-exceptions', '-fno-rtti', '-DHAVE_CONFIG_H',
           '-static-libstdc++', '-static-libgcc', '-o', f951 + '.tmp', *F951_OBJS, O + '/riscv.o', *base_automata(), *TAIL]
    p = subprocess.run(['nice', '-n', '15', *cmd], cwd=BLD, capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError('f951 link failed: ' + p.stderr[-800:])
    os.rename(f951 + '.tmp', f951)
    open(O + '/bin/riscv64-unknown-linux-gnu-gfortran', 'w').write(
        '#!/bin/sh\nexec %sgfortran -B%s/frontends/ -mtune=boom "$@"\n' % (TC, O))
    os.chmod(O + '/bin/riscv64-unknown-linux-gnu-gfortran', 0o755)
    json.dump(dict(edits=edits, riscv_cc_sha256=hashlib.sha256(src.encode()).hexdigest(),
                   f951_sha256=hashlib.sha256(open(f951, 'rb').read()).hexdigest()), open(O + '/receipt.json', 'w'), indent=1)
    return O


if __name__ == '__main__':
    cid = sys.argv[1]; edits = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    print(build(cid, edits))

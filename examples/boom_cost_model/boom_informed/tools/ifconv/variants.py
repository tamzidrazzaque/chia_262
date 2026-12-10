"""variants.py: flag sets for the p10 strict if-conversion comparison. All use stock GCC 15.1 (-mtune=rocket, branch_cost 3) -O3, per-module identical flags.
No SPEC material."""
LOP = '--param=logical-op-non-short-circuit=0'
RTLP = ['--param=max-rtl-if-conversion-insns=99', '--param=max-rtl-if-conversion-predictable-cost=200', '--param=max-rtl-if-conversion-unpredictable-cost=200']
V = {
 'S':      dict(flags=[]),
 'Sl':     dict(flags=[LOP]),
 'Slc':    dict(flags=[LOP], plugin='condinc'),
 'Sc':     dict(flags=[], plugin='condinc'),
 'Slt':    dict(flags=[LOP, '-ftree-loop-if-convert']),
 'Sl_bc12':dict(flags=[LOP, '-mbranch-cost=12']),
 'Sl_bc6': dict(flags=[LOP, '-mbranch-cost=6']),
 'Sl_bc4': dict(flags=[LOP, '-mbranch-cost=4']),
 'Sl_m12': dict(flags=[LOP, '-mmovcc', '-mbranch-cost=12']),
 'Sl_m6':  dict(flags=[LOP, '-mmovcc', '-mbranch-cost=6']),
 'Sl_rtlp':dict(flags=[LOP, '-mbranch-cost=12'] + RTLP),
 'Sl_m12p':dict(flags=[LOP, '-mmovcc', '-mbranch-cost=12'] + RTLP),
 'Slt_bc12':dict(flags=[LOP, '-ftree-loop-if-convert', '-mbranch-cost=12']),
 'Slt_rtlp':dict(flags=[LOP, '-ftree-loop-if-convert', '-mbranch-cost=12'] + RTLP),
 'Sl_noifc':dict(flags=[LOP, '-fno-if-conversion', '-fno-if-conversion2']),   # negative control: existing RTL if-conversion off
 'Sl_vect':dict(flags=[LOP, '-ftree-vectorize', '-fvect-cost-model=unlimited']),
 'Sl_tlicsp':dict(flags=[LOP, '-ftree-loop-if-convert', '-fno-tree-loop-vectorize']),
 'Sl_lopt':dict(flags=[LOP, '-fno-tree-reassoc']),
}

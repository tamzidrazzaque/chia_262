from pathlib import Path
import hashlib, json, subprocess
root=Path('/tmp/saturn-canonical/examples/rocket_cost_model/microbench/compiler_kernels_c/direct_strided_entry_holdout_v1')
out=Path('/scratch/trazzaque/Corey/direct-strided-entry-holdout-v1-local-20261204-r7')
out.mkdir(mode=0o700,exist_ok=False)
xgcc='/scratch/trazzaque/Corey/gcc-saturn-divrem-clean-20261202/build-fullsource/gcc/xgcc'
objdump='/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-objdump'
base=[xgcc,'-B/scratch/trazzaque/Corey/gcc-saturn-divrem-clean-20261202/build-fullsource/gcc/','-B/home/eecs/trazzaque/spec2017-research/toolchain/lib/gcc/riscv64-unknown-linux-gnu/15.1.0/','-B/home/eecs/trazzaque/spec2017-research/toolchain/bin/','-O3','-static','-fno-lto','-mabi=lp64d','-march=rv64gcv_zvbb','-mtune=saturn-refv256d128','-mrvv-vector-bits=scalable','--param=riscv-saturn-direct-strided-issue-cost=0','--param=riscv-saturn-direct-strided-request-cost=1']
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(root/'kernels.c')=='56e9c4fb5194a03666b72a08265844996db856622b4352db61756993512977c4'
bench=Path('/scratch/trazzaque/Corey/direct-strided-entry-holdout-v1-local-20261204-r6/entry8/bench.o')
records=[]
for c in (0,8,10,12,16,20,24,32):
 d=out/f'entry{c}'; d.mkdir()
 obj=d/'kernels.o'; exe=d/'program'; dump=d/'kernels.c.183t.vect'
 args=base+[f'--param=riscv-saturn-direct-strided-entry-cost={c}','-fdump-tree-vect-details','-c',str(root/'kernels.c'),'-o',str(obj)]
 subprocess.run(args,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 subprocess.run([xgcc,'-B/scratch/trazzaque/Corey/gcc-saturn-divrem-clean-20261202/build-fullsource/gcc/','-B/home/eecs/trazzaque/spec2017-research/toolchain/lib/gcc/riscv64-unknown-linux-gnu/15.1.0/','-B/home/eecs/trazzaque/spec2017-research/toolchain/bin/','-O3','-static','-fno-lto','-mabi=lp64d','-march=rv64gcv_zvbb','-mrvv-vector-bits=scalable',str(bench),str(obj),'-o',str(exe)],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 asm=subprocess.check_output([objdump,'-d',f'--disassemble=rw176_n48',str(exe)],text=True)
 (d/'rw176_n48.disasm').write_text(asm)
 vect=next(d.glob('kernels.c.*.vect'))
 text=vect.read_text(errors='replace')
 # retain lines in the report that explain loop decision around this function
 lines=text.splitlines(); hits=[]
 for i,line in enumerate(lines):
  if 'rw176_n48' in line or ('vectorized' in line.lower() and i>0 and any('rw176_n48' in x for x in lines[max(0,i-25):i])):
   hits.extend(lines[max(0,i-2):min(len(lines),i+4)])
 code='vector' if any(op in asm for op in ('vlse32.v','vsse32.v')) else 'scalar'
 records.append({'entry_cost':c,'elf_sha256':sha(exe),'object_sha256':sha(obj),'vect_dump_sha256':sha(vect),'rw176_n48_codegen':code,'rw176_n48_disassembly_sha256':sha(d/'rw176_n48.disasm'),'relevant_vect_excerpt':hits[:80]})
result={'schema':'saturn-direct-strided-entry-coefficient-screen-v1','source_sha256':sha(root/'kernels.c'),'bench_object_sha256':sha(bench),'compiler':xgcc,'compiler_sha256':sha(xgcc),'costs':records,'performance_data':False,'qemu_correctness':'not run in this screen'}
(out/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps([{'cost':r['entry_cost'],'code':r['rw176_n48_codegen'],'elf':r['elf_sha256']} for r in records],indent=2))
print('summary',out/'summary.json')

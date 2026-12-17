import hashlib, json, re, shutil, subprocess
from pathlib import Path
R=Path('/tmp/saturn-canonical')
M=R/'examples/rocket_cost_model/microbench/generic_c_lane_v1'
S=R/'examples/rocket_cost_model/microbench/compiler_kernels_c/tsvc_original_s122_v1'
O=Path('/scratch/trazzaque/Corey/tsvc-original-s122-build-20261205')
B=Path('/scratch/trazzaque/Corey/tsvc-original-portable-batch-v2-20261205/bundle')
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
# Locate and hash exactly the upstream function, including its comments.
up=Path('/scratch/trazzaque/Corey/tsvc-original-download-20261204/extracted/TSVC/tsc.c').read_text()
st=up.index('int s122(int n1, int n3)'); op=up.index('{',st); depth=0
for en in range(op,len(up)):
    depth += (up[en]=='{') - (up[en]=='}')
    if depth==0: en+=1; break
up_hash=hashlib.sha256(up[st:en].encode()).hexdigest()
files={'kernel':'kernel_s122.c','support':'support.c','driver':'driver.c','dummy':'dummy.c','common':'common.h','license':'LICENSE.txt','build':'build_roles.sh'}
source_obj={
 'repository':'https://web.archive.org/web/20221006233720id_/http://polaris.cs.uiuc.edu/~maleki1/TSVC.tar.gz',
 'archive_sha256':'16eab09e049c397c8f8f8ec1ac00df0e620c185b82c7549ea8e59de71506d785','capture_date':'2022-10-06',
 'upstream_tsc_c_sha256':'198f1dde8ef609f4404045980c1f748bd5a4f0fde786644ee0ef76f417aa238b',
 'upstream_s122_function_sha256':up_hash,
 'upstream_license_sha256':'19a1ed5a00c18e907cedcaa7b89cf68b46711d039f49ad30136675656b466d78',
 'source_files':files,'source_sha256':{k:sha(S/v) for k,v in files.items()},
 'harness_changes':['Extract only original s122 body and fix original suite arguments to n1=1,n3=1, matching tsc.c main().','Reproduce init("s122 "): a[i]=1 and b[i]=1/(i+1)^2; retain original no-op dummy call.','Scale original ntimes=200000 to 10 while preserving LEN=32000 and the original outer loop.','Replace suite clock timing with fence-ordered rdcycle reads; progress markers are outside the timed region.','After timing, independently calculate the expected array, compare every FP32 element byte-for-byte, and compare full-array FNV-1a.']}
roles=('scalar','stock','saturn')
qemu=Path('/scratch/trazzaque/SLICE/boom-research/p3-anish-ablation/qemu-build/qemu-riscv64')
objdump=Path('/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-objdump')
def fn_disasm(role):
 text=subprocess.check_output([str(objdump),'-d',str(O/f'tsvc-original-s122-{role}')],text=True)
 ls=text.splitlines(); a=next(i for i,l in enumerate(ls) if re.search(r'<tsvc_original_s122>:$',l)); z=next((i for i in range(a+1,len(ls)) if re.search(r'<[^>]+>:$',ls[i])),len(ls)); return '\n'.join(ls[a:z])+'\n'
def mnems(text):
 d={}
 for l in text.splitlines()[1:]:
  m=re.match(r'\s*[0-9a-f]+:\s+(?:[0-9a-f]{2,8}\s+)+([a-z][a-z0-9.]+)',l)
  if m:d[m.group(1)]=d.get(m.group(1),0)+1
 return d
qemu_roles={}
for role in roles:
 stdout=(O/f'{role}.stdout').read_text(); stderr=(O/f'{role}.stderr').read_text()
 assert 'actual_fnv=b0d10c9641df0f09' in stdout and 'mismatches=0' in stdout
 qemu_roles[role]={'exit_status':0,'stdout_sha256':sha(O/f'{role}.stdout'),'progress_sha256':hashlib.sha256(stderr.encode()).hexdigest(),'full_array_oracle_passed':True}
dis={r:fn_disasm(r) for r in roles}
xgcc=Path('/scratch/trazzaque/Corey/gcc-saturn-divrem-clean-20261202/build-fullsource/gcc/xgcc')
cc1=xgcc.parent/'cc1'
template=json.load(open(M/'tsvc-original-s112-v1.json'))
per={
 'schema':'saturn-generic-c-bundle-v1','workload_id':'tsvc-original-s122-v1','target':template['target'],'source':source_obj,
 'build':{'compiler':'GCC 15.1.0 custom Saturn build','xgcc_sha256':sha(xgcc),'cc1_sha256':sha(cc1),'common_kernel_flags':['-static','-O3','-ffast-math','-march=rv64gcv_zvbb','-mabi=lp64d','-mrvv-vector-bits=scalable','-DTSVC_ITERATIONS=10'],'support_objects':'Identical support, driver and dummy objects across roles; only kernel TU uses role-specific flags.','role_flags':{'scalar':['-mtune=rocket','-fno-tree-loop-vectorize','-fno-tree-slp-vectorize'],'stock':['-mtune=rocket'],'saturn':['-mtune=saturn-refv256d128']}},
 'dimensions':{'kernel':'s122','element_type':'float32','len_1d':32000,'iterations':10,'outer_loop_count':10,'suite_arguments':{'n1':1,'n3':1},'fresh_process_per_role':True},
 'measurement':{'protocol':'original portable TSVC s122 isolated exploratory rdcycle','counter':'rdcycle','cycle_boundary':'fence iorw,iorw before each read; full-array oracle after stop','hardware_cycle_semantics_verified':False,'timing_valid_for_final_claim':False,'note':'QEMU correctness only; QEMU rdcycle values are not performance data.'},
 'correctness':{'expected_exit_status':0,'full_array_fnv1a64':'b0d10c9641df0f09','oracle':'Initialize a=1 and b[i]=1/(i+1)^2; run ten original passes with n1=n3=1 and a[i]+=b[LEN-(i+1)]; compare every element with independently computed output and full-array FNV-1a.','checksum_is_not_oracle':True},
 'progress':{'device':'inherited stderr','per_role_phases':['main-entry','init-complete','kernel-start','kernel-complete','oracle-pass','main-complete'],'extra_or_missing_markers_fail':True},
 'qemu_validation':{'qemu_sha256':sha(qemu),'cpu':'rv64,v=true,vlen=256,elen=64,vext_spec=v1.0','performance_data':False,'roles':qemu_roles},
 'variants':{r:{'path':f'programs/{r}/program','elf_sha256':sha(O/f'tsvc-original-s122-{r}'),'role':r,'selector':'s122'} for r in roles},
 'runner_contract':{'fresh_process_per_role':True,'commands':{r:[] for r in roles},'clean_shutdown_required':True},
 'codegen':{r:{'kernel_function_disassembly_sha256':hashlib.sha256(dis[r].encode()).hexdigest(),'vector_mnemonics_in_kernel_function':{k:v for k,v in mnems(dis[r]).items() if k.startswith('v')},'rvv_instructions_in_kernel_function':any(k.startswith('v') for k in mnems(dis[r]))} for r in roles}}
per['codegen']['interpretation']='Scalar contains no RVV in the kernel function; stock and Saturn both auto-vectorize the reverse-indexed load using vector gather/permutation lowering. QEMU does not establish performance.'
per_path=M/'tsvc-original-s122-v1.json'; per_path.write_text(json.dumps(per,indent=2)+'\n')
v1=json.load(open(M/'tsvc-original-portable-batch-v1.json')); v2=json.loads(json.dumps(v1)); v2['workload_id']='tsvc-original-portable-batch-v2'
v2['source']['source_contracts']['s122']={'original_contract_sha256':sha(per_path),'source':source_obj}
v2['source']['harness_changes'].append('Add original s122 as three standalone role ELFs (scalar, stock and Saturn) with a distinct independent full-array oracle and role progress contract.')
v2['build']['compiler_by_kernel']['s122']={'compiler':per['build']['compiler'],'xgcc_sha256':per['build']['xgcc_sha256'],'cc1_sha256':per['build']['cc1_sha256'],'common_kernel_flags':per['build']['common_kernel_flags'],'role_flags':per['build']['role_flags']}
v2['correctness']['role_sets']['s122']=list(roles); v2['correctness']['full_array_fnv1a64_by_kernel']['s122']='b0d10c9641df0f09'
for r in roles:v2['variants']['s122_'+r]={'path':f'programs/s122/{r}/program','elf_sha256':per['variants'][r]['elf_sha256'],'role':r,'kernel':'s122','selector':'s122'}
manifest_path=M/'tsvc-original-portable-batch-v2.json'; manifest_path.write_text(json.dumps(v2,indent=2)+'\n')
if B.exists(): raise SystemExit('refusing to overwrite existing v2 bundle')
old=Path('/scratch/trazzaque/Corey/tsvc-original-portable-batch-v1-20261205/bundle'); B.mkdir(parents=True)
for name in v1['variants'].values():
 d=B/name['path']; d.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(old/name['path'],d)
for r in roles:
 d=B/f'programs/s122/{r}/program'; d.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(O/f'tsvc-original-s122-{r}',d)
(B/'manifest.json').write_text(json.dumps(v2,indent=2)+'\n')
print(json.dumps({'source_function_sha256':up_hash,'single_manifest_sha256':sha(per_path),'batch_manifest_sha256':sha(manifest_path),'bundle_manifest_sha256':sha(B/'manifest.json'),'variants':len(v2['variants']),'kernel_vector_insns':{r:per['codegen'][r]['vector_mnemonics_in_kernel_function'] for r in roles},'bundle':str(B)},indent=2))

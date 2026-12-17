from __future__ import annotations
import hashlib,json,sys
from pathlib import Path
sys.path.insert(0,'/tmp/saturn-canonical')
from examples.rocket_cost_model.saturn_structural_proposer import codex_structural_draft,load_supplemental_evidence,make_record
from examples.rocket_cost_model.saturn_structural_proposal import load_record
repo=Path('/tmp/saturn-canonical')
base=Path('examples/rocket_cost_model/hardware_review/characterization/indexed-lowering-scope-20261206')
manifest=base/'chia-cross-mechanism-feedback-round11-20261206.json'
seed_path=repo/'examples/rocket_cost_model/hardware_review/characterization/indexed-lowering-scope-20261206/saturn-structural-proposals/saturn-proposal-20261206t161805z-34f721fc.json'
seed=load_record(seed_path)
supp,artifacts,bindings=load_supplemental_evidence(manifest)
packet={
 'goal':'Continue the substantive Saturn GCC cost-model optimization loop. Round10 segmented NF2 group aggregation was implemented in an isolated private GCC clone and rebuilt cleanly. It changed exactly two s127 vector_store trace records from total 4 to 3 while retaining both base charges, but full portable-TSVC assembly and every s127 trip-count probe N=1,2,3,4,8,12,16,24,32,48,64 were byte-identical. Do not repeat or repackage this candidate. Use all measured/compiler evidence below to propose one substantive, actionable numerical or structural GCC cost-model improvement with a predicted decision/codegen boundary. Prefer a mechanism that has evidence across more than one case and explain how negative results and regressions constrain it. Do not propose another measurement-only study. If no defensible code-model change is supported, propose an exact small compiler-local sensitivity candidate tied to an actually reached TSVC cost consumer and state its falsification boundary; do not claim runtime improvement.',
 'fixed_target':seed['target'],'prior_proposal':seed,
 'prior_outcome':{'assessment':'cost-trace-changed-but-codegen-prediction-refuted-on-tested-s127-range','summary':'Aggregate NF2 surcharge accounting lowered s127 trace cost 4->3. Full TU and N=1..64 boundary assembly were byte-identical, with vector code present for N=3..64 and scalar for N=1,2. No unique candidate ELF exists; no hardware dispatch.'},
 'evidence_bindings':bindings,
 'supplemental_evidence':{'artifacts':artifacts,'bindings':bindings,'evidence_catalog':supp,'required_followup_evidence':[{'index':i,'evidence':e} for i,e in enumerate(supp)]},
 'allowed_mechanisms':['expected-width','active-vl','fp-arithmetic','integer-arithmetic','indexed-strided-memory','direct-strided-memory','contiguous-memory','segmented-memory','permutation','scalar-vector-transfer','reduction','loop-control','other'],
 'output_contract':{
  'fields':['prior_prediction_assessment','outcome_reasoning','mechanism','claim','evidence_indices','falsification_conditions','known_limits','intervention','prediction','rationale'],
  'prior_prediction_assessment':['confirmed','refuted','inconclusive'],
  'outcome_reasoning':'Explain specifically how the N=1..64 codegen-negative result changes the segmented-memory hypothesis.',
  'evidence_indices':'At least 3 distinct supplemental evidence indices, including the round10 local result and at least two independent prior mechanism records.',
  'intervention':{'kind':['structural','numeric'],'description':'Exact GCC hook/function or parameter and formula/change. Do not select measurement-only.','scope':['string'],'controls':['matched stock/parent, prior model, and negative controls'],'parameters':'For numeric changes, give exact baseline and candidate values and units.'},
  'prediction':{'cost_records':['exact GCC record expected to change'],'vectorizer_decision':'specific loops/trips expected to change or remain unchanged','code_generation':'observable assembly difference and falsification condition','performance_direction':['improve','regress','neutral','unknown']}
 }
}
model=json.loads((repo/'examples/rocket_cost_model/saturn_proposer_model.json').read_text())['model']
draft=codex_structural_draft(packet,model=model)
if not isinstance(draft,dict):raise TypeError('response is not an object')
if draft.get('prior_prediction_assessment') not in ('confirmed','refuted','inconclusive'):raise ValueError('bad prior assessment')
indices=draft.get('evidence_indices')
if not isinstance(indices,list) or len(set(indices))<3 or any(type(i)is not int or i<0 or i>=len(supp) for i in indices):raise ValueError('missing evidence citations')
assessment=draft.pop('prior_prediction_assessment'); reasoning=draft.pop('outcome_reasoning')
if not isinstance(reasoning,str) or len(reasoning.strip())<20:raise ValueError('missing outcome reasoning')
rec=make_record(seed,{'status':'round10-cost-change-did-not-move-tested-s127-codegen-boundary'},bindings,{**draft,'prior_prediction_assessment':assessment,'outcome_reasoning':reasoning},model,evidence_catalog=supp,minimum_evidence_index=0,outcome={'packet':packet['prior_outcome'],'packet_sha256':hashlib.sha256(json.dumps(packet['prior_outcome'],sort_keys=True,separators=(',',':')).encode()).hexdigest(),'assessment':assessment,'reasoning':reasoning})
outdir=repo/base/'saturn-structural-proposals';outdir.mkdir(mode=0o700,parents=True,exist_ok=True)
out=outdir/(rec['proposal_id']+'.json');out.write_text(json.dumps(rec,indent=2,sort_keys=True)+'\n')
print(json.dumps({'proposal_path':str(out),'proposal_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'proposal':rec},indent=2))

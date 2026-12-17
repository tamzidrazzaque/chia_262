from __future__ import annotations
import hashlib,json,sys
from pathlib import Path
sys.path.insert(0,'/tmp/saturn-canonical')
from examples.rocket_cost_model.saturn_structural_proposer import codex_structural_draft,load_supplemental_evidence,make_record
from examples.rocket_cost_model.saturn_structural_proposal import load_record
repo=Path('/tmp/saturn-canonical')
base=Path('examples/rocket_cost_model/hardware_review/characterization/indexed-lowering-scope-20261206')
manifest=base/'chia-cross-mechanism-feedback-round10-20261206.json'
seed_path=repo/'examples/rocket_cost_model/hardware_review/characterization/saturn-proposal-20261206t160101z-dd5a9f5c.json'
seed=load_record(seed_path)
supp,artifacts,bindings=load_supplemental_evidence(manifest)
packet={
 'goal':'Assess the prior indexed generic gather/scatter scope hypothesis using the full original portable TSVC reach screen. It was not reached in that compile, so do not repeat it or propose another measurement-only study. From the concrete newly reached s127 NF2 segmented-store trace and existing Saturn segmenter evidence, propose one actionable, falsifiable structural or numeric GCC cost-model candidate if justified. The proposal must identify an exact GCC record consumer, preserve ordinary memory base costs, avoid double counting, and state one compiler-local sensitivity/codegen boundary test plus controls. Do not claim calibrated cycle units from handshake counts.',
 'fixed_target':seed['target'],
 'prior_proposal':seed,
 'prior_outcome':{'assessment':'refuted-for-this-corpus','summary':'No vector_gather_load or vector_scatter_store cost record occurs in the full original portable TSVC TU dump under the fixed compiler/flags. Native indexed and direct-strided records are present. This falsifies round9 reachability in this corpus, not for every GCC client.'},
 'evidence_bindings':bindings,
 'supplemental_evidence':{'artifacts':artifacts,'bindings':bindings,'evidence_catalog':supp,'required_followup_evidence':[{'index':i,'evidence':e} for i,e in enumerate(supp)]},
 'allowed_mechanisms':['expected-width','active-vl','fp-arithmetic','integer-arithmetic','indexed-strided-memory','direct-strided-memory','contiguous-memory','segmented-memory','permutation','scalar-vector-transfer','reduction','other'],
 'output_contract':{
  'fields':['prior_prediction_assessment','outcome_reasoning','mechanism','claim','evidence_indices','falsification_conditions','known_limits','intervention','prediction','rationale'],
  'prior_prediction_assessment':['confirmed','refuted','inconclusive'],
  'outcome_reasoning':'Path-free explanation of how the reach screen changes the prior hypothesis.',
  'evidence_indices':'At least two distinct indices into supplemental_evidence.required_followup_evidence; cite new reach and s127 trace.',
  'intervention':{'kind':['structural','numeric','measurement-only'],'description':'string','scope':['string'],'controls':['string'],'parameters':'for numeric, exact {name,baseline,candidate,justification} entries'},
  'prediction':{'cost_records':['string'],'vectorizer_decision':'string','code_generation':'string','performance_direction':['improve','regress','neutral','unknown']}
 }
}
model=json.loads((repo/'examples/rocket_cost_model/saturn_proposer_model.json').read_text())['model']
draft=codex_structural_draft(packet,model=model)
if not isinstance(draft,dict):raise TypeError('response is not an object')
if draft.get('prior_prediction_assessment') not in ('confirmed','refuted','inconclusive'):raise ValueError('bad prior assessment')
indices=draft.get('evidence_indices')
if not isinstance(indices,list) or len(set(indices))<2 or any(type(i)is not int or i<0 or i>=len(supp) for i in indices):raise ValueError('missing new evidence citations')
assessment=draft.pop('prior_prediction_assessment'); reasoning=draft.pop('outcome_reasoning')
if not isinstance(reasoning,str) or len(reasoning.strip())<20:raise ValueError('missing outcome reasoning')
rec=make_record(seed,{'status':'round9-generic-category-not-reached-in-full-portable-TSVC'},bindings,{**draft,'prior_prediction_assessment':assessment,'outcome_reasoning':reasoning},model,evidence_catalog=supp,minimum_evidence_index=0,outcome={'packet':packet['prior_outcome'],'packet_sha256':hashlib.sha256(json.dumps(packet['prior_outcome'],sort_keys=True,separators=(',',':')).encode()).hexdigest(),'assessment':assessment,'reasoning':reasoning})
outdir=repo/base/'saturn-structural-proposals';outdir.mkdir(mode=0o700,parents=True,exist_ok=True)
out=outdir/(rec['proposal_id']+'.json');out.write_text(json.dumps(rec,indent=2,sort_keys=True)+'\n')
print(json.dumps({'proposal_path':str(out),'proposal_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'proposal':rec},indent=2))

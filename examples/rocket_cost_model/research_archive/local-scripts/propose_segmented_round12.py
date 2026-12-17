from __future__ import annotations
import hashlib,json,sys
from pathlib import Path
sys.path.insert(0,'/tmp/saturn-canonical')
from examples.rocket_cost_model.saturn_structural_proposer import codex_structural_draft,load_supplemental_evidence,make_record
from examples.rocket_cost_model.saturn_structural_proposal import load_record
repo=Path('/tmp/saturn-canonical')
base=Path('examples/rocket_cost_model/hardware_review/characterization/indexed-lowering-scope-20261206')
manifest=base/'chia-cross-mechanism-feedback-round12-20261206.json'
seed=load_record(repo/'examples/rocket_cost_model/hardware_review/characterization/indexed-lowering-scope-20261206/saturn-structural-proposals/saturn-proposal-20261206t164412z-6dff027d.json')
supp,artifacts,bindings=load_supplemental_evidence(manifest)
packet={
 'goal':'Produce a new substantive CHIA cost-model proposal based on independent mechanisms, not another direct-strided request/trip threshold. The exact request=2 for known trip<=16 was implemented previously (proposal saturn-proposal-20261205t231845z-0b6f835a) and round11 duplicated it despite the packet. Treat round11 as a rejected duplicate. The round10 segmented NF2 candidate also changed cost records without changing codegen. Now use integer DIV/REM and reduction evidence to identify a genuinely new, reached GCC profitability consumer where hardware data supports a numerical or structural change. You may propose arithmetic, reduction, vector width/LMUL/DLEN, or loop-control; do not select memory. State exact GCC files/functions/records, baseline and candidate formula/parameter, predicted compiler decision boundary, unaffected controls, and falsification. Avoid hardware handshake-to-cost conversions and do not claim unmeasured performance. If evidence cannot justify a change, explicitly state that and give a minimal source-level sensitivity test that would decide it, but do not repeat already completed tests.',
 'fixed_target':seed['target'],'prior_proposal':seed,
 'prior_outcome':{'assessment':'round11-refuted-as-duplicate','summary':'Round11 repeated the exact existing direct-strided request=2 for known trip<=16 candidate. It is preserved but rejected; prior local codegen and exploratory target feedback are already available. The segmented group-cost candidate is also codegen-negative on s127 N1..64. A new proposal must choose a different mechanism.'},
 'evidence_bindings':bindings,
 'supplemental_evidence':{'artifacts':artifacts,'bindings':bindings,'evidence_catalog':supp,'required_followup_evidence':[{'index':i,'evidence':e} for i,e in enumerate(supp)]},
 'allowed_mechanisms':['integer-arithmetic','reduction','expected-width','active-vl','fp-arithmetic','loop-control','other'],
 'output_contract':{
  'fields':['prior_prediction_assessment','outcome_reasoning','mechanism','claim','evidence_indices','falsification_conditions','known_limits','intervention','prediction','rationale'],
  'prior_prediction_assessment':['confirmed','refuted','inconclusive'],
  'outcome_reasoning':'Explicitly identify round11 as a duplicate and explain how the negative segmented-codegen screen narrows the search.',
  'evidence_indices':'At least 3 distinct evidence indices, including the negative segmented result and at least two distinct non-memory mechanism records.',
  'intervention':{'kind':['structural','numeric'],'description':'Concrete GCC implementation and exact equation/parameter; must not be direct-strided or other memory request tuning.','scope':['string'],'controls':['string'],'parameters':'numeric changes specify exact baseline and candidate values, in GCC cost units or named parameter units.'},
  'prediction':{'cost_records':['exact GCC record'], 'vectorizer_decision':'specific kernel/trip boundary','code_generation':'observable asm or cost-trace change and falsification','performance_direction':['improve','regress','neutral','unknown']}
 }
}
model=json.loads((repo/'examples/rocket_cost_model/saturn_proposer_model.json').read_text())['model']
draft=codex_structural_draft(packet,model=model)
Path('/scratch/trazzaque/Corey/chia-segment-round12-raw-draft.json').write_text(json.dumps(draft,indent=2,sort_keys=True)+'\n')
if not isinstance(draft,dict):raise TypeError('response is not an object')
if draft.get('prior_prediction_assessment') not in ('confirmed','refuted','inconclusive'):raise ValueError('bad prior assessment')
indices=draft.get('evidence_indices')
if not isinstance(indices,list) or len(set(indices))<3 or any(type(i)is not int or i<0 or i>=len(supp) for i in indices):raise ValueError('missing evidence citations')
assessment=draft.pop('prior_prediction_assessment');reasoning=draft.pop('outcome_reasoning')
if not isinstance(reasoning,str) or len(reasoning.strip())<20:raise ValueError('missing outcome reasoning')
rec=make_record(seed,{'status':'round11-duplicate-rejected; round10-segmented-codegen-hypothesis-not-confirmed'},bindings,{**draft,'prior_prediction_assessment':assessment,'outcome_reasoning':reasoning},model,evidence_catalog=supp,minimum_evidence_index=0,outcome={'packet':packet['prior_outcome'],'packet_sha256':hashlib.sha256(json.dumps(packet['prior_outcome'],sort_keys=True,separators=(',',':')).encode()).hexdigest(),'assessment':assessment,'reasoning':reasoning})
outdir=repo/base/'saturn-structural-proposals';outdir.mkdir(mode=0o700,parents=True,exist_ok=True)
out=outdir/(rec['proposal_id']+'.json');out.write_text(json.dumps(rec,indent=2,sort_keys=True)+'\n')
print(json.dumps({'proposal_path':str(out),'proposal_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'proposal':rec},indent=2))

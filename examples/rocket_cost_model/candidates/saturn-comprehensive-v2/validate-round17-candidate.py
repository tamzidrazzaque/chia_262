"""Validate the round17 full-beat-service candidate without mutating V2 V1 artifacts."""
from __future__ import annotations
import hashlib, importlib.util, json
from pathlib import Path
HERE=Path(__file__).resolve().parent
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def load_module(path,name):
 spec=importlib.util.spec_from_file_location(name,path)
 if spec is None or spec.loader is None: raise ValueError(f"cannot load {path}")
 mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod
def validate(repo:Path):
 # Validate frozen V2 exactly as before.
 original=load_module(HERE/'validate_model.py','saturn_v2_original_validator')
 original.validate(repo)
 sm=json.loads((HERE/'source-manifest-round17-candidate.json').read_text())
 base=HERE/'source-manifest.json'
 if sm.get('candidate_parent_source_manifest_sha256') != sha(base): raise ValueError('candidate parent source manifest binding is stale')
 ext=sm['extensions'][-1]; patch=HERE/ext['patch']
 if sha(patch)!=ext['patch_sha256']: raise ValueError('candidate patch digest mismatch')
 for rec in sm['extension_source_files'][-2:]:
  if len(rec.get('after_sha256',''))!=64: raise ValueError('malformed candidate source hash')
 prof=load_module(HERE/'profile.py','saturn_v2_round17_profile')
 value=prof.load(HERE/'profiles/contiguous-store-beat-service-4.json')
 if value['coefficients']['contiguous_store_beat_service']!=4 or value['coefficients']['contiguous_store_extra_beat']!=0:
  raise ValueError('candidate profile is not isolated to full store beat service')
 model=json.loads((HERE/'model-round17-candidate.json').read_text())
 if model.get('model_id')!='saturn-comprehensive-v2-round17-beat-service-candidate' or model.get('status') not in {'experimental-candidate-not-built-yet','experimental-formula-built-in-comprehensive-profile; isolated round17 profile and target evaluation pending'}: raise ValueError('candidate model identity/status mismatch')
 return model
if __name__=='__main__':
 print(validate(HERE.parents[3]))
 print('round17 candidate manifest, patch, and profile validated')

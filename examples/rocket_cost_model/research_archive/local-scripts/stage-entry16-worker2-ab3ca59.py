from pathlib import Path
import json
from examples.rocket_cost_model.microbench.generic_c_lane_v1 import adapter
base=Path('/home/ubuntu/cs262_compiler/saturn-spec-lane')
bundle=base/'incoming/direct-strided-entry16-eval-v1-ab3ca59'
expected='164e486a5fe0c841dc06b506480b99c83a7ec4e1a73ad66d2a865f6366d27547'
assert adapter.verify_bundle(bundle)['manifest_sha256']==expected
out=base/'staging/direct-strided-entry16-eval-v1-worker2-sample001-ab3ca59'
result=adapter.stage(bundle,base/'platform-lock-worker2-s31111-sample001-v2.json',out,sample=1)
plan=adapter.verify_stage(out)
print(json.dumps({'path':str(out),'image_id':plan['image_id'],'name':plan['name'],'plan_sha256':adapter.sha256(out/'plan.json'),'descriptor_sha256':adapter.sha256(out/'workload.json'),'worker_id':plan['worker_id'],'identity':plan['identity'],'bundle':plan['bundle'],'overlay_sha256':plan['overlay_sha256'],'runtime_sha256':plan['runtime_sha256'],'result':result},sort_keys=True))

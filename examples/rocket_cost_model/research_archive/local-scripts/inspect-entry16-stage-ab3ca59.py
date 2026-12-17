from pathlib import Path
import json
from examples.rocket_cost_model.microbench.generic_c_lane_v1 import adapter
base = Path('/home/ubuntu/cs262_compiler/saturn-spec-lane/staging')
for out in sorted(base.glob('direct-strided-entry16-eval-v1-*ab3ca59')):
    plan = adapter.verify_stage(out)
    print(json.dumps({'path':str(out),'plan_keys':sorted(plan),'identity':plan.get('identity'),'image_id':plan.get('image_id'),'name':plan.get('name'),'manifest':plan.get('bundle'),'manifest_sha':plan.get('manifest_sha256'),'elf_sha':plan.get('elf_sha256'),'plan_sha256':adapter.sha256(out/'plan.json'),'descriptor_sha256':adapter.sha256(out/'workload.json')},sort_keys=True))

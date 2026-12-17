from pathlib import Path
import json
from examples.rocket_cost_model.microbench.generic_c_lane_v1 import adapter
base = Path('/home/ubuntu/cs262_compiler/saturn-spec-lane')
bundle = base / 'incoming/direct-strided-entry16-eval-v1-ab3ca59'
assert adapter.verify_bundle(bundle)['manifest_sha256'] == '164e486a5fe0c841dc06b506480b99c83a7ec4e1a73ad66d2a865f6366d27547'
for label, lock, sample in (
    ('worker1', 'platform-lock-worker1-isolated-20261202.json', 0),
    ('worker2', 'platform-lock-worker2-s31111-sample001-v2.json', 1),
):
    out = base / 'staging' / f'direct-strided-entry16-eval-v1-{label}-sample{sample:03d}-ab3ca59'
    result = adapter.stage(bundle, base / lock, out, sample=sample)
    plan = adapter.verify_stage(out)
    print(json.dumps({
        'worker_label': label, 'path': str(out), 'image_id': plan['image_id'],
        'name': plan['name'], 'plan_sha256': adapter.sha256(out / 'plan.json'),
        'descriptor_sha256': adapter.sha256(out / 'workload.json'),
        'worker_id': plan['worker_id'], 'manifest_sha256': plan['manifest_sha256'],
        'elf_sha256': plan['elf_sha256'], 'result': result,
    }, sort_keys=True))

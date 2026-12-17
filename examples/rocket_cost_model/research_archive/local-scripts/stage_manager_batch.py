import json
import sys
from pathlib import Path
sys.path.insert(0, '/tmp/saturn-generic-adapter-d1217-20261205')
from examples.rocket_cost_model.microbench.generic_c_lane_v1 import adapter
bundle, platform, output = map(Path, sys.argv[1:])
if output.exists():
    raise SystemExit('stage output already exists')
receipt = adapter.verify_bundle(bundle)
plan = adapter.stage(bundle, platform, output, sample=1,
                     image_build_mode='locked-rootfs-overlay-v1')
verified = adapter.verify_stage(output)
print(json.dumps({
    'status': 'stage-only-verified',
    'workload_id': verified['identity']['workload_id'],
    'sample': verified['identity']['sample'],
    'name': verified['name'],
    'image_id': verified['image_id'],
    'plan_sha256': adapter.sha256(output / 'plan.json'),
    'manifest_sha256': receipt['manifest_sha256'],
    'worker_id': verified['worker_id'],
    'platform_sha256': verified['platform_sha256'],
    'expected_bootbinary_sha256': verified['expected_bootbinary_sha256'],
    'locked_base_rootfs_sha256': verified['locked_base_rootfs_sha256'],
    'firesim_dir': verified['firesim_dir'],
    'image_build_mode': verified['image_build_mode'],
}, sort_keys=True))

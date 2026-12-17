import json
import sys
from pathlib import Path
sys.path.insert(0, '/tmp/saturn-generic-adapter-d1217-20261205')
from examples.rocket_cost_model.microbench.generic_c_lane_v1 import adapter
stage, platform = map(Path, sys.argv[1:])
plan = adapter.verify_stage(stage)
site = adapter.verify_platform(platform, allowed_workload=adapter.stage_workload_allowlist(
    plan['identity']['workload_id'], plan['name']))
image = adapter._strict_json(stage / 'image-receipt.json')
verified = adapter.verify_image(stage, Path(image['rootfs']), Path(image['bootbinary']))
adapter.validate_image_receipt_construction(image, verified, plan, stage, site)
print(json.dumps({
    'status': 'image-verified',
    'workload_id': plan['identity']['workload_id'],
    'image_id': plan['image_id'],
    'plan_sha256': adapter.sha256(stage / 'plan.json'),
    'manifest_sha256': plan['bundle']['manifest_sha256'],
    'rootfs_sha256': verified['rootfs_sha256'],
    'bootbinary_sha256': verified['bootbinary_sha256'],
    'locked_base_rootfs_sha256': plan['locked_base_rootfs_sha256'],
    'base_rootfs_sha256_after': image['construction']['base_rootfs_sha256_after'],
    'task_dependencies': image['construction']['action_graph']['target_task_dependencies'],
    'accepted_base_is_input_only': image['construction']['action_graph']['accepted_base_is_input_only'],
    'accepted_base_is_build_target': image['construction']['action_graph']['accepted_base_is_build_target'],
    'protected_platform_artifacts_verified': True,
}, sort_keys=True))

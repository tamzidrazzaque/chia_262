#!/usr/bin/env bash
set -euo pipefail
ORIGINAL_FS=/home/ubuntu/cs262_compiler/chipyard-saturn-19a07f6/sims/firesim
PINNED_FS=/home/ubuntu/cs262_compiler/saturn-spec-lane/worker1-pinned-isolated-20261202/sims/firesim
STAGE=/home/ubuntu/cs262_compiler/saturn-spec-lane/staging/tsvc-original-portable-batch-v2-worker1-sample001-20261205
PLATFORM=/home/ubuntu/cs262_compiler/saturn-spec-lane/platform-lock-worker1-isolated-20261202.json
NAME=saturn-generic-c-076c6e62b68c8af9e421caf7
cd "$ORIGINAL_FS"
set +u
source "$ORIGINAL_FS/sourceme-manager.sh" --skip-ssh-setup
set -euo pipefail
export FS_DIR="$PINNED_FS"
export CL_DIR="$PINNED_FS/platforms/f2/aws-fpga-firesim-f2/hdk/cl/developer_designs/cl_firesim"
export FIRESIM_DIR="$PINNED_FS"
export MARSHAL_FIRESIM_DIR="$PINNED_FS"
PATH=${PATH//"$ORIGINAL_FS"/"$PINNED_FS"}
export PATH
[[ "$FS_DIR" == "$PINNED_FS" && "$FIRESIM_DIR" == "$PINNED_FS" && "$MARSHAL_FIRESIM_DIR" == "$PINNED_FS" ]]
case ":$PATH:" in *:"$ORIGINAL_FS"*) echo 'original FireSim path remains in PATH' >&2; exit 9;; esac
WORKLOADS="$PINNED_FS/deploy/workloads"
test ! -e "$WORKLOADS/$NAME.json"
test ! -e "$WORKLOADS/$NAME"
FM_ROOT=$(python3 - "$PLATFORM" <<'PY'
import json, sys
from pathlib import Path
site=json.loads(Path(sys.argv[1]).read_text())
print(Path(site['artifacts']['base_rootfs']['path']).resolve().parents[3])
PY
)
FM_PY=/home/ubuntu/cs262_compiler/chipyard-saturn-19a07f6/.conda-env/bin/python3
test -x "$FM_PY"
"$FM_PY" "$FM_ROOT/marshal" install "$STAGE/workload.json"
PYTHONPATH=/tmp/saturn-generic-adapter-d1217-20261205 \
  "$FM_PY" - "$STAGE" "$PLATFORM" <<'PY'
import json, sys
from pathlib import Path
sys.path.insert(0, '/tmp/saturn-generic-adapter-d1217-20261205')
from examples.rocket_cost_model.microbench.generic_c_lane_v1 import adapter
from examples.rocket_cost_model.saturn_spec.platform import preflight
stage, platform = map(Path, sys.argv[1:])
plan = adapter.verify_stage(stage)
receipt = adapter.bind_installed_generic_descriptor(stage)
site = adapter.verify_platform(platform, allowed_workload=adapter.stage_workload_allowlist(
    plan['identity']['workload_id'], plan['name']))
image = adapter._strict_json(stage / 'image-receipt.json')
verified = adapter.verify_image(stage, Path(image['rootfs']), Path(image['bootbinary']))
adapter.validate_image_receipt_construction(image, verified, plan, stage, site)
if receipt['image_id'] != plan['image_id']:
    raise ValueError('descriptor artifact receipt has wrong image')
value = preflight(platform, allowed_workload=adapter.stage_workload_allowlist(
    plan['identity']['workload_id'], plan['name']))
preflight_path = stage / 'preflight.json'
if preflight_path.exists():
    raise SystemExit('preflight receipt path already exists')
preflight_path.write_text(json.dumps(value, indent=2) + '\n')
print(json.dumps({
    'status': 'descriptor-bound-and-fresh-preflight-passed',
    'workload_id': plan['identity']['workload_id'],
    'image_id': plan['image_id'],
    'plan_sha256': adapter.sha256(stage / 'plan.json'),
    'image_receipt_sha256': adapter.sha256(stage / 'image-receipt.json'),
    'descriptor_artifact_receipt_sha256': adapter.sha256(stage / 'descriptor-artifact-paths.json'),
    'preflight_sha256': adapter.sha256(preflight_path),
    'worker': value['worker'],
    'rootfs_sha256': image['rootfs_sha256'],
    'bootbinary_sha256': image['bootbinary_sha256'],
}, sort_keys=True))
PY

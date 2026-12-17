#!/usr/bin/env bash
set -euo pipefail
ORIGINAL_FS=/home/ubuntu/cs262_compiler/chipyard-saturn-19a07f6/sims/firesim
PINNED_FS=/home/ubuntu/cs262_compiler/saturn-spec-lane/worker1-pinned-isolated-20261202/sims/firesim
STAGE=/home/ubuntu/cs262_compiler/saturn-spec-lane/staging/tsvc-original-portable-batch-v2-worker1-sample001-20261205
PLATFORM=/home/ubuntu/cs262_compiler/saturn-spec-lane/platform-lock-worker1-isolated-20261202.json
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
[[ "$FS_DIR" == "$PINNED_FS" ]]
[[ "$CL_DIR" == "$PINNED_FS/platforms/f2/aws-fpga-firesim-f2/hdk/cl/developer_designs/cl_firesim" ]]
[[ "$FIRESIM_DIR" == "$PINNED_FS" ]]
[[ "$MARSHAL_FIRESIM_DIR" == "$PINNED_FS" ]]
case ":$PATH:" in *:"$ORIGINAL_FS"*) echo 'original FireSim path remains in PATH' >&2; exit 9;; esac
FM_ROOT=$(python3 - "$PLATFORM" <<'PY'
import json, sys
from pathlib import Path
site=json.loads(Path(sys.argv[1]).read_text())
print(Path(site['artifacts']['base_rootfs']['path']).resolve().parents[3])
PY
)
FM_PY=/home/ubuntu/cs262_compiler/chipyard-saturn-19a07f6/.conda-env/bin/python3
test -x "$FM_PY"
PYTHONPATH=/tmp/saturn-generic-adapter-d1217-20261205 \
  "$FM_PY" -m examples.rocket_cost_model.microbench.generic_c_lane_v1.locked_rootfs_image \
  --stage "$STAGE" --plan-only

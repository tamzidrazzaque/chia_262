#!/usr/bin/env bash
set -euo pipefail
ORIGINAL_FS=/home/ubuntu/cs262_compiler/chipyard-saturn-19a07f6/sims/firesim
PINNED_FS=/home/ubuntu/cs262_compiler/saturn-spec-lane/worker1-pinned-isolated-20261202/sims/firesim
STAGE=/home/ubuntu/cs262_compiler/saturn-spec-lane/staging/tsvc-original-portable-batch-v2-worker1-sample001-20261205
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
FM_PY=/home/ubuntu/cs262_compiler/chipyard-saturn-19a07f6/.conda-env/bin/python3
test -x "$FM_PY"
exec "$FM_PY" "$STAGE/native-manager-staged.py" infrasetup

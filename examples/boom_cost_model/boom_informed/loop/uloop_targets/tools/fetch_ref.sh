#!/bin/bash
# Extract READ-ONLY snapshots of the CHIA files our sources wrap into $1 (default ./.ref). Uses git show only; never touches
# the checkout's working tree. Output is regenerable and NOT repo-bound.
set -eu
CH=${CHIA_CHECKOUT:-/scratch/trazzaque/chia_262}
OUT=${1:-.ref}
mkdir -p "$OUT"
get() { mkdir -p "$OUT/$(dirname "$2")"; git -C "$CH" show "$1:$2" > "$OUT/$2"; }
for f in chia/chipyard/cost_model.py chia/chipyard/boom_model.py chia/chipyard/tuning_search.py chia/chipyard/measurements.py \
         examples/boom_cost_model/adaptive_proposals.py examples/boom_cost_model/campaign_proposals.py \
         examples/boom_cost_model/pressure_proposals.py examples/boom_cost_model/cost_refinement_proposals.py; do get origin/main $f; done
S=origin/codex/saturn-cost-model-implementation
for f in examples/rocket_cost_model/vector_cost_model.py examples/rocket_cost_model/gcc_structural_patch.py \
         examples/rocket_cost_model/candidates/saturn-memory-cost-profile-v1/manifest.json \
         examples/rocket_cost_model/candidates/saturn-memory-cost-profile-v1/flattened-saturn-memory-cost-profile-v1.patch \
         examples/rocket_cost_model/candidates/saturn-int-divrem-cost-v1/saturn-int-divrem-cost-v1.patch; do get $S $f; done
echo "fetched into $OUT"

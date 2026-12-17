import json
import sys
from pathlib import Path
sys.path.insert(0, '/tmp/saturn-generic-adapter-d1217-20261205')
from examples.rocket_cost_model.microbench.generic_c_lane_v1 import adapter
print(json.dumps(adapter.verify_bundle(Path(sys.argv[1])), sort_keys=True))

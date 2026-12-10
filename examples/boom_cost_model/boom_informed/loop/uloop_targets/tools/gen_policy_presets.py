#!/usr/bin/env python3
"""Generate data/policy_presets.json (Anish's 159 growth presets -> existing GCC command-line options) and
data/corey_fields.json (Corey's Saturn vector/structural field lists) from the read-only snapshots in .ref.
Usage: gen_policy_presets.py REF_DIR OUT_DIR. The preset -> flag translation is the point: every preset is expressible
with existing GCC flags/params, so it is conventional-by-construction (novelty reference)."""
import importlib.util, json, sys
from pathlib import Path

ref, out = Path(sys.argv[1]), Path(sys.argv[2])


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


bm = load(ref / "chia/chipyard/boom_model.py", "boom_model_ref")


def opt_to_flag(key, value):
    if key.startswith("param_"):
        return f"--param={key[6:].replace('_', '-')}={value}"
    name = key[5:].replace("_", "-")
    if key == "flag_ira_region":
        return f"-fira-region={str(value).replace('IRA_REGION_', '').lower()}"
    if key == "flag_schedule_insns":
        return "-fschedule-insns" if value else "-fno-schedule-insns"
    return f"-f{name}" if value else f"-fno-{name}"


presets = {}
for name, growth in bm.GROWTH_PRESETS.items():
    opts = []
    if growth is not None:
        opts += [("param_max_completely_peeled_insns", growth[0]), ("param_unroll_jam_max_unroll", growth[1])]
    opts += list(bm.EXTRA_POLICY_DEFAULTS.get(name, {}).items())
    presets[name] = [opt_to_flag(k, v) for k, v in opts]
data = {"source": "origin/main chia/chipyard/boom_model.py GROWTH_PRESETS + EXTRA_POLICY_DEFAULTS",
        "pressure": {"0": [], "1": ["-fsched-pressure", "--param=sched-pressure-algorithm=1"],
                     "2": ["-fsched-pressure", "--param=sched-pressure-algorithm=2"]},
        "ira_loop_pressure": {"false": [], "true": ["-fira-loop-pressure"]},
        "growth": presets}
(out / "policy_presets.json").write_text(json.dumps(data, indent=1, sort_keys=True) + "\n")
print("presets:", len(presets))

vm = load(ref / "examples/rocket_cost_model/vector_cost_model.py", "vcm_ref") if False else None

#!/usr/bin/env python3
"""selector.py [characteristics.json]: deterministic per-benchmark selector for the combined compiler (U2 family). Contains no SPEC material and reads NO F2 data.
Decides, from measurable characteristics (collect.py), which of {LTO, condinc/lop0 TU gate, C3 function placement, runtime-unroll veto} to enable.
Thresholds were registered in log.md (2026-12-09 ~13:10 and ~13:35) BEFORE any characteristic value was computed; do not tune them to F2 outcomes.
  LTO   : -flto links AND validates AND test-input icount(lto)/icount(stock) <= LTO_MAX_RATIO
  CI    : test-input icount(U2gfs)/icount(U1) <= CI_MAX_RATIO  (else every TU keeps its U1 object)
  PLC   : v1: fp99 > ICACHE_BYTES;  v2: model MPKI saving >= PLC_MIN_MPKI;  both only if >1 object file and LTO not selected
  RU    : veto ON unless runtime-unroll instruction saving 1-icount(F)/icount(U1) >= RU_MIN_SAVING   (F = no-veto tune, U1 = veto tune)
Missing characteristic -> decision 'unknown' (the selector never guesses)."""
import json, sys
LTO_MAX_RATIO = 0.95; CI_MAX_RATIO = 0.99; ICACHE_BYTES = 32 * 1024; PLC_MIN_MPKI = 0.5; RU_MIN_SAVING = 0.02
ICACHE_MISS_CYCLES = 20; MODEL_IPC0 = 2.0; MISS_CYCLES = 16; MODEL_MIN_GAIN = 0.02   # R-RU2 / R-CI2 (registered 13:45, post-hoc candidates)
def ratio(a, b): return None if (a is None or b is None or b == 0) else a / b
def decide(c):
    t = c["icount_test"]; d = {}
    r = ratio(t["p7lto"], t["p7stock"]); d["lto_ratio"] = r
    d["LTO"] = "off" if (not c["lto_links"] or not c["lto_validates"]) else ("unknown" if r is None else ("on" if r <= LTO_MAX_RATIO else "off"))
    r = ratio(t["p9U2gfs"], t["p9U1"]); d["ci_ratio"] = r
    d["CI"] = "unknown" if r is None else ("on" if r <= CI_MAX_RATIO else "off")
    d["ci_converted_tus"] = f'{c["gate"]["converted_tus"]}/{c["gate"]["n_objects"]}'
    s = None if (t["p7F"] is None or t["p9U1"] is None) else 1 - t["p7F"] / t["p9U1"]; d["ru_saving"] = s
    d["RU_veto"] = "unknown" if s is None else ("off" if s >= RU_MIN_SAVING else "on")
    bp = c.get("bp_test", {})
    mc = lambda l: None if l not in bp else bp[l]["icount"] / MODEL_IPC0 + MISS_CYCLES * bp[l]["tage_miss"]
    r = ratio(mc("p7F"), mc("p9U1")); d["ru2_model_ratio_F_over_U1"] = r
    d["RU2_veto"] = "unknown" if r is None else ("off" if r <= 1 - MODEL_MIN_GAIN else "on")
    r = ratio(mc("p9U2gfs"), mc("p9U1")); d["ci2_model_ratio"] = r
    d["CI2"] = "unknown" if r is None else ("on" if r <= 1 - MODEL_MIN_GAIN else "off")
    pl = c["place"]; applicable = c["gate"]["n_objects"] > 1 and d["LTO"] != "on"
    d["fp99"] = None if pl is None else pl["fp99"]; d["mpki_saving"] = None if pl is None else pl["mpki_saving"]
    # standalone placement decision (ignores the LTO exclusion) for evaluation only
    if pl is not None and c["gate"]["n_objects"] > 1:
        d["PLC_v1_standalone"] = "on" if pl["fp99"] > ICACHE_BYTES else "off"; d["PLC_v2_standalone"] = "on" if pl["mpki_saving"] >= PLC_MIN_MPKI else "off"
    else: d["PLC_v1_standalone"] = d["PLC_v2_standalone"] = "n/a"
    if not applicable: d["PLC_v1"] = d["PLC_v2"] = "n/a"
    elif pl is None: d["PLC_v1"] = d["PLC_v2"] = "unknown"
    else:
        d["PLC_v1"] = "on" if pl["fp99"] > ICACHE_BYTES else "off"
        d["PLC_v2"] = "on" if pl["mpki_saving"] >= PLC_MIN_MPKI else "off"
    # v3 (post-hoc R-X tie-break between LTO and placement, same [model] currency)
    lto_b = None if d["lto_ratio"] is None else (1 - d["lto_ratio"]) / MODEL_IPC0
    plc_b = None if pl is None else pl["mpki_saving"] * ICACHE_MISS_CYCLES / 1000
    d["lto_benefit_cpi"] = lto_b; d["plc_benefit_cpi"] = plc_b
    lto_on = d["LTO"] == "on"; plc_on = d["PLC_v2_standalone"] == "on"
    d["v3_LTO"] = "on" if lto_on and not (plc_on and plc_b >= lto_b) else "off"
    d["v3_PLC"] = "on" if plc_on and not (lto_on and lto_b > plc_b) else "off"
    if c["gate"]["n_objects"] <= 1: d["v3_PLC"] = "n/a(1 object)" if plc_on else "off"
    return d
if __name__ == "__main__":
    H = "/scratch/trazzaque/SLICE/boom-research/p11-selector"
    ch = json.load(open(sys.argv[1] if len(sys.argv) > 1 else f"{H}/results/characteristics.json"))
    res = {b: decide(c) for b, c in ch.items()}
    json.dump(res, open(f"{H}/results/selector_decisions.json", "w"), indent=1)
    # build recipe (flags per benchmark): the selector's output is what a build would use
    with open(f"{H}/results/selector_recipe_v1.tsv", "w") as o:
        o.write("bench\ttune\tlto\tcondinc_gate\tc3_placement\n")
        for b, d in res.items():
            o.write(f"{b}\t-mtune=megaboom{'-ru' if d['RU_veto']=='on' else ''}\t{d['LTO']}\t{d['CI']}\t{d['PLC_v1']}\n")
    with open(f"{H}/results/selector_recipe_v3.tsv", "w") as o:
        o.write("bench\ttune\tlto\tcondinc_gate\tc3_placement\n")
        for b, d in res.items():
            o.write(f"{b}\t-mtune=megaboom{'-ru' if d['RU2_veto']=='on' else ''}\t{d['v3_LTO']}\t{d['CI2']}\t{d['v3_PLC']}\n")
    cols = ["LTO", "CI", "CI2", "PLC_v1", "PLC_v2", "RU_veto", "RU2_veto", "v3_LTO", "v3_PLC"]
    print("bench\t" + "\t".join(cols) + "\tlto_ratio\tci_ratio\tci2_ratio\tru_saving\tru2_ratio\tfp99\tmpki_saving\tci_tus")
    f = lambda x: "-" if x is None else (f"{x:.4f}" if isinstance(x, float) else str(x))
    for b, d in res.items():
        print(b + "\t" + "\t".join(d[k] for k in cols) + "\t" + "\t".join(f(d[k]) for k in ("lto_ratio", "ci_ratio", "ci2_model_ratio", "ru_saving", "ru2_model_ratio_F_over_U1", "fp99", "mpki_saving", "ci_converted_tus")))

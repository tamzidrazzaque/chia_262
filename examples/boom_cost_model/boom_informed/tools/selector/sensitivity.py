#!/usr/bin/env python3
"""sensitivity.py: which benchmarks flip when each registered threshold is moved (characteristics only, no F2). Writes results/sensitivity.txt"""
import json, sys
sys.path.insert(0, "/scratch/trazzaque/SLICE/boom-research/p11-selector/code")
import selector as S
H = "/scratch/trazzaque/SLICE/boom-research/p11-selector"
ch = json.load(open(f"{H}/results/characteristics.json"))
base = {b: S.decide(c) for b, c in ch.items()}
lines = []
def sweep(name, attr, vals, key):
    old = getattr(S, attr)
    for v in vals:
        setattr(S, attr, v)
        res = {b: S.decide(c) for b, c in ch.items()}
        on = [b.split(".")[1].split("_")[0] for b, d in res.items() if d[key] in ("on",)]
        lines.append(f"{name} {attr}={v}: {key}=on for {', '.join(on) or 'none'}")
    setattr(S, attr, old)
sweep("R-LTO", "LTO_MAX_RATIO", (0.90, 0.95, 0.98, 1.00), "LTO")
sweep("R-CI", "CI_MAX_RATIO", (0.97, 0.99, 0.995, 1.0), "CI")
sweep("R-PLC2", "PLC_MIN_MPKI", (0.1, 0.25, 0.5, 1.0, 2.0), "PLC_v2_standalone")
sweep("R-PLC1", "ICACHE_BYTES", (16 * 1024, 32 * 1024, 48 * 1024, 64 * 1024, 128 * 1024), "PLC_v1_standalone")
sweep("R-RU", "RU_MIN_SAVING", (0.01, 0.02, 0.03, 0.08), "RU_veto")   # note: here key==on means veto ON; shows which keep veto
sweep("R-RU2", "MODEL_MIN_GAIN", (0.0, 0.01, 0.02, 0.05), "RU2_veto")
sweep("R-CI2", "MODEL_MIN_GAIN", (0.0, 0.01, 0.02, 0.05), "CI2")
sweep("R-RU2", "MODEL_IPC0", (1.0, 1.5, 2.0, 3.0, 4.0), "RU2_veto")
sweep("R-RU2", "MISS_CYCLES", (10, 16, 20, 30), "RU2_veto")
sweep("R-CI2", "MODEL_IPC0", (1.0, 1.5, 2.0, 3.0, 4.0), "CI2")
open(f"{H}/results/sensitivity.txt", "w").write("\n".join(lines) + "\n"); print("\n".join(lines))

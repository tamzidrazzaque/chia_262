"""Assignment normalization / ids / random in-schema sampling shared by proposers and stages."""
from __future__ import annotations

import random
from typing import Any

from .config import ArchConfig, Knob, thaw
from .provenance.hashing import cand_id as _cand_id


def normalize(arch: ArchConfig, assignment: dict) -> dict:
    """Canonical delta-from-default form; pairs become lists; numbers keep their type."""
    d = arch.knobs.defaults()
    out = {}
    for k, v in assignment.items():
        v = thaw(v)
        if isinstance(v, tuple):
            v = list(v)
        if v != d.get(k):
            out[k] = v
    return dict(sorted(out.items()))


def make_cand_id(arch: ArchConfig, gcc_id: str, assignment: dict) -> str:
    return _cand_id(normalize(arch, assignment), gcc_id, arch.hash)


def sample_value(k: Knob, rng: random.Random) -> Any:
    def one():
        if k.type == "int":
            return rng.randint(int(k.range[0]), int(k.range[1]))
        if k.type == "float":
            return round(rng.uniform(k.range[0], k.range[1]), 4)
        if k.type == "bool":
            return rng.random() < 0.5
        if k.type == "enum":
            return rng.choice(list(k.choices))
        raise ValueError(f"cannot sample knob type {k.type}")
    return [one(), one()] if k.shape == "pair" else one()


def neighbors(k: Knob, cur: Any, rng: random.Random, frac: float = 0.25) -> list[Any]:
    """Bounded-delta moves around the anchor value (Anish adaptive-delta idea), type-aware."""
    def one(v):
        if k.type == "int":
            lo, hi = int(k.range[0]), int(k.range[1])
            step = max(1, int(round((hi - lo) * frac)))
            return sorted({min(hi, max(lo, v + step)), min(hi, max(lo, v - step)),
                           min(hi, max(lo, v * 2)), min(hi, max(lo, v // 2))} - {v})
        if k.type == "float":
            lo, hi = k.range
            step = (hi - lo) * frac
            return [round(min(hi, v + step), 4), round(max(lo, v - step), 4)]
        if k.type == "bool":
            return [not v]
        if k.type == "enum":
            return [c for c in k.choices if c != v]
        return []
    if k.shape == "pair":
        out = []
        for i in (0, 1):
            for nv in one(cur[i]):
                p = list(cur)
                p[i] = nv
                out.append(p)
        # moving both together is the common case (single vs double latency)
        for nv in one(cur[0]):
            out.append([nv, nv])
        return [list(x) for x in {tuple(x) for x in out}]
    return one(cur)

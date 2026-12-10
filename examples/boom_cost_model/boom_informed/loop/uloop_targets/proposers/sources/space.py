"""Knob-space utilities shared by candidate sources: enumerate valid values, neighbors, canonical assignment keys."""
from __future__ import annotations

import random
from typing import Any

from ...util import sha_obj


def canonical(assign: dict[str, Any], defaults: dict[str, Any]) -> dict[str, Any]:
    """Sparse form: only knobs that differ from the arch defaults."""
    return {k: v for k, v in sorted(assign.items()) if k in defaults and v != defaults[k]}


def key_of(assign: dict[str, Any], defaults: dict[str, Any]) -> str:
    return sha_obj(canonical(assign, defaults), 16)


def anchor_assignment(ctx) -> dict[str, Any]:
    a = ctx.anchor or {}
    return dict(a.get("assignment", a)) if isinstance(a, dict) else {}


def history_keys(ctx, defaults) -> set[str]:
    out = set()
    for h in ctx.history or []:
        if isinstance(h, dict) and "assignment" in h:
            out.add(key_of(h["assignment"], defaults))
    return out


def knob_by_id(ctx) -> dict[str, dict]:
    ks = ctx.knobs
    return {(k["id"] if isinstance(k, dict) else k.id): (k if isinstance(k, dict) else vars(k)) for k in ks}


def int_neighbors(cur: int, lo: int, hi: int, max_n: int = 6) -> list[int]:
    """Geometric + unit neighbours (bounded-delta moves around the anchor)."""
    c = {round(cur * 0.5), round(cur * 0.75), round(cur * 1.5), cur * 2, lo, hi}
    if cur <= 16:
        c |= {cur - 1, cur + 1}
    c = sorted(x for x in c if lo <= x <= hi and x != cur)
    c.sort(key=lambda x: (abs(x - cur) / max(cur, 1), x))
    return c[:max_n]


def neighbors(k: dict, cur: Any) -> list[Any]:
    t = k["type"]
    if t == "int":
        if k.get("shape") == "pair":
            lo, hi = k["range"]
            out = []
            for v in int_neighbors(cur[0], lo, hi):
                out.append([v, max(v, round(cur[1] * v / max(cur[0], 1)))] if k["id"] == "int_div" else [v, v])
            return [o for o in out if all(lo <= x <= hi for x in o)]
        return int_neighbors(cur, *k["range"])
    if t == "bool":
        return [not cur]
    if t == "enum":
        return [c for c in k["choices"] if not (type(c) is type(cur) and c == cur)]
    return []


def sample_value(k: dict, rng: random.Random) -> Any:
    t = k["type"]
    if t == "int":
        lo, hi = k["range"]
        if k.get("shape") == "pair":
            a = rng.randint(lo, min(hi, lo + (hi - lo) // 2))
            return [a, rng.randint(a, hi)] if k["id"] == "int_div" else [a, a]
        return rng.randint(lo, hi)
    if t == "bool":
        return rng.random() < 0.5
    if t == "enum":
        return rng.choice(k["choices"])
    raise ValueError(f"cannot sample {k['id']} ({t})")


def usable(k: dict, groups: set[str] | None = None, builds_ok: bool = True, mode: str | None = None) -> bool:
    if k.get("enabled") is False or k["type"] in ("map", "vector"):
        return False
    if groups and k["group"] not in groups:
        return False
    if not builds_ok and k["cost"]["builds_compiler"]:
        return False
    if k["cost"].get("not_yet_available"):
        return False
    if mode and k.get("mode") != mode:
        return False
    return True

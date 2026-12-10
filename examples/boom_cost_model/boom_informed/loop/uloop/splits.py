"""Search / holdout / final split hygiene (design sec 6)."""
from __future__ import annotations

from typing import Any, Sequence

from .interfaces import Measurement


def window_indices(n_windows: int, split: str) -> list[int]:
    """even windows are optimized on (search), odd windows are held out; final uses all."""
    if split == "search":
        return [i for i in range(n_windows) if i % 2 == 0]
    if split == "holdout":
        return [i for i in range(n_windows) if i % 2 == 1]
    if split == "final":
        return list(range(n_windows))
    raise ValueError(split)


def invocation_split(invocations: Sequence[Any]) -> dict[str, list]:
    """Multi-invocation benchmarks (gcc 3, perlbench 5, xz 2): even indices search, odd holdout.
    Single-invocation benchmarks only have a window holdout (weaker; the F2 full run is the real test)."""
    inv = list(invocations)
    if len(inv) <= 1:
        return {"search": inv, "holdout": [], "window_only": True}
    return {"search": inv[0::2], "holdout": inv[1::2], "window_only": False}


def input_ladder(arch) -> dict[str, list[str]]:
    ins = dict(arch.benchmarks.get("inputs", {})) if arch.benchmarks.get("inputs") else {}
    return {"search": list(_l(ins.get("search", ["train"]))),
            "holdout": list(_l(ins.get("holdout", ["train", "ref"]))),
            "final": list(_l(ins.get("final", ["train", "ref"])))}


def _l(x):
    return [x] if isinstance(x, str) else list(x)


def layout_seeds(arch, kind: str) -> tuple[int, ...]:
    n = int((arch.policy.get("layout_seeds") or {}).get(kind, 1))
    return tuple(range(n))


def strip_holdout(history: list[dict]) -> list[dict]:
    """Proposer-visible history: only search-split measurements; holdout/final never reach ProposalContext."""
    out = []
    for h in history:
        h = dict(h)
        h["measurements"] = [m for m in h.get("measurements", []) if m.get("split") == "search"]
        for k in ("holdout", "final", "final_eval"):
            h.pop(k, None)
        out.append(h)
    return out


def assert_search_only(ms: Sequence[Measurement], what: str = "decision") -> None:
    bad = [m.split for m in ms if m.split != "search"]
    if bad:
        from .provenance.store import HoldoutError
        raise HoldoutError(f"{what} may only read search-split measurements; saw {sorted(set(bad))}")


def default_final_plan(arch, bench: str, frozen: dict) -> list[dict]:
    """Held-out windows -> full train -> ref. Each step names the evaluator ROLE preference order."""
    override = arch.raw.get("final_plan")
    if override:
        from .config import thaw
        return [dict(thaw(st), seeds=tuple(st.get("seeds", ())), roles=list(st["roles"])) for st in override]
    seeds = layout_seeds(arch, "final")
    ladder = input_ladder(arch)
    plan = [{"name": "holdout_windows", "split": "holdout", "input": "train", "execution": "window-sampled",
             "protocol": "windows=odd", "roles": ["holdout", "search"], "seeds": ()}]
    plan.append({"name": "full_train", "split": "final", "input": "train", "execution": "full",
                 "protocol": "full", "roles": ["final"], "seeds": seeds})
    if "ref" in ladder["final"]:
        plan.append({"name": "full_ref", "split": "final", "input": "ref", "execution": "full",
                     "protocol": "full", "roles": ["final"], "seeds": seeds})
    return plan

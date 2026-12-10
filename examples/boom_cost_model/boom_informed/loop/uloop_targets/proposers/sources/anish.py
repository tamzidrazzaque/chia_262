"""AnishSource: Anish's parameter exploration as a CandidateSource over the knob schema.

What is Anish's (wrapped, not forked):  the bounded enumerated-axis discipline of adaptive_proposals / cost_refinement_proposals
(vary only enumerated axes around an incumbent, 2..12 choices per axis, first seed = unchanged incumbent, unique profiles) and the
tuning_search surrogate (inverse-distance regression on log speedup, diversity exploration until >= 8 distinct measured profiles)
imported from the read-only snapshot. The 159 policy presets are the `growth_budget` enum knob (already in the knob schema).
Everything Anish explores is CONVENTIONAL (cost-table and --param/-f policy); conventional=True."""
from __future__ import annotations

import math
import random
from typing import Any

from ..._compat import Proposal, ProposalContext
from ...edit import refs
from . import space

SOURCE_ID = "anish"
# Default enumerated axes (Anish-style bounded choices); arch knob ranges still apply.
DEFAULT_AXES = {
    "branch_cost": [3, 4, 6, 8, 12, 16], "memory_cost": [3, 5, 7, 9], "int_mul": [2, 3, 4, 6], "int_div": [6, 12, 20, 34, 40],
    "mem_gpr_load": [4, 6, 8, 12], "mem_gpr_store": [4, 6, 8], "move_gpr_load": [2, 4, 8], "move_gpr_store": [2, 4, 8],
    "issue_rate": [1, 2, 3, 4], "fmv_cost": [4, 8, 16],
}
POLICY_AXES = {"pressure_algorithm": [0, 1, 2], "ira_loop_pressure": [False, True],
               "growth_budget": ["default", "compact", "tight", "relaxed", "peel_only", "jam_only", "inline", "unroll", "inline_unroll"]}


def _to_anish_proposal(assign: dict, defaults: dict) -> dict:
    """our assignment -> the dict shape tuning_search.features() expects (costs + scheduling + tuning)."""
    full = {**defaults, **assign}
    base = refs.load("chia/chipyard/cost_model.py", "uloop_ref_cost_model").BASE_COSTS
    costs = {}
    for f, d in base.items():
        v = full.get(f, d)
        costs[f] = list(v) if isinstance(d, list) else v
        if isinstance(d, list):
            costs[f] = [min(max(x, 1), 64) for x in (v if isinstance(v, (list, tuple)) else [v, v])]
        else:
            costs[f] = min(max(int(v), 1), 64)
    return {"costs": costs, "scheduling": {"issue_rate": min(max(int(full.get("issue_rate", 1)), 1), 8)}, "tuning": "boom"}


class AnishSource:
    source_id = SOURCE_ID
    conventional = True

    def __init__(self, axes: dict[str, list] | None = None, policy_axes: dict[str, list] | None = None, seed: int = 11, use_surrogate: bool = True):
        self.axes = axes if axes is not None else DEFAULT_AXES
        self.policy_axes = policy_axes if policy_axes is not None else POLICY_AXES
        self.rng = random.Random(seed)
        self.use_surrogate = use_surrogate

    # ---- validation of axes against the arch (Anish: 2..12 unique bounded choices) ----
    def effective_axes(self, kb: dict[str, dict]) -> dict[str, list]:
        out = {}
        for name, vals in {**self.axes, **self.policy_axes}.items():
            k = kb.get(name)
            if not k or k.get("enabled") is False or k["source"] != "anish":
                continue
            ok = []
            for v in vals:
                vv = [v, v] if k.get("shape") == "pair" else v
                if k["type"] == "int":
                    lo, hi = k["range"]
                    if not all(lo <= x <= hi for x in (vv if isinstance(vv, list) else [vv])):
                        continue
                    if k.get("shape") == "pair":
                        vv = [v, min(hi, 2 * v - 1)] if name == "int_div" else [v, v]
                elif k["type"] == "enum" and not any(type(c) is type(v) and c == v for c in k["choices"]):
                    continue
                ok.append(vv)
            if len(ok) >= 2:
                out[name] = ok[:12]
        return out

    def _surrogate_rank(self, cands: list[dict], ctx, defaults) -> list[tuple[dict, dict]]:
        """Use Anish's inverse-distance model on prior SEARCH-split observations; diversity exploration while data is thin."""
        obs = []
        for h in ctx.history or []:
            if isinstance(h, dict) and h.get("assignment") is not None and h.get("ratio") and h.get("split", "search") == "search":
                obs.append({"proposal": _to_anish_proposal(h["assignment"], defaults), "speedup": 1.0 / h["ratio"], "executable_sha256": h.get("sha", "")})
        out = []
        if not self.use_surrogate:
            return [(c, {"strategy": "none"}) for c in cands]
        try:
            refs.install_chia_namespace()
            ts = refs.load("chia/chipyard/tuning_search.py", "uloop_ref_tuning_search")
        except Exception as e:  # snapshot missing: fall back to deterministic order
            return [(c, {"strategy": f"fallback ({type(e).__name__})"}) for c in cands]
        distinct = {ts.features(o["proposal"]) for o in obs}
        for c in cands:
            p = _to_anish_proposal(c, defaults)
            if len(distinct) < 8:
                dist = min((ts.distance(ts.features(p), f) for f in distinct), default=1.0)
                out.append((c, {"strategy": "diversity exploration", "score": dist}))
            else:
                pr = ts.predict(p, obs)
                out.append((c, {"strategy": "predicted log speedup + uncertainty", "score": sum(pr.values()), "log_speedup": pr["log_speedup"]}))
        out.sort(key=lambda x: -x[1].get("score", 0.0))
        return out

    def candidates(self, ctx: ProposalContext, k: int) -> list[Proposal]:
        kb = space.knob_by_id(ctx)
        defaults = {i: kk["default"] for i, kk in kb.items()}
        anchor = space.anchor_assignment(ctx)
        seen = space.history_keys(ctx, defaults)
        axes = self.effective_axes(kb)
        cands: list[dict] = []
        if space.key_of(anchor, defaults) not in seen:
            cands.append(dict(anchor))                       # Anish: the first seed is the unchanged incumbent
        for name, vals in axes.items():
            cur = {**defaults, **anchor}.get(name)
            for v in vals:
                if v == cur:
                    continue
                c = {**anchor, name: v}
                key = space.key_of(c, defaults)
                if key in seen or any(space.key_of(x, defaults) == key for x in cands):
                    continue
                cands.append(c)
        ranked_all = self._surrogate_rank(cands, ctx, defaults)
        # round-robin over axes so one axis does not consume the whole batch (Anish: novelty reservation)
        by_axis: dict[str, list] = {}
        for c, info in ranked_all:
            ax = next((n for n in c if c[n] != anchor.get(n, defaults.get(n))), "")
            by_axis.setdefault(ax, []).append((c, info))
        ranked, i = [], 0
        while len(ranked) < max(k, 0) and any(by_axis.values()):
            for ax in list(by_axis):
                if by_axis[ax] and len(ranked) < k:
                    ranked.append(by_axis[ax].pop(0))
            i += 1
        inc = [r for r in ranked if r[0] == dict(anchor)]
        ranked = inc + [r for r in ranked if r[0] != dict(anchor)]
        out = []
        for c, info in ranked:
            changed = {n: c[n] for n in c if c[n] != anchor.get(n, defaults.get(n))}
            if not changed:
                rationale, mech = "unchanged incumbent (Anish first seed; control)", "none"
                pred = {"expected_speedup": 1.0, "mechanism": mech, "expected_insn_delta": 0.0, "risk": "none (control)"}
            else:
                names = ", ".join(f"{n}: {anchor.get(n, defaults.get(n))} -> {c[n]}" for n in changed)
                nov = "; ".join(sorted({kb[n]["novelty_ref"]["existing_mechanism"] for n in changed if kb[n].get("novelty_ref")}))
                rationale = f"Anish bounded-delta move ({info['strategy']}): {names}. Existing GCC equivalent: {nov or 'none recorded'}"
                sp = math.exp(info["log_speedup"]) if "log_speedup" in info else 1.0
                pred = {"expected_speedup": sp, "mechanism": "cost-table/policy heuristic shift; code generation change expected only where a cost threshold is crossed",
                        "expected_insn_delta": 0.0, "risk": "layout noise 1-15% (xalancbmk); effects < 3% unresolved without layout seeds",
                        "surrogate": info}
            out.append(Proposal(knob_assignment=c, rationale=rationale, prediction=pred, source_id=SOURCE_ID, conventional=True))
        return out

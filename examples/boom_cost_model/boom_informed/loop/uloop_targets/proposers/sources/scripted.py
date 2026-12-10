"""ScriptedSource: coordinate sweep / random / Latin hypercube over the enabled knob space, and the GENERALIZED-model candidate.
No search intelligence: used for baselines, for exploring cheap (flag-only) knobs, and as the null/shuffled control population
(equal-count random in-schema candidates) that estimates selection bias."""
from __future__ import annotations

import random

from ..._compat import Proposal, ProposalContext
from . import space

SOURCE_ID = "scripted"


class ScriptedSource:
    source_id = SOURCE_ID
    conventional = True

    def __init__(self, strategy: str = "coordinate", seed: int = 3, groups: set[str] | None = None, builds_ok: bool = False,
                 source_id: str | None = None, max_changed: int = 3, only: set[str] | None = None, exclude_requires_patch: bool = False, validator=None):
        assert strategy in ("coordinate", "random", "lhs")
        self.strategy, self.rng, self.groups, self.builds_ok, self.max_changed = strategy, random.Random(seed), groups, builds_ok, max_changed
        self.only, self.exclude_rp, self.validator = only, exclude_requires_patch, validator
        if source_id:
            self.source_id = source_id

    def _pool(self, ctx):
        kb = space.knob_by_id(ctx)
        pool = [k for k in kb.values() if space.usable(k, self.groups, self.builds_ok, "conventional")]
        if self.only:
            pool = [k for k in pool if k["id"] in self.only]
        if self.exclude_rp:
            pool = [k for k in pool if not k.get("edit_args", {}).get("requires_patch")]
        return kb, pool

    def _mk(self, assign, why, kb, defaults):
        changed = {n: v for n, v in assign.items() if v != defaults.get(n)}
        nov = sorted({kb[n]["novelty_ref"]["existing_mechanism"] for n in changed if kb[n].get("novelty_ref")})
        return Proposal(knob_assignment=assign, rationale=f"{why}: {changed}. Existing GCC equivalents: {nov or 'none recorded'}",
                        prediction={"expected_speedup": 1.0, "mechanism": "unscored scripted baseline", "expected_insn_delta": 0.0,
                                    "risk": "no model: result is a baseline/null draw"}, source_id=self.source_id, conventional=True)

    def candidates(self, ctx: ProposalContext, k: int) -> list[Proposal]:
        kb, pool = self._pool(ctx)
        defaults = {i: kk["default"] for i, kk in kb.items()}
        anchor = space.anchor_assignment(ctx)
        seen = space.history_keys(ctx, defaults)
        out: list[Proposal] = []
        if self.strategy == "coordinate":
            for kk in pool:
                for v in space.neighbors(kk, anchor.get(kk["id"], kk["default"]))[:2]:
                    a = {**anchor, kk["id"]: v}
                    if self.validator and self.validator(a):
                        continue
                    key = space.key_of(a, defaults)
                    if key not in seen:
                        seen.add(key)
                        out.append(self._mk(a, "coordinate sweep", kb, defaults))
                    if len(out) >= k:
                        return out
            return out
        tries = 0
        while len(out) < k and tries < 50 * max(k, 1) and pool:
            tries += 1
            n = self.rng.randint(1, min(self.max_changed, len(pool)))
            a = dict(anchor)
            for kk in self.rng.sample(pool, n):
                a[kk["id"]] = space.sample_value(kk, self.rng)
            key = space.key_of(a, defaults)
            if self.validator and self.validator(a):
                continue
            if key not in seen and key != space.key_of(anchor, defaults):
                seen.add(key)
                out.append(self._mk(a, "random in-schema draw" if self.strategy == "random" else "latin-hypercube-style draw", kb, defaults))
        return out


def generalized_model(ctx: ProposalContext) -> Proposal:
    """The current generalized cost model = the arch default assignment (the megaboom tune as shipped). Frozen reference, source 'control'."""
    return Proposal(knob_assignment={}, rationale="generalized cost model (arch defaults as shipped)", source_id="control", conventional=True,
                    prediction={"expected_speedup": 1.0, "mechanism": "control", "expected_insn_delta": 0.0, "risk": "none"})

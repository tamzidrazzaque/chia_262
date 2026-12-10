"""Composite proposer: UCB1 bandit over member proposers with per-source credit recomputed from history
(no hidden state, so resume is exact); always keeps >=1 control/ablation (null) proposal per round when asked."""
from __future__ import annotations

import math
from typing import Any

from .. import registry
from ..interfaces import Proposal, ProposalContext
from .llm import LLMUnavailable


class SourceProposer:
    """Adapts a CandidateSource (Anish/Corey/uarch/Bayes) to the Proposer protocol."""
    def __init__(self, source, source_id: str | None = None):
        self.source = source
        self.source_id = source_id or getattr(source, "source_id", "source")
        self.conventional = getattr(source, "conventional", True)

    def propose(self, ctx, k: int = 4):
        return self.source.candidates(ctx, k)

    def observe(self, results):
        if hasattr(self.source, "observe"):
            self.source.observe(results)


class CompositeProposer:
    def __init__(self, members: list[tuple[str, Any]] | None = None, keep_control: bool = False, control: Any = None,
                 c: float = 0.5, arch=None, **_):
        self.members = list(members or [])
        self.keep_control = keep_control
        self.control = control
        self.c = c
        self.fallbacks: list[str] = []

    def observe(self, results) -> None:
        for _, m in self.members:
            m.observe(results)

    @staticmethod
    def credit(history: list[dict], source_id: str) -> tuple[int, float]:
        n, best = 0, 0.0
        for h in history:
            if h.get("source_id") != source_id:
                continue
            n += 1
            d = h.get("decision") or {}
            if d.get("verdict") == "accept" and d.get("effect"):
                best = max(best, float(d["effect"]))
        return n, best

    def _order(self, history: list[dict]) -> list[tuple[str, Any]]:
        total = sum(self.credit(history, getattr(m, "source_id", n))[0] for n, m in self.members) + 1
        def score(item):
            name, m = item
            sid = getattr(m, "source_id", name)
            n, best = self.credit(history, sid)
            return -(best + self.c * math.sqrt(2 * math.log(total) / (n + 1)))      # unexplored sources first
        return sorted(self.members, key=score)

    def propose(self, ctx: ProposalContext, k: int = 4) -> list[Proposal]:
        out: list[Proposal] = []
        seen = set()
        want = max(1, k - (1 if self.keep_control and self.control else 0))
        for name, m in self._order(ctx.history):
            if len(out) >= want:
                break
            try:
                props = m.propose(ctx, want - len(out))
            except LLMUnavailable as e:             # LLM output invalid/unavailable -> fall back to the other members
                self.fallbacks.append(f"{name}: {e}")
                continue
            for p in props:
                sig = repr(sorted(p.knob_assignment.items()))
                if sig not in seen:
                    seen.add(sig)
                    out.append(p)
        if self.keep_control and self.control is not None:
            for p in self.control.propose(ctx, 1):
                sig = repr(sorted(p.knob_assignment.items()))
                if sig not in seen:
                    out.append(p)
                    break
        return out


def build_proposer(arch, cfgs: list[dict] | None = None, log_dir: str | None = None, keep_control: bool = False,
                   client_factory=None) -> CompositeProposer:
    cfgs = cfgs or [{"name": "scripted", "strategy": "coordinate"}, {"name": "scripted", "strategy": "random"}]
    members = []
    for i, c in enumerate(cfgs):
        c = dict(c)
        name = c.pop("name")
        if name == "llm":
            c.setdefault("log_dir", log_dir)
            if client_factory:
                c.setdefault("client_factory", client_factory)
        forced = c.pop("kind", None) == "source" or name.startswith("source:")
        name = name.split(":", 1)[1] if name.startswith("source:") else name
        if forced or (name not in registry.PROPOSERS and name in registry.SOURCES):
            members.append((f"{name}#{i}", SourceProposer(registry.SOURCES.create(name, arch, **c))))
        else:
            members.append((f"{name}#{i}", registry.PROPOSERS.create(name, arch, **c)))
    ctl = registry.PROPOSERS.create("null_control", arch) if keep_control else None
    return CompositeProposer(members, keep_control, ctl)


registry.PROPOSERS.register("composite", lambda arch=None, **kw: build_proposer(arch, **kw))

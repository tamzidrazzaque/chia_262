"""Scripted proposers: bounded-delta coordinate moves, seeded random in-schema, null (shuffled) control."""
from __future__ import annotations

import random
import zlib
from typing import Any

from .. import registry
from ..candidates import neighbors, normalize, sample_value
from ..config import thaw
from ..interfaces import Proposal, ProposalContext

STUB_PRED = {"expected_speedup": 1.0, "mechanism": "scripted exploration move; no directional hypothesis (prediction = no change)",
             "expected_insn_delta": 0, "risk": "unknown; scripted moves carry no microarchitectural claim"}


class ScriptedProposer:
    """strategy: coordinate | random | null_control. Deterministic given ctx.rng_seed + history length."""

    def __init__(self, arch=None, strategy: str = "coordinate", mode: str | None = None, source_id: str | None = None,
                 conventional: bool = True, **_):
        if strategy not in ("coordinate", "random", "null_control"):
            raise ValueError(strategy)
        self.strategy = strategy
        self.mode = mode
        self.source_id = source_id or ("null_control" if strategy == "null_control" else f"scripted:{strategy}")
        self.conventional = conventional

    def observe(self, results) -> None:
        pass

    def propose(self, ctx: ProposalContext, k: int = 4) -> list[Proposal]:
        rng = random.Random(((ctx.rng_seed * 1000003) ^ (len(ctx.history) * 7919) ^ zlib.crc32(self.strategy.encode())) & 0xFFFFFFFF)
        knobs = [kn for kn in ctx.arch.knobs.enabled(self.mode) if kn.type in ("int", "float", "bool", "enum")]
        if not knobs:
            return []
        out: list[Proposal] = []
        seen = set(ctx.seen_cand_ids)
        anchor = {**ctx.arch.knobs.defaults(), **thaw(ctx.anchor.get("assignment", {}))}
        tries = 0
        free_first = sorted(knobs, key=lambda kn: (kn.builds_compiler, kn.id))
        coord: list[tuple[Any, Any]] = []
        if self.strategy == "coordinate":
            for kn in free_first:
                for nv in neighbors(kn, anchor[kn.id], rng):
                    coord.append((kn, nv))
            rng.shuffle(coord)
        while len(out) < k and tries < 400:
            tries += 1
            if self.strategy == "coordinate":
                if not coord:
                    break
                kn, nv = coord.pop()
                cand = {**anchor, kn.id: nv}
                why = f"coordinate move on {kn.id}: {anchor[kn.id]} -> {nv}"
            else:
                n = rng.choice([1, 2, 3]) if self.strategy == "random" else rng.randint(1, min(4, len(knobs)))
                chosen = rng.sample(knobs, min(n, len(knobs)))
                cand = dict(anchor)
                for kn in chosen:
                    cand[kn.id] = sample_value(kn, rng)
                why = ("shuffled null control (random in-schema candidate; estimates selection bias)"
                       if self.strategy == "null_control" else "random in-schema exploration")
            norm = normalize(ctx.arch, cand)
            if not norm or ctx.arch.knobs.validate_assignment(norm, self.mode):
                continue
            sig = repr(sorted(norm.items()))
            if sig in seen:
                continue
            seen.add(sig)
            out.append(Proposal(norm, why, dict(STUB_PRED), self.source_id, self.conventional))
        return out


registry.PROPOSERS.register("scripted", ScriptedProposer)
registry.PROPOSERS.register("null_control", lambda arch=None, **kw: ScriptedProposer(arch, strategy="null_control", **kw))

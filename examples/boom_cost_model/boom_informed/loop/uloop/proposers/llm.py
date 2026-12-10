"""LLM proposer (ClaudeCodeLLM CLI, no tools, JSON only, schema-validated, bounded-delta, prediction required).
The context given to the model never contains holdout/final data (ProposalContext is search-only by construction)."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Callable

from jsonschema import Draft7Validator, RefResolver

from .. import registry
from ..config import SCHEMA_DIR, thaw
from ..interfaces import Proposal, ProposalContext
from ..candidates import normalize

SYSTEM = ("You propose bounded GCC cost-model / policy knob assignments as JSON only. Do not use tools. "
          "Every proposal must carry a falsifiable prediction (expected_speedup as a ratio >1=faster, mechanism, "
          "expected_insn_delta, risk). Prefer moves that follow from the microarchitecture facts and the analysis.")


class LLMUnavailable(RuntimeError):
    pass


def default_client_factory(model: str, log_dir: str, timeout_seconds: int = 600):
    import os
    from chia.models.claude import ClaudeCodeLLM      # lazy: only needed when an LLM is actually used
    os.environ.pop("ANTHROPIC_API_KEY", None)         # Anish convention: CLI auth, never an API key
    return ClaudeCodeLLM(backend="cli", model=model, resume_session=False, projects_cwd=None,
                         dangerously_skip_permissions=False, extra_cli_args=["--tools", "", "--strict-mcp-config"],
                         retries=1, log_dir=log_dir, timeout_seconds=timeout_seconds, system_message=SYSTEM)


def _schema_validator() -> Draft7Validator:
    store = {f.name: json.loads(f.read_text()) for f in SCHEMA_DIR.glob("*.json")}
    s = store["proposal.schema.json"]
    return Draft7Validator(s, resolver=RefResolver.from_schema(s, store=store))


def extract_json(text: str) -> Any:
    t = text.strip()
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", t, re.S)
    if m:
        t = m.group(1)
    else:
        i, j = t.find("{"), t.rfind("}")
        if i >= 0 and j > i:
            t = t[i:j + 1]
    return json.loads(t)


def knob_table(ctx: ProposalContext, mode: str | None) -> list[dict]:
    out = []
    for k in ctx.arch.knobs.enabled(mode):
        out.append({"id": k.id, "group": k.group, "type": k.type, "range": list(k.range) if k.range else None,
                    "choices": list(k.choices) if k.choices else None, "shape": k.shape, "default": thaw(k.default),
                    "builds_compiler": k.builds_compiler, "aware": k.is_aware, "evidence": list(k.evidence)[:3],
                    "novelty_ref": thaw(k.novelty_ref) if k.novelty_ref else None})
    return out


def build_prompt(ctx: ProposalContext, mode: str | None, n: int) -> dict:
    return {
        "goal": f"Reduce run time of benchmark {ctx.bench} on {ctx.arch.id} (ratio vs stock < 1.0 is better).",
        "arch_facts": thaw(ctx.arch.microarch_facts), "constraints": list(ctx.arch.knobs.constraints),
        "knobs": knob_table(ctx, mode), "bench_features": ctx.features, "anchor": ctx.anchor,
        "history": ctx.history[-30:], "budget_left": ctx.budget_left,
        "rules": ["knob_assignment is a delta from defaults and must be in range; unknown knobs are rejected",
                  "do not repeat an already tried assignment", f"return at most {n} proposals",
                  "numbers in history carry a label; never compare across labels",
                  "reply with JSON only: {\"proposals\": [{\"knob_assignment\": {...}, \"rationale\": \"...\", "
                  "\"prediction\": {\"expected_speedup\": 1.02, \"mechanism\": \"...\", \"expected_insn_delta\": -0.01, \"risk\": \"...\"}}]}"],
    }


class LLMProposer:
    def __init__(self, arch=None, client: Any = None, client_factory: Callable[[], Any] | None = None, model: str = "claude-sonnet-4-6",
                 mode: str | None = None, source_id: str = "llm", conventional: bool = False, max_n: int = 3,
                 log_dir: str | None = None, retries: int = 1, **_):
        self.client, self.factory, self.model = client, client_factory, model
        self.mode, self.source_id, self.conventional, self.max_n = mode, source_id, conventional, max_n
        self.log_dir, self.retries = log_dir, retries
        self.n_calls = 0

    def observe(self, results) -> None:
        pass

    def _client(self):
        if self.client is None:
            self.client = self.factory() if self.factory else default_client_factory(self.model, self.log_dir or "/tmp/uloop-claude")
        return self.client

    def _log(self, kind: str, text: str) -> None:
        if self.log_dir:
            d = Path(self.log_dir)
            d.mkdir(parents=True, exist_ok=True)
            (d / f"{kind}-{self.n_calls:03d}.txt").write_text(text)

    def propose(self, ctx: ProposalContext, k: int | None = None) -> list[Proposal]:
        n = min(k or self.max_n, self.max_n)
        prompt = json.dumps(build_prompt(ctx, self.mode, n), sort_keys=True, default=str)
        v = _schema_validator()
        last = ""
        for attempt in range(self.retries + 1):
            self.n_calls += 1
            self._log("prompt", prompt + (f"\n\nPREVIOUS REPLY INVALID: {last}" if attempt else ""))
            try:
                res = self._client().prompt(prompt if not attempt else prompt + f"\n\nYour previous reply was invalid ({last}). Reply with valid JSON only.")
            except Exception as e:                      # auth/rate-limit/billing are infra failures: surface them
                raise LLMUnavailable(str(e)) from e
            text = getattr(res, "result", res)
            self._log("response", str(text))
            try:
                doc = extract_json(str(text))
                errs = [e.message[:120] for e in v.iter_errors(doc)]
                if errs:
                    raise ValueError("; ".join(errs[:3]))
            except Exception as e:                      # invalid JSON: retry once, then give up (composite falls back)
                last = str(e)[:200]
                continue
            out = []
            for p in doc["proposals"][:n]:
                out.append(Proposal(normalize(ctx.arch, p["knob_assignment"]), p["rationale"], p["prediction"],
                                    self.source_id, self.conventional))
            return out
        raise LLMUnavailable(f"invalid LLM output after {self.retries + 1} attempts: {last}")


registry.PROPOSERS.register("llm", LLMProposer)

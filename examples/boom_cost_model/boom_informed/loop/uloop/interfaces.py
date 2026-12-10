"""Interface contract for the unified cost-model loop (uloop). FROZEN by CORE; no SPEC material.

Target in repo: examples/boom_cost_model/uloop/interfaces.py. Design: p8-loop/DESIGN.md.
Superset of the original code/interfaces.py: same names/fields, plus validation in
Measurement/EvalRequest and four extra plugin points that the stages call:
  BasePreparer (S0), Builder (S2), Validator (S3), Analyzer (S5).
Targets register implementations by name in uloop.registry (see registry.py); an arch YAML
selects them in its `plugins:` section. The core never imports a concrete backend.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Literal, Protocol, Sequence

from .provenance.hashing import sha_obj
from .provenance.labels import BASE_LABELS, check_label

CLOSED_LABELS = BASE_LABELS            # kept for contract compatibility; see labels.allowed_labels()
Split = Literal["search", "holdout", "final"]
Execution = Literal["window-sampled", "checkpoint-set", "full"]
EvalState = Literal["PENDING", "RUNNING", "DONE", "FAILED", "EXTERNAL_WAIT"]
SPLITS = ("search", "holdout", "final")
INPUTS = ("test", "train", "ref")
EXECUTIONS = ("window-sampled", "checkpoint-set", "full")
EVAL_STATES = ("PENDING", "RUNNING", "DONE", "FAILED", "EXTERNAL_WAIT")
RATIO_METRICS_PREFIX = "time_ratio"      # value < 1.0 means the candidate is faster than its control


@dataclass(frozen=True)
class Measurement:
    label: str                      # exactly one label of the closed set (validated here)
    metric: str                     # e.g. "time_ratio_vs_control" (<1 faster), "icount_ratio_vs_control", "icount"
    value: float
    n: int
    ci95: tuple[float, float] | None
    variance: float | None
    split: Split
    input: Literal["test", "train", "ref"]
    execution: Execution
    layout_seeds: tuple[int, ...] = ()
    control_id: str = ""            # stock/anchor binary sha used as control
    raw: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        check_label(self.label)
        if self.split not in SPLITS or self.input not in INPUTS or self.execution not in EXECUTIONS:
            raise ValueError(f"bad split/input/execution: {self.split}/{self.input}/{self.execution}")
        if not isinstance(self.n, int) or self.n < 1:
            raise ValueError("Measurement.n must be an int >= 1")
        if not isinstance(self.value, (int, float)) or not math.isfinite(self.value):
            raise ValueError("Measurement.value must be finite")
        if self.ci95 is not None:
            lo, hi = self.ci95
            if not (math.isfinite(lo) and math.isfinite(hi) and lo <= hi):
                raise ValueError("bad ci95")
        object.__setattr__(self, "layout_seeds", tuple(self.layout_seeds))

    def to_json(self) -> dict:
        return {"label": self.label, "metric": self.metric, "value": self.value, "n": self.n,
                "ci95": list(self.ci95) if self.ci95 else None, "variance": self.variance,
                "split": self.split, "input": self.input, "execution": self.execution,
                "layout_seeds": list(self.layout_seeds), "control_id": self.control_id, "raw": self.raw}

    @staticmethod
    def from_json(d: dict) -> "Measurement":
        d = dict(d)
        d["ci95"] = tuple(d["ci95"]) if d.get("ci95") else None
        d["layout_seeds"] = tuple(d.get("layout_seeds", ()))
        return Measurement(**d)


@dataclass(frozen=True)
class BinaryArtifact:
    path: str; sha256: str; bench: str; compiler_id: str; flags: tuple[str, ...]
    layout_seed: int = 0; decision_files: tuple[str, ...] = (); dedup_of: str | None = None
    built_at: float = 0.0           # unix time; prediction must predate it
    meta: dict[str, Any] = field(default_factory=dict)

    def to_json(self) -> dict:
        return {"path": self.path, "sha256": self.sha256, "bench": self.bench, "compiler_id": self.compiler_id,
                "flags": list(self.flags), "layout_seed": self.layout_seed,
                "decision_files": list(self.decision_files), "dedup_of": self.dedup_of,
                "built_at": self.built_at, "meta": self.meta}

    @staticmethod
    def from_json(d: dict) -> "BinaryArtifact":
        d = dict(d)
        d["flags"] = tuple(d.get("flags", ())); d["decision_files"] = tuple(d.get("decision_files", ()))
        return BinaryArtifact(**d)


@dataclass(frozen=True)
class CompilerSpec:
    compiler_id: str                # content hash (frontends + patch stack + tune table)
    prefix: str | None              # None => flags-only candidate on the stock compiler
    extra_flags: tuple[str, ...]
    tune_name_verified: str
    receipt: dict[str, Any]

    def to_json(self) -> dict:
        return {"compiler_id": self.compiler_id, "prefix": self.prefix, "extra_flags": list(self.extra_flags),
                "tune_name_verified": self.tune_name_verified, "receipt": self.receipt}

    @staticmethod
    def from_json(d: dict) -> "CompilerSpec":
        d = dict(d); d["extra_flags"] = tuple(d.get("extra_flags", ()))
        return CompilerSpec(**d)


PREDICTION_REQUIRED = ("expected_speedup", "mechanism", "expected_insn_delta", "risk")


@dataclass(frozen=True)
class Proposal:
    knob_assignment: dict[str, Any]
    rationale: str
    prediction: dict[str, Any]      # expected_speedup, mechanism, expected_insn_delta, risk (required)
    source_id: str                  # anish | corey | uarch | llm | scripted | control | null
    conventional: bool = True


@dataclass(frozen=True)
class EvalRequest:
    arch_id: str; bench: str; binary: BinaryArtifact; control: BinaryArtifact
    split: Split; input: str; execution: Execution; protocol: str; seeds: tuple[int, ...] = ()

    def key(self) -> str:
        """Idempotency key: sha256 of canonical fields (binary/control by content sha, not path)."""
        return sha_obj({"arch": self.arch_id, "bench": self.bench, "bin": self.binary.sha256,
                        "ctl": self.control.sha256, "split": self.split, "input": self.input,
                        "exec": self.execution, "protocol": self.protocol, "seeds": list(self.seeds)})


@dataclass(frozen=True)
class EvalTicket:
    backend: str; key: str; state: EvalState = "PENDING"; where: str = ""

    def to_json(self) -> dict:
        return {"backend": self.backend, "key": self.key, "state": self.state, "where": self.where}


@dataclass
class EvalResult:
    ticket: EvalTicket; measurements: list[Measurement]; notes: str = ""

    def to_json(self) -> dict:
        return {"ticket": self.ticket.to_json(), "measurements": [m.to_json() for m in self.measurements],
                "notes": self.notes}

    @staticmethod
    def from_json(d: dict) -> "EvalResult":
        return EvalResult(EvalTicket(**d["ticket"]), [Measurement.from_json(m) for m in d["measurements"]],
                          d.get("notes", ""))


class Evaluator(Protocol):
    kind: str; label: str
    def capabilities(self) -> dict[str, Any]: ...        # splits, supports_ref, supports_layout_seed, cost_estimate
    def prepare(self, arch: Any, bench: str, stock: BinaryArtifact) -> dict[str, Any]: ...
    def submit(self, req: EvalRequest) -> EvalTicket: ...      # non-blocking, idempotent on req.key()
    def poll(self, t: EvalTicket) -> EvalState: ...
    def result(self, t: EvalTicket) -> EvalResult: ...


class EditBackend(Protocol):
    name: str
    def validate(self, arch: Any, assignment: dict[str, Any]) -> list[str]: ...        # errors, cheap, pre-build
    def apply(self, arch: Any, assignment: dict[str, Any]) -> CompilerSpec: ...        # deterministic, content-addressed, gated


@dataclass
class ProposalContext:
    arch: Any; bench: str; knobs: Sequence[Any]; features: dict[str, Any]
    history: list[dict[str, Any]]; anchor: dict[str, Any]; budget_left: dict[str, Any]
    seen_binary_sha256: frozenset[str]        # holdout data is never present here
    seen_cand_ids: frozenset[str] = frozenset()
    rng_seed: int = 0


class Proposer(Protocol):
    def propose(self, ctx: ProposalContext) -> list[Proposal]: ...
    def observe(self, results: list[EvalResult]) -> None: ...


class CandidateSource(Protocol):      # Anish/Corey/uarch/Bayes plug in here
    source_id: str; conventional: bool
    def candidates(self, ctx: ProposalContext, k: int) -> list[Proposal]: ...


class Store(Protocol):                # run-dir persistence (atomic, resumable, locked)
    def put(self, path: str, obj: Any) -> str: ...
    def get(self, path: str) -> Any: ...
    def register_prediction(self, cand_id: str, pred: dict[str, Any]) -> str: ...   # returns sha; required before build
    def lock(self) -> Any: ...


# ---- extra plugin points (CORE additions; all JSON-in/JSON-out friendly, run on riscv_build/cpu workers) ----
class BasePreparer(Protocol):
    """S0. Build or reuse pristine+patched compilers for the arch; unmodified-rebuild gate."""
    name: str
    def prepare(self, arch: Any, run_dir: str) -> dict[str, Any]: ...    # -> BaseReceipt dict (must include gcc_id, stock CompilerSpec json under 'stock')


class Builder(Protocol):
    """S2. Compile/link one benchmark with one CompilerSpec at one layout seed (private artifacts)."""
    name: str
    def build(self, arch: Any, bench: str, spec: CompilerSpec, layout_seed: int, out_dir: str) -> BinaryArtifact: ...


class Validator(Protocol):
    """S3. Functional validation (labelled qemu-functional) + forbidden-insn/ELF checks."""
    name: str
    def validate(self, arch: Any, binary: BinaryArtifact, oracle: dict[str, Any]) -> dict[str, Any]: ...  # {ok, label, checks:{}, detail}


class Analyzer(Protocol):
    """S5. One analysis feature producer (static-asm diff, HPM per-site stats, profile...)."""
    name: str
    def analyze(self, arch: Any, bench: str, binary: BinaryArtifact, control: BinaryArtifact,
                results: list[Measurement]) -> dict[str, Any]: ...      # {features:{}, label:'static-asm'...}


class FinalPlan(Protocol):
    """Optional per-arch override of the final-evaluation plan (default: splits.default_final_plan)."""
    def plan(self, arch: Any, bench: str, frozen: dict[str, Any]) -> list[dict[str, Any]]: ...

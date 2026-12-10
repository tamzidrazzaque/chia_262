"""Arch + knob config: YAML with `extends:` and `!include`, JSON-Schema validation, frozen dataclasses,
content hash, run snapshot and resume-hash check."""
from __future__ import annotations

import ast
import copy
import json
import operator
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft7Validator, RefResolver

from .provenance.hashing import sha_obj
from .provenance.labels import allowed_labels

SCHEMA_DIR = Path(__file__).parent / "schema"
ARCH_DIRS = [Path(__file__).parent / "archs"]


class ConfigError(ValueError):
    pass


class ConfigChanged(ConfigError):
    """resume refuses when the pinned arch/knob/contract hash differs from the run snapshot."""


# ---------------------------------------------------------------- frozen containers (picklable)
class FrozenDict(dict):
    def _ro(self, *a, **k):
        raise TypeError("FrozenDict is immutable")
    __setitem__ = __delitem__ = clear = pop = popitem = setdefault = update = _ro
    def __reduce__(self):
        return (FrozenDict, (dict(self),))
    def __hash__(self):
        return hash(sha_obj(thaw(self)))
    def __deepcopy__(self, memo):
        return self


def freeze(o: Any) -> Any:
    if isinstance(o, dict):
        return FrozenDict({k: freeze(v) for k, v in o.items()})
    if isinstance(o, (list, tuple)):
        return tuple(freeze(v) for v in o)
    return o


def thaw(o: Any) -> Any:
    if isinstance(o, dict):
        return {k: thaw(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [thaw(v) for v in o]
    return o


# ---------------------------------------------------------------- YAML loading
class _Loader(yaml.SafeLoader):
    pass


def _include(loader: _Loader, node):
    base = Path(getattr(loader, "_uloop_base", "."))
    p = (base / loader.construct_scalar(node)).resolve()
    return _load_yaml(p)


_Loader.add_constructor("!include", _include)


def _load_yaml(path: Path) -> Any:
    class L(_Loader):
        pass
    L._uloop_base = str(path.parent)  # type: ignore[attr-defined]
    with open(path) as f:
        return yaml.load(f, Loader=L)


def deep_merge(base: Any, over: Any) -> Any:
    if isinstance(over, dict) and "include" in over and "knobs" not in over:      # an include replaces, never merges
        return copy.deepcopy(over)
    if isinstance(base, dict) and isinstance(over, dict):
        out = dict(base)
        for k, v in over.items():
            out[k] = deep_merge(base[k], v) if k in base else copy.deepcopy(v)
        return out
    return copy.deepcopy(over)          # lists and scalars replace


def resolve_arch_path(name_or_path: str) -> Path:
    p = Path(name_or_path)
    if p.suffix in (".yaml", ".yml") and p.exists():
        return p.resolve()
    for d in ARCH_DIRS:
        for ext in (".yaml", ".yml"):
            c = d / f"{name_or_path}{ext}"
            if c.exists():
                return c.resolve()
    raise ConfigError(f"arch {name_or_path!r} not found (dirs: {[str(d) for d in ARCH_DIRS]})")


_VAR = re.compile(r"\$\{([A-Za-z0-9_]+)\}")


def subst_paths(o: Any, env: dict) -> Any:
    """${name} substitution from the arch `paths:` section (targets keep site paths in data, not code)."""
    if isinstance(o, str):
        def rep(m):
            if m.group(1) not in env:
                raise ConfigError(f"undefined path variable ${{{m.group(1)}}}")
            return str(env[m.group(1)])
        return _VAR.sub(rep, o)
    if isinstance(o, dict):
        return {k: subst_paths(v, env) for k, v in o.items()}
    if isinstance(o, list):
        return [subst_paths(v, env) for v in o]
    return o


def _load_with_extends(path: Path, seen: tuple[Path, ...] = ()) -> dict:
    if path in seen:
        raise ConfigError(f"extends cycle at {path}")
    doc = _load_yaml(path)
    if not isinstance(doc, dict):
        raise ConfigError(f"{path}: top level must be a mapping")
    parent = doc.pop("extends", None)
    if parent:
        base = _load_with_extends((path.parent / parent).resolve(), seen + (path,))
        doc = deep_merge(base, doc)
    return doc


def _validator(schema_file: str) -> Draft7Validator:
    store = {}
    for f in SCHEMA_DIR.glob("*.json"):
        store[f.name] = json.loads(f.read_text())
    schema = store[schema_file]
    return Draft7Validator(schema, resolver=RefResolver.from_schema(schema, store=store))


def validate_schema(doc: dict, schema_file: str, what: str) -> None:
    errs = sorted(_validator(schema_file).iter_errors(doc), key=lambda e: list(e.path))
    if errs:
        msg = "; ".join(f"{'/'.join(map(str, e.path)) or '<root>'}: {e.message[:160]}" for e in errs[:8])
        raise ConfigError(f"{what} invalid: {msg}")


# ---------------------------------------------------------------- knobs
GROUPS_CONVENTIONAL_DEFAULT = ("tune_field", "vector_field", "param", "flag", "policy_preset")
GROUPS_AWARE_DEFAULT = ("plugin", "decision_file", "tu_flags", "patch_hook")


@dataclass(frozen=True)
class Knob:
    id: str
    group: str
    type: str
    default: Any
    edit_backend: str
    range: tuple | None = None
    choices: tuple | None = None
    shape: str = "scalar"
    edit_args: Any = field(default_factory=lambda: FrozenDict())
    cost: Any = field(default_factory=lambda: FrozenDict())
    scope: str = "global"
    decision_schema: Any = None
    novelty_ref: Any = None
    source: str = "ours"
    evidence: tuple = ()
    aware: bool | None = None
    available: bool = True

    @property
    def is_aware(self) -> bool:
        return self.aware if self.aware is not None else self.group in GROUPS_AWARE_DEFAULT

    @property
    def builds_compiler(self) -> bool:
        return bool(self.cost.get("builds_compiler", False))


@dataclass(frozen=True)
class KnobSpace:
    knobs: tuple[Knob, ...]
    constraints: tuple[str, ...] = ()
    groups_by_mode: Any = field(default_factory=lambda: FrozenDict())

    def by_id(self) -> dict[str, Knob]:
        return {k.id: k for k in self.knobs}

    def get(self, key, default=None):          # dict-style view used by target plugins: arch.knobs.get("knobs")
        return {"knobs": _knobs_to_json(self), "constraints": list(self.constraints),
                "groups_enabled_by_mode": thaw(self.groups_by_mode)}.get(key, default)

    def enabled(self, mode: str | None = None) -> tuple[Knob, ...]:
        if mode is None or mode == "all":
            return tuple(k for k in self.knobs if k.available)
        groups = self.groups_by_mode.get(mode)
        if groups is not None:
            return tuple(k for k in self.knobs if k.available and k.group in groups)
        want_aware = mode == "aware"
        return tuple(k for k in self.knobs if k.available and k.is_aware == want_aware)

    def defaults(self) -> dict[str, Any]:
        return {k.id: thaw(k.default) for k in self.knobs}

    def validate_assignment(self, assignment: dict, mode: str | None = None) -> list[str]:
        errs: list[str] = []
        ids = self.by_id()
        enabled = {k.id for k in self.enabled(mode)}
        for kid, v in assignment.items():
            k = ids.get(kid)
            if k is None:
                errs.append(f"unknown knob {kid!r}")
                continue
            if kid not in enabled:
                errs.append(f"knob {kid!r} not enabled (group {k.group}, mode {mode})")
                continue
            errs += _check_value(k, v)
        full = {**self.defaults(), **assignment}
        for c in self.constraints:
            try:
                if not eval_constraint(c, full):
                    errs.append(f"constraint violated: {c}")
            except Exception as e:  # unevaluable constraint is an error, never silently true
                errs.append(f"constraint {c!r} unevaluable: {e}")
        return errs

    def nondefault(self, assignment: dict) -> dict:
        d = self.defaults()
        return {k: v for k, v in assignment.items() if thaw(v) != d.get(k)}


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _check_scalar(k: Knob, v) -> list[str]:
    if k.type == "int":
        if not (isinstance(v, int) and not isinstance(v, bool)):
            return [f"{k.id}: expected int, got {v!r}"]
    elif k.type == "float":
        if not _num(v):
            return [f"{k.id}: expected number, got {v!r}"]
    elif k.type == "bool":
        if not isinstance(v, bool):
            return [f"{k.id}: expected bool, got {v!r}"]
    elif k.type == "enum":
        if v not in (k.choices or ()):
            return [f"{k.id}: {v!r} not in choices"]
        return []
    if k.range is not None and _num(v) and not (k.range[0] <= v <= k.range[1]):
        return [f"{k.id}: {v} outside range {list(k.range)}"]
    return []


def _check_value(k: Knob, v) -> list[str]:
    if k.shape == "pair":
        if not (isinstance(v, (list, tuple)) and len(v) == 2):
            return [f"{k.id}: expected pair [a,b], got {v!r}"]
        return [e for x in v for e in _check_scalar(k, x)]
    if k.type in ("vector", "map"):
        return [] if isinstance(v, (list, tuple, dict)) else [f"{k.id}: expected {k.type}"]
    return _check_scalar(k, v)


_OPS = {ast.Gt: operator.gt, ast.GtE: operator.ge, ast.Lt: operator.lt, ast.LtE: operator.le,
        ast.Eq: operator.eq, ast.NotEq: operator.ne}
_ARITH = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul}


def eval_constraint(expr: str, assignment: dict) -> bool:
    """Whitelisted evaluator: comparisons/and/or/not, + - *, numbers, names (knob ids), `.single/.double` on pairs."""
    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and (_num(n.value) or isinstance(n.value, (str, bool))):
            return n.value
        if isinstance(n, ast.Name):
            if n.id not in assignment:
                raise KeyError(n.id)
            return assignment[n.id]
        if isinstance(n, ast.Attribute):
            base = ev(n.value)
            if isinstance(base, (list, tuple)):
                return base[{"single": 0, "double": 1, "a": 0, "b": 1}[n.attr]]
            return base[n.attr]
        if isinstance(n, ast.BoolOp):
            vals = [ev(v) for v in n.values]
            return all(vals) if isinstance(n.op, ast.And) else any(vals)
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.Not):
            return not ev(n.operand)
        if isinstance(n, ast.BinOp) and type(n.op) in _ARITH:
            return _ARITH[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.Compare):
            left = ev(n.left)
            for op, comp in zip(n.ops, n.comparators):
                right = ev(comp)
                if type(op) not in _OPS or not _OPS[type(op)](left, right):
                    return False if type(op) in _OPS else (_ for _ in ()).throw(ValueError("op"))
                left = right
            return True
        raise ValueError(f"disallowed syntax {type(n).__name__}")
    return bool(ev(ast.parse(expr, mode="eval")))


def load_knobs(doc: dict) -> KnobSpace:
    if isinstance(doc, list):
        doc = {"knobs": doc}
    doc = {k: v for k, v in doc.items()}
    validate_schema(doc, "knobs.schema.json", "knobs")
    seen = set()
    ks = []
    for e in doc["knobs"]:
        if e["id"] in seen:
            raise ConfigError(f"duplicate knob id {e['id']}")
        seen.add(e["id"])
        e = dict(e)
        if "mode" in e:                      # target-side spelling of the aware flag
            e["aware"] = e.pop("mode") == "aware"
        if "enabled" in e:
            e["available"] = bool(e.pop("enabled"))
        if "range" in e:
            e["range"] = tuple(e["range"])
        if "choices" in e:
            e["choices"] = tuple(e["choices"])
        e["evidence"] = tuple(e.get("evidence", ()))
        for f in ("edit_args", "cost", "decision_schema", "novelty_ref", "default"):
            if f in e:
                e[f] = freeze(e[f])
        ks.append(Knob(**e))
        if ks[-1].type == "enum" and not ks[-1].choices:
            raise ConfigError(f"knob {e['id']}: enum needs choices")
        if ks[-1].type == "enum" and any(isinstance(c, bool) for c in ks[-1].choices):
            raise ConfigError(f"knob {e['id']}: enum choices contain a bool (YAML 1.1 turns unquoted on/off/yes/no into bools); quote them")
    ksp = KnobSpace(tuple(ks), tuple(doc.get("constraints", ())), freeze(doc.get("groups_enabled_by_mode", {})))
    d = ksp.defaults()
    for c in ksp.constraints:
        try:
            ok = eval_constraint(c, d)
        except Exception as e:
            raise ConfigError(f"constraint {c!r} unevaluable on defaults: {e}")
        if not ok:
            raise ConfigError(f"defaults violate constraint {c!r}")
    for k in ksp.knobs:   # defaults must themselves be valid
        errs = _check_value(k, thaw(k.default))
        if errs:
            raise ConfigError(f"default invalid: {errs}")
    return ksp


# ---------------------------------------------------------------- arch
@dataclass(frozen=True)
class EvaluatorSpec:
    id: str
    kind: str
    label: str
    role: str
    enabled: bool = True
    protocol: str = ""
    opts: Any = field(default_factory=lambda: FrozenDict())
    raw: Any = field(default_factory=lambda: FrozenDict())


@dataclass(frozen=True)
class ArchConfig:
    id: str
    family: str
    gcc: Any
    isa: Any
    microarch_facts: Any
    knobs: KnobSpace
    benchmarks: Any
    evaluators: tuple[EvaluatorSpec, ...]
    chia: Any
    plugins: Any
    validation: Any
    policy: Any
    budgets: Any
    raw: Any
    hash: str
    source_path: str = ""

    # -- convenience
    def evaluator(self, eid: str) -> EvaluatorSpec:
        for e in self.evaluators:
            if e.id == eid:
                return e
        raise KeyError(eid)

    def evaluators_by_role(self, role: str) -> tuple[EvaluatorSpec, ...]:
        return tuple(e for e in self.evaluators if e.role == role and e.enabled)

    def bench_list(self) -> tuple[str, ...]:
        return tuple(self.benchmarks["list"])

    def p(self, dotted: str, default=None):
        cur: Any = self.raw
        for part in dotted.split("."):
            if not isinstance(cur, dict) or part not in cur:
                return default
            cur = cur[part]
        return cur

    def to_json(self) -> dict:
        return thaw(self.raw)

    # ---- attribute surface used by target-side plugins (uloop_targets.cfg.Arch compatible)
    def __getattr__(self, k: str):
        if k.startswith("__") or k in ("raw",):
            raise AttributeError(k)
        try:
            return self.raw[k]
        except KeyError:
            raise AttributeError(k) from None

    def get(self, k, default=None):
        return self.raw.get(k, default)

    def as_dict(self) -> dict:
        return thaw(self.raw)

    @property
    def knobs_list(self) -> list[dict]:
        return _knobs_to_json(self.knobs)

    def knob(self, kid: str) -> dict:
        for k in self.knobs_list:
            if k["id"] == kid:
                return k
        raise KeyError(kid)

    def evaluator_cfg(self, kind: str) -> dict:
        for e in self.evaluators:
            if e.kind == kind or e.id == kind:
                return thaw(e.raw)
        raise KeyError(kind)


def load_arch_doc(path: str | Path) -> dict:
    doc = _load_with_extends(resolve_arch_path(str(path)))
    paths = dict(doc.get("paths", {}))
    if paths:
        doc = subst_paths(doc, paths)
    return doc


def _normalize_policy(doc: dict) -> dict:
    """Accept `min_effect: 0.03_single_binary` (target-side annotation) as 0.03 + a recorded note."""
    pol = dict(doc.get("policy", {}))
    me = pol.get("min_effect")
    if isinstance(me, str):
        m = re.match(r"^([0-9.]+)(?:_(.*))?$", me)
        if not m:
            raise ConfigError(f"policy.min_effect {me!r} not understood")
        pol["min_effect"] = float(m.group(1))
        pol.setdefault("min_effect_note", m.group(2) or "")
    doc = dict(doc)
    doc["policy"] = pol
    return doc


def _merge_knob_includes(spec, base: Path, paths: dict) -> dict:
    """knobs: {include: path | [paths]} -> one merged knob document (later files may add knobs and constraints)."""
    incs = [spec] if isinstance(spec, str) else list(spec)
    merged: dict = {"schema": "uloop.knobs/1", "knobs": [], "constraints": []}
    for rel in incs:
        sub = _load_yaml((base / subst_paths(rel, paths)).resolve())
        if isinstance(sub, dict) and "include" in sub and "knobs" not in sub:
            sub = _merge_knob_includes(sub["include"], (base / rel).resolve().parent, paths)
        sub = subst_paths(sub, paths) if paths else sub
        merged["knobs"] += sub.get("knobs", [])
        merged["constraints"] += sub.get("constraints", [])
        if "groups_enabled_by_mode" in sub:
            merged["groups_enabled_by_mode"] = sub["groups_enabled_by_mode"]
    return merged


def build_arch(doc: dict, source_path: str = "", pinned_hash: str | None = None) -> ArchConfig:
    knobs_doc = doc.get("knobs", {"knobs": []})
    if isinstance(knobs_doc, dict) and "include" in knobs_doc and "knobs" not in knobs_doc:
        knobs_doc = _merge_knob_includes(knobs_doc["include"], Path(source_path).parent, doc.get("paths", {}))
    doc = dict(doc)
    doc["knobs"] = knobs_doc
    doc = _normalize_policy(doc)
    validate_schema(doc, "arch.schema.json", f"arch {doc.get('id')}")
    ksp = load_knobs(knobs_doc)
    allow = allowed_labels()
    evs = []
    seen = set()
    for e in doc["evaluators"]:
        if e["id"] in seen:
            raise ConfigError(f"duplicate evaluator id {e['id']}")
        seen.add(e["id"])
        enabled = e.get("enabled", True)
        if enabled and e["label"] not in allow:
            raise ConfigError(f"evaluator {e['id']}: label {e['label']!r} is outside the closed label set; "
                              f"extend it explicitly (labels.extend_labels) or disable the evaluator")
        evs.append(EvaluatorSpec(e["id"], e["kind"], e["label"], e["role"], enabled, e.get("protocol", ""),
                                 freeze(e.get("opts", {})), freeze(e)))
    for l in doc.get("labels", []):
        if l not in allow:
            raise ConfigError(f"arch requests label {l!r} that is not in the closed set")
    if not any(e.enabled for e in evs):
        raise ConfigError("arch needs at least one enabled evaluator")
    h = pinned_hash or sha_obj(doc)
    return ArchConfig(
        id=doc["id"], family=doc["family"], gcc=freeze(doc["gcc"]), isa=freeze(doc["isa"]),
        microarch_facts=freeze(doc.get("microarch_facts", {})), knobs=ksp, benchmarks=freeze(doc["benchmarks"]),
        evaluators=tuple(evs), chia=freeze(doc.get("chia", {})), plugins=freeze(doc.get("plugins", {})),
        validation=freeze(doc.get("validation", {})), policy=freeze(doc["policy"]), budgets=freeze(doc["budgets"]),
        raw=freeze(doc), hash=h, source_path=str(source_path))


def load_arch(name_or_path: str | Path) -> ArchConfig:
    p = resolve_arch_path(str(name_or_path))
    return build_arch(load_arch_doc(p), str(p))


def arch_from_snapshot(path: str | Path) -> ArchConfig:
    """Re-load an arch from the fully-resolved doc stored in a run snapshot (workers use this)."""
    p = Path(path)
    doc = json.loads(p.read_text())
    pins = json.loads((p.parent / "pins.json").read_text())
    return build_arch(doc, str(p), pinned_hash=pins["arch_hash"])


# ---------------------------------------------------------------- snapshot / resume hash check
def snapshot_arch(arch: ArchConfig, run_dir: str | Path, extra_pins: dict | None = None) -> Path:
    d = Path(run_dir) / "config.snapshot"
    d.mkdir(parents=True, exist_ok=True)
    doc = thaw(arch.raw)
    # knobs are stored inline in the snapshot so the snapshot is self-contained
    doc["knobs"] = {"schema": "uloop.knobs/1", "knobs": _knobs_to_json(arch.knobs),
                    "constraints": list(arch.knobs.constraints),
                    "groups_enabled_by_mode": thaw(arch.knobs.groups_by_mode)}
    pins = {"arch_hash": arch.hash, "arch_id": arch.id, **(extra_pins or {})}
    target = d / "arch.json"
    pin_f = d / "pins.json"
    if pin_f.exists():
        old = json.loads(pin_f.read_text())
        if old.get("arch_hash") != arch.hash:
            raise ConfigChanged(f"arch hash changed since run start ({old.get('arch_hash','')[:10]} -> {arch.hash[:10]}); "
                                f"start a new run dir or revert the config")
        for k, v in (extra_pins or {}).items():
            if old.get(k) != v:
                raise ConfigChanged(f"pinned input {k} changed since run start")
        return target
    tmp = target.with_suffix(".tmp")
    tmp.write_text(json.dumps(doc, indent=1, sort_keys=True))
    tmp.replace(target)
    pin_f.write_text(json.dumps(pins, indent=1, sort_keys=True))
    return target


def _knobs_to_json(ksp: KnobSpace) -> list[dict]:
    out = []
    for k in ksp.knobs:
        d = {"id": k.id, "group": k.group, "type": k.type, "default": thaw(k.default), "edit_backend": k.edit_backend,
             "shape": k.shape, "edit_args": thaw(k.edit_args), "cost": thaw(k.cost), "scope": k.scope,
             "source": k.source, "evidence": list(k.evidence), "available": k.available}
        if k.range is not None:
            d["range"] = list(k.range)
        if k.choices is not None:
            d["choices"] = list(k.choices)
        if k.decision_schema is not None:
            d["decision_schema"] = thaw(k.decision_schema)
        if k.novelty_ref is not None:
            d["novelty_ref"] = thaw(k.novelty_ref)
        if k.aware is not None:
            d["aware"] = k.aware
        out.append(d)
    return out

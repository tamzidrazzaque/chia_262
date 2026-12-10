"""Load and validate arch + knob YAML (schema uloop.arch/1, uloop.knobs/1) with extends / include / ${path} substitution.

CORE owns the canonical config loader; this one is the target-side implementation used by the backends and
tests and keeps the same on-disk format."""
from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from types import MappingProxyType
from typing import Any

import yaml
from jsonschema import Draft202012Validator

from .util import PKG, sha_obj

ARCH_DIR = PKG / "archs"
SCHEMA_DIR = PKG / "schema"
_VAR = re.compile(r"\$\{([A-Za-z0-9_]+)\}")


class ConfigError(ValueError):
    pass


def _freeze(o: Any):
    if isinstance(o, dict):
        return MappingProxyType({k: _freeze(v) for k, v in o.items()})
    if isinstance(o, list):
        return tuple(_freeze(v) for v in o)
    return o


def thaw(o: Any):
    if isinstance(o, (dict, MappingProxyType)):
        return {k: thaw(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [thaw(v) for v in o]
    return o


class _Loader(yaml.SafeLoader):
    pass


def _deep_merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def _subst(o: Any, env: dict[str, str]):
    if isinstance(o, str):
        def rep(m):
            if m.group(1) not in env:
                raise ConfigError(f"undefined path variable ${{{m.group(1)}}}")
            return env[m.group(1)]
        return _VAR.sub(rep, o)
    if isinstance(o, dict):
        return {k: _subst(v, env) for k, v in o.items()}
    if isinstance(o, list):
        return [_subst(v, env) for v in o]
    return o


def _read(path: Path) -> dict:
    class L(_Loader):
        pass

    def inc(loader, node):
        return {"include": loader.construct_scalar(node)}
    L.add_constructor("!include", inc)
    with open(path) as f:
        d = yaml.load(f, Loader=L)
    if not isinstance(d, dict):
        raise ConfigError(f"{path}: top level must be a mapping")
    return d


def _resolve(path: Path, stack: tuple = ()) -> dict:
    path = path.resolve()
    if path in stack:
        raise ConfigError(f"extends cycle at {path}")
    d = _read(path)
    if "extends" in d:
        parent = _resolve((path.parent / d["extends"]), stack + (path,))
        d = _deep_merge(parent, {k: v for k, v in d.items() if k != "extends"})
    return d


def _load_knobs(spec: Any, base: Path) -> dict:
    if isinstance(spec, dict) and set(spec) == {"include"}:
        inc = spec["include"]
        incs = [inc] if isinstance(inc, str) else list(inc)
        merged: dict = {"knobs": [], "constraints": []}
        for rel in incs:
            sub = _read((base / rel).resolve())
            if "include" in sub:  # nested includes
                sub = {**sub, **_load_knobs({"include": sub.pop("include")}, (base / rel).parent)}
            merged["knobs"] += sub.get("knobs", [])
            merged["constraints"] += sub.get("constraints", [])
            for k in ("groups_enabled_by_mode",):
                if k in sub:
                    merged[k] = sub[k]
        return merged
    return spec


def validate_arch_dict(d: dict) -> list[str]:
    errs = [f"{'/'.join(map(str, e.path))}: {e.message}" for e in
            Draft202012Validator(json.loads((SCHEMA_DIR / "arch.schema.json").read_text())).iter_errors(d)]
    kv = Draft202012Validator(json.loads((SCHEMA_DIR / "knobs.schema.json").read_text()))
    errs += [f"knobs/{'/'.join(map(str, e.path))}: {e.message}" for e in kv.iter_errors(d.get("knobs", {}))]
    ids = [k["id"] for k in d.get("knobs", {}).get("knobs", [])]
    dup = {i for i in ids if ids.count(i) > 1}
    if dup:
        errs.append(f"duplicate knob ids {sorted(dup)}")
    # closed label rule: every evaluator label must be one of CLOSED_LABELS or be explicitly disabled
    from ._compat import CLOSED_LABELS
    for ev in d.get("evaluators", []):
        if ev["label"] not in CLOSED_LABELS and ev.get("enabled", True):
            errs.append(f"evaluator {ev['id']}: label {ev['label']!r} outside the closed set and not disabled")
    for k in d.get("knobs", {}).get("knobs", []):
        if k["type"] == "int" and "range" in k:
            lo, hi = k["range"]
            dv = k["default"]
            vals = dv if isinstance(dv, list) else [dv]
            if any(not (lo <= v <= hi) for v in vals):
                errs.append(f"knob {k['id']}: default {dv} outside range {k['range']}")
        if k["type"] == "enum" and k["default"] not in k["choices"]:
            errs.append(f"knob {k['id']}: default {k['default']!r} not in choices")
    return errs


class Arch:
    """Frozen, hashed view of a resolved arch description (attribute access to top-level sections)."""

    def __init__(self, d: dict, source: Path | None = None):
        self._d = d
        self.source = source
        self.view = _freeze(d)
        self.hash = sha_obj(d)

    def __getattr__(self, k):
        try:
            return self.view[k]
        except KeyError:
            raise AttributeError(k) from None

    def get(self, k, default=None):
        return self.view.get(k, default)

    def as_dict(self) -> dict:
        return thaw(self.view)

    @property
    def knobs_list(self) -> list[dict]:
        return thaw(self.view["knobs"]["knobs"])

    def knob(self, kid: str) -> dict:
        for k in self.view["knobs"]["knobs"]:
            if k["id"] == kid:
                return thaw(k)
        raise KeyError(kid)

    def evaluator_cfg(self, kind: str) -> dict:
        for e in self.view["evaluators"]:
            if e["kind"] == kind or e["id"] == kind:
                return thaw(e)
        raise KeyError(kind)


def load_arch(name_or_path: str | Path, *, validate: bool = True) -> Arch:
    p = Path(name_or_path)
    if not p.suffix:
        p = ARCH_DIR / f"{name_or_path}.yaml"
    d = _resolve(p)
    paths = dict(d.get("paths", {}))
    d = _subst(d, paths)
    d["knobs"] = _load_knobs(d["knobs"], p.resolve().parent)
    d["knobs"].setdefault("schema", "uloop.knobs/1")
    if validate:
        errs = validate_arch_dict(d)
        if errs:
            raise ConfigError(f"{p.name}: " + "; ".join(errs[:12]))
    return Arch(d, p)


def list_archs() -> list[str]:
    return sorted(p.stem for p in ARCH_DIR.glob("*.yaml") if not p.stem.startswith("_"))

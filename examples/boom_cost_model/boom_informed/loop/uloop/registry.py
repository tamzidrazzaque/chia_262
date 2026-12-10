"""Name -> factory registries. Target code registers plugin classes here; the core never imports a
concrete backend. Plugin modules are named in arch.plugins.modules (or ULOOP_PLUGINS, colon-separated)
and imported by load_plugins(); each module registers on import (or exposes register())."""
from __future__ import annotations

import importlib
import os
from typing import Any, Callable


class Registry:
    def __init__(self, kind: str):
        self.kind = kind
        self._f: dict[str, Callable[..., Any]] = {}

    def register(self, name: str, factory: Callable[..., Any] | None = None):
        def deco(f):
            if name in self._f and self._f[name] is not f:
                raise KeyError(f"{self.kind} {name!r} already registered")
            self._f[name] = f
            return f
        return deco(factory) if factory is not None else deco

    def get(self, name: str) -> Callable[..., Any]:
        if name not in self._f:
            raise KeyError(f"unknown {self.kind} {name!r}; registered: {sorted(self._f)}")
        return self._f[name]

    def create(self, name: str, *a, **kw):
        return self.get(name)(*a, **kw)

    def names(self) -> list[str]:
        return sorted(self._f)

    def __contains__(self, n: str) -> bool:
        return n in self._f


EDIT_BACKENDS = Registry("edit backend")     # EditBackend
EVALUATORS = Registry("evaluator")           # Evaluator   (factory(arch, spec_dict, run_dir) -> Evaluator)
BASE_PREPARERS = Registry("base preparer")   # BasePreparer
BUILDERS = Registry("builder")               # Builder
VALIDATORS = Registry("validator")           # Validator
ANALYZERS = Registry("analyzer")             # Analyzer
SOURCES = Registry("candidate source")       # CandidateSource (factory(arch, **cfg))
PROPOSERS = Registry("proposer")             # Proposer        (factory(arch, **cfg))

_loaded: set[str] = set()


DEFAULT_PLUGIN_MODULES = ("uloop_targets",)      # TARGETS package; optional (absent in bare CORE test envs)


def _adapt_evaluator(cls):
    """Target evaluators are constructed (arch, workdir, ...) ; adapt to the core factory (arch, spec, run_dir)."""
    import inspect
    from pathlib import Path
    params = list(inspect.signature(cls.__init__).parameters)[1:]

    def factory(arch, spec, run_dir):
        kw = {}
        for p in params:
            if p == "arch":
                kw[p] = arch
            elif p in ("workdir", "work_dir", "run_dir", "root"):
                kw[p] = Path(run_dir) / "evaluators" / spec.id
            elif p in ("spec", "cfg", "config", "evaluator_cfg"):
                kw[p] = spec
        if "arch" not in kw and params:
            kw[params[0]] = arch
        ev = cls(**kw)
        if not hasattr(ev, "label"):
            ev.label = spec.label
        return ev
    return factory


def _adapt_class(cls):
    def f(*a, **kw):
        try:
            return cls(*a, **kw)
        except TypeError:
            return cls()
    return f


def _adapt_source(cls):
    import inspect
    params = inspect.signature(cls.__init__).parameters

    def factory(arch=None, **kw):
        kw = {k: v for k, v in kw.items() if k in params or any(p.kind is p.VAR_KEYWORD for p in params.values())}
        if "arch" in params:
            kw["arch"] = arch
        return cls(**kw)
    return factory


def _bridge_register_all(mod) -> None:
    """Modules exposing register_all(edit_dict, evaluator_dict, source_dict) (plain dict registries) are bridged."""
    edit, ev, src = {}, {}, {}
    mod.register_all(edit, ev, src)
    for name, f in edit.items():
        if name not in EDIT_BACKENDS:
            EDIT_BACKENDS.register(name, _adapt_class(f) if isinstance(f, type) else f)
    for name, f in ev.items():
        if name not in EVALUATORS:
            EVALUATORS.register(name, _adapt_evaluator(f) if isinstance(f, type) else f)
    for name, f in src.items():
        if name not in SOURCES:
            SOURCES.register(name, _adapt_source(f) if isinstance(f, type) else f)


def _dev_paths() -> None:
    """p8-loop dev layout: code/targets/uloop_targets next to code/uloop (the repo merges both under uloop/)."""
    import sys
    from pathlib import Path
    t = Path(__file__).resolve().parent.parent / "targets"
    if t.is_dir() and str(t) not in sys.path:
        sys.path.append(str(t))


def load_plugins(modules=()) -> list[str]:
    _dev_paths()
    mods = list(modules) + [m for m in os.environ.get("ULOOP_PLUGINS", "").split(":") if m]
    optional = set(DEFAULT_PLUGIN_MODULES) - set(mods)
    done = []
    for m in list(mods) + sorted(optional):
        if m in _loaded:
            continue
        try:
            mod = importlib.import_module(m)
        except ImportError:
            if m in optional:
                continue
            raise
        if hasattr(mod, "register_all"):
            _bridge_register_all(mod)
        if hasattr(mod, "register"):
            mod.register()
        _loaded.add(m)
        done.append(m)
    return done


def load_builtin() -> None:
    """Core-owned registrations (fake target + toy qemu-icount path + generic proposers)."""
    from . import toy  # noqa: F401  (registers fake/toy plugins)
    from .evaluators import fake, qemu_icount_core  # noqa: F401
    from .proposers import scripted, llm, composite  # noqa: F401

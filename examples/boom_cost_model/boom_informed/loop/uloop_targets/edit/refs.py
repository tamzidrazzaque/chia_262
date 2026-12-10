"""Locate read-only snapshots of CHIA modules we WRAP (Anish cost_model/boom_model/tuning_search, Corey vector_cost_model).
Search order: $ULOOP_CHIA_REF, <targets_root>/.ref (tools/fetch_ref.sh, git show only), then an installed `chia` package."""
from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

from ..util import PKG


class RefMissing(RuntimeError):
    pass


def ref_roots() -> list[Path]:
    out = []
    if os.environ.get("ULOOP_CHIA_REF"):
        out.append(Path(os.environ["ULOOP_CHIA_REF"]))
    out.append(PKG.parent / ".ref")
    return out


def find(rel: str) -> Path:
    for r in ref_roots():
        if (r / rel).is_file():
            return r / rel
    raise RefMissing(f"{rel} not found under {[str(r) for r in ref_roots()]}; run uloop_targets/tools/fetch_ref.sh")


def load(rel: str, name: str):
    """Import a snapshot file as module `name` (cached). Adds its directory to sys.path for sibling imports (Corey's module)."""
    if rel.startswith(("chia/", "examples/boom_cost_model/")):
        install_chia_namespace()
        return importlib.import_module(rel[:-3].replace("/", "."))
    if name in sys.modules:
        return sys.modules[name]
    p = find(rel)
    sys.path.insert(0, str(p.parent))
    try:
        spec = importlib.util.spec_from_file_location(name, p)
        m = importlib.util.module_from_spec(spec)
        sys.modules[name] = m
        spec.loader.exec_module(m)
    finally:
        sys.path.remove(str(p.parent))
    return m


def anish_boom_model():
    return load("chia/chipyard/boom_model.py", "uloop_ref_boom_model")


def corey_vector_cost_model():
    return load("examples/rocket_cost_model/vector_cost_model.py", "uloop_ref_vector_cost_model")


def install_chia_namespace() -> None:
    """Make `chia.chipyard.*` and `examples.boom_cost_model.*` importable from the read-only snapshots WITHOUT the real package
    (whose __init__ pulls ray). Only used to import Anish's/Corey's pure-python modules."""
    import types
    root = None
    for r in ref_roots():
        if (r / "chia" / "chipyard" / "cost_model.py").is_file():
            root = r
            break
    if root is None:
        raise RefMissing("chia snapshot missing; run tools/fetch_ref.sh")
    for name, path in (("chia", root / "chia"), ("chia.chipyard", root / "chia" / "chipyard"),
                       ("examples", root / "examples"), ("examples.boom_cost_model", root / "examples" / "boom_cost_model")):
        if name not in sys.modules:
            m = types.ModuleType(name)
            m.__path__ = [str(path)]
            sys.modules[name] = m

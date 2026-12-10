"""uloop_targets: TARGET-side plugins (archs, knobs, edit backends, evaluators, candidate sources) for the unified
cost-model loop. Everything target-specific is data (archs/*.yaml, knobs/*.yaml) plus classes registered by name here."""
from __future__ import annotations

__version__ = "0.1.0"


def register_all(edit_registry: dict | None = None, evaluator_registry: dict | None = None,
                 source_registry: dict | None = None):
    """Fill the CORE registries (plain dicts name -> factory). Returns the three dicts."""
    from .edit import EDIT_BACKENDS
    from .evaluators import EVALUATORS
    from .proposers.sources import SOURCES
    for dst, src in ((edit_registry, EDIT_BACKENDS), (evaluator_registry, EVALUATORS), (source_registry, SOURCES)):
        if dst is not None:
            dst.update(src)
    return EDIT_BACKENDS, EVALUATORS, SOURCES

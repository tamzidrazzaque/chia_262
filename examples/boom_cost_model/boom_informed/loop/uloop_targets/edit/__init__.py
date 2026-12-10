"""Edit-backend registry: name -> class. CORE dispatches on knob.edit_backend; the composite builds one compiler per candidate."""
from .base import EditContext, Plan, PlanBackend
from .builder import BuildUnavailable, GccBuilder
from .composite import BACKENDS, CompositeEditBackend, EditError
from .gates import GateError

EDIT_BACKENDS = {b.name: b for b in BACKENDS}
EDIT_BACKENDS["composite"] = CompositeEditBackend

__all__ = ["EDIT_BACKENDS", "CompositeEditBackend", "EditContext", "EditError", "GateError", "GccBuilder", "BuildUnavailable", "Plan", "PlanBackend"]

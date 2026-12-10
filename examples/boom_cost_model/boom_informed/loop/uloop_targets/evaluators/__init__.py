"""Evaluator registry keyed by arch evaluator `kind` (CORE builds instances from arch.evaluators[] via these factories)."""
from .anish_import import AnishImportEvaluator
from .chia_simrunner import ChiaSimRunnerEvaluator
from .f2_request import F2RequestEvaluator
from .qemu_icount import QemuIcountEvaluator
from .rtl_hpm import RtlHpmEvaluator
from .rtl_sampled import RtlSampledEvaluator
from .static import StaticEvaluator

EVALUATORS = {
    "qemu-icount": QemuIcountEvaluator,
    "rtl-sampled": RtlSampledEvaluator,
    "rtl-hpm": RtlHpmEvaluator,
    "f2-request": F2RequestEvaluator,
    "chia-simrunner": ChiaSimRunnerEvaluator,
    "anish-import": AnishImportEvaluator,
    "static": StaticEvaluator,
}

__all__ = ["EVALUATORS", *[c.__name__ for c in EVALUATORS.values()]]

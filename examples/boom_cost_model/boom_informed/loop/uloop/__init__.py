"""uloop: unified, retargetable per-benchmark cost-model optimization loop on CHIA.

Import the CHIA binding FIRST: target plugins may install a read-only `chia` snapshot namespace (uloop_targets.edit.refs),
which must never shadow the real chia package when that is importable."""
from . import chia_compat  # noqa: F401

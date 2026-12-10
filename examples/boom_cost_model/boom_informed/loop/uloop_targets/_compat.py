"""Import the CORE interface contract from wherever it lives (uloop.interfaces in the repo, interfaces.py in p8-loop/code)."""
from __future__ import annotations
import sys
from pathlib import Path

try:  # repo layout
    from uloop.interfaces import *  # type: ignore  # noqa: F401,F403
    from uloop import interfaces as _I  # type: ignore
except Exception:  # p8-loop layout: code/interfaces.py
    _code = Path(__file__).resolve().parents[2]
    if str(_code) not in sys.path:
        sys.path.insert(0, str(_code))
    import interfaces as _I  # type: ignore

CLOSED_LABELS = _I.CLOSED_LABELS
Measurement = _I.Measurement
BinaryArtifact = _I.BinaryArtifact
CompilerSpec = _I.CompilerSpec
Proposal = _I.Proposal
EvalRequest = _I.EvalRequest
EvalTicket = _I.EvalTicket
EvalResult = _I.EvalResult
ProposalContext = _I.ProposalContext

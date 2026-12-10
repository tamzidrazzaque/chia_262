"""CandidateSource registry: name -> class."""
from .anish import AnishSource
from .corey import CoreySource
from .scripted import ScriptedSource, generalized_model
from .uarch import UarchSource

SOURCES = {"anish": AnishSource, "corey": CoreySource, "uarch": UarchSource, "scripted": ScriptedSource}
__all__ = ["SOURCES", "AnishSource", "CoreySource", "UarchSource", "ScriptedSource", "generalized_model"]

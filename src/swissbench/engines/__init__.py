"""Wrappers for the pairing engines."""

from swissbench.engines.base import (
    EngineExecutionError,
    EngineResult,
    EngineTimeoutError,
    EngineWrapper,
)
from swissbench.engines.position import Feature, Position
from swissbench.engines.wrappers import (
    BbpPairingsEngine,
    BragdEngine,
    CaissifyEngine,
    ChesspairingEngine,
    EchecsEngine,
    FideSwissEngine,
    GacruxEngine,
    GridSwissEngine,
    OpenPairingEngine,
    PairingCoreEngine,
    Py4SwissEngine,
)

__all__ = [
    "BbpPairingsEngine",
    "BragdEngine",
    "CaissifyEngine",
    "ChesspairingEngine",
    "EchecsEngine",
    "EngineExecutionError",
    "EngineResult",
    "EngineTimeoutError",
    "EngineWrapper",
    "Feature",
    "FideSwissEngine",
    "GacruxEngine",
    "GridSwissEngine",
    "OpenPairingEngine",
    "PairingCoreEngine",
    "Position",
    "Py4SwissEngine",
]

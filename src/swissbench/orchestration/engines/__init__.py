"""Wrappers for the pairing engines."""

from swissbench.orchestration.engines.base import (
    EngineExecutionError,
    EngineTimeoutError,
    EngineWrapper,
)
from swissbench.orchestration.engines.position import Feature, Position
from swissbench.orchestration.engines.wrappers import (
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

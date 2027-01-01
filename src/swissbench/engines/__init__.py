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

_engine_classes = (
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
ENGINES = frozendict({engine.name: engine for engine in _engine_classes})

__all__ = ["ENGINES"]

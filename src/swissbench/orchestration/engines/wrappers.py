from pathlib import Path
from typing import override

from swissbench.orchestration.engines.cli import CliEngineWrapper
from swissbench.orchestration.engines.paths import (
    ADAPTERS,
    BIN,
    find_program,
    find_python,
)
from swissbench.orchestration.engines.position import Feature
from swissbench.orchestration.engines.worker import WorkerEngineWrapper


class BbpPairingsEngine(CliEngineWrapper):
    """Engine wrapper for bbpPairings."""

    name = "bbpPairings"
    methods = frozenset({"dutch"})

    @override
    def _get_command(self, trf_file: Path, pairings_file: Path) -> list[str | Path]:
        program = find_program("bbpPairings")
        return [program, "--dutch", trf_file, "-p", pairings_file]


class ChesspairingEngine(CliEngineWrapper):
    """Engine wrapper for chesspairing."""

    name = "chesspairing"
    methods = frozenset({"dutch", "dubov", "burstein"})

    @override
    def _get_command(self, trf_file: Path, pairings_file: Path) -> list[str | Path]:
        program = find_program("chesspairing")
        return [program, "pair", f"--{self._method}", trf_file, "-o", pairings_file]


class BragdEngine(WorkerEngineWrapper):
    """Engine wrapper for bragd."""

    name = "bragd"
    methods = frozenset({"dutch"})
    unsupported_features = frozenset(
        {Feature.ACCELERATION, Feature.FORBIDDEN_PAIRS, Feature.CUSTOM_SCORING}
    )
    _RUNTIME = ()
    _DEFAULT_ADAPTER = BIN / "bragd-adapter"


class CaissifyEngine(WorkerEngineWrapper):
    """Engine wrapper for caissify-pairings."""

    name = "caissify-pairings"
    methods = frozenset({"dutch"})
    unsupported_features = frozenset(
        {Feature.ACCELERATION, Feature.FORBIDDEN_PAIRS, Feature.CUSTOM_SCORING}
    )
    _RUNTIME = (find_python("caissify"),)
    _DEFAULT_ADAPTER = ADAPTERS / "caissify_worker.py"


class EchecsEngine(WorkerEngineWrapper):
    """Engine wrapper for @echecs/swiss."""

    name = "echecs"
    methods = frozenset({"dutch", "dubov", "burstein"})
    unsupported_features = frozenset(Feature)
    _RUNTIME = ("node",)
    _DEFAULT_ADAPTER = ADAPTERS / "echecs" / "worker.mjs"


class FideSwissEngine(WorkerEngineWrapper):
    """Engine wrapper for fide-swiss-pairing-engine."""

    name = "fide-swiss"
    methods = frozenset({"dutch", "dubov", "burstein"})
    _RUNTIME = ("java", "-jar")
    _DEFAULT_ADAPTER = BIN / "fide-swiss-adapter.jar"


class GacruxEngine(WorkerEngineWrapper):
    """Engine wrapper for Gacrux."""

    name = "gacrux"
    methods = frozenset({"dutch"})
    _RUNTIME = (find_python("gacrux"),)
    _DEFAULT_ADAPTER = ADAPTERS / "gacrux_worker.py"


class GridSwissEngine(WorkerEngineWrapper):
    """Engine wrapper for @openpairings/gridswiss."""

    name = "gridswiss"
    methods = frozenset({"dutch", "burstein"})
    unsupported_features = frozenset(
        {Feature.REQUESTED_BYES, Feature.ACCELERATION, Feature.CUSTOM_SCORING}
    )
    _RUNTIME = ("node",)
    _DEFAULT_ADAPTER = ADAPTERS / "gridswiss" / "worker.mjs"


class OpenPairingEngine(WorkerEngineWrapper):
    """Engine wrapper for openpairing-php."""

    name = "openpairing-php"
    methods = frozenset({"dutch", "burstein"})
    _RUNTIME = ("php",)
    _DEFAULT_ADAPTER = ADAPTERS / "openpairing" / "worker.php"


class PairingCoreEngine(WorkerEngineWrapper):
    """Engine wrapper for pairing-core."""

    name = "pairing-core"
    methods = frozenset({"dutch", "dubov", "burstein"})
    unsupported_features = frozenset(
        {Feature.ACCELERATION, Feature.FORBIDDEN_PAIRS, Feature.CUSTOM_SCORING}
    )
    _RUNTIME = (find_python("pairing_core"),)
    _DEFAULT_ADAPTER = ADAPTERS / "pairing_core_worker.py"


class Py4SwissEngine(WorkerEngineWrapper):
    """Engine wrapper for py4swiss."""

    name = "py4swiss"
    methods = frozenset({"dutch", "dubov", "burstein"})
    _RUNTIME = (find_python("py4swiss"),)
    _DEFAULT_ADAPTER = ADAPTERS / "py4swiss_worker.py"

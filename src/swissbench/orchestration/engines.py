import contextlib
import json
import subprocess
import sys
import tempfile
import threading
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass
from pathlib import Path
from types import TracebackType
from typing import ClassVar, Self, override

import trfparse
from trfparse import Color

from swissbench.common.pairing import PairingNumbers

_ROOT = Path(__file__).parents[3]
_ADAPTERS = _ROOT / "adapters"
_ENGINES = _ROOT / ".engines"
_BIN = _ENGINES / "bin"


def _venv_python(name: str) -> str:
    """Return the interpreter of the virtual environment of an engine."""
    python = "Scripts/python.exe" if sys.platform == "win32" else "bin/python"
    return str(_ENGINES / "venvs" / name / python)


class EngineExecutionError(RuntimeError):
    """General error for pairing with an engine."""


class EngineTimeoutError(EngineExecutionError):
    """Timeout error for pairing with an engine."""


class EngineWrapper(ABC):
    """Wrapper for a pairing engine."""

    name: str
    methods: frozenset[str]

    def __init__(self, method: str) -> None:
        """Initialize the instance."""
        if method not in self.methods:
            error_message = f"Unsupported method: {method} for {type(self).__name__}"
            raise ValueError(error_message)
        self._method = method

    @abstractmethod
    def __call__(self, trf_file: Path, *, timeout: float) -> list[PairingNumbers]:
        """Generate pairings for the given TRF file."""

    def start(self) -> None:  # noqa: B027
        """Acquire the resources needed by the engine."""

    def close(self) -> None:  # noqa: B027
        """Release the resources held by the engine."""

    def __enter__(self) -> Self:
        """Start the engine."""
        self.start()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Close the engine."""
        self.close()


class CliEngineWrapper(EngineWrapper, ABC):
    """Wrapper for a pairing engine operating via a CLI tool."""

    _COMMAND_TEMPLATE: ClassVar[tuple[str, ...]]
    _NO_LEGAL_PAIRINGS_CODE: int

    def _get_command(self, input_file: str, output_file: str) -> list[str]:
        """Return the command to run the pairing engine."""
        return [
            arg.format(method=self._method, input=input_file, output=output_file)
            for arg in self._COMMAND_TEMPLATE
        ]

    @override
    def __call__(self, trf_file: Path, *, timeout: float) -> list[PairingNumbers]:
        """Generate pairings for the given TRF file."""
        with tempfile.TemporaryDirectory() as tmp:
            pairings_file = Path(tmp) / "pairings.txt"
            command = self._get_command(str(trf_file), str(pairings_file))

            try:
                result = subprocess.run(  # noqa: S603
                    command,
                    check=False,
                    timeout=timeout,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            except subprocess.TimeoutExpired as e:
                error_message = f"{type(self).__name__} timed out"
                raise EngineTimeoutError(error_message) from e
            except OSError as e:
                error_message = f"{type(self).__name__} failed: {e}"
                raise EngineExecutionError(error_message) from e

            status_code = result.returncode
            if status_code not in (0, self._NO_LEGAL_PAIRINGS_CODE):
                error_message = f"{type(self).__name__} failed: Code {status_code}"
                raise EngineExecutionError(error_message)

            if status_code == self._NO_LEGAL_PAIRINGS_CODE:
                return []
            if not pairings_file.is_file():
                error_message = f"{type(self).__name__} failed: File not found"
                raise EngineExecutionError(error_message)

            try:
                return PairingNumbers.from_file(pairings_file)
            except ValueError as e:
                error_message = f"{type(self).__name__} failed: {e}"
                raise EngineExecutionError(error_message) from e


class WorkerEngineWrapper[T: WorkerRequest](EngineWrapper, ABC):
    """Wrapper for a pairing engine running in a long living process."""

    _COMMAND_TEMPLATE: tuple[str, ...]
    _DEFAULT_ADAPTER: Path

    def __init__(self, method: str, *, adapter: Path | None = None) -> None:
        """Initialize the instance."""
        super().__init__(method)
        self._adapter = adapter or self._DEFAULT_ADAPTER
        self._process: subprocess.Popen[str] | None = None

    @abstractmethod
    def _get_request(self, trf_file: Path) -> T:
        """Return the request for the given TRF."""

    @override
    def __call__(self, trf_file: Path, *, timeout: float) -> list[PairingNumbers]:
        """Generate pairings for the given position."""
        request = json.dumps(asdict(self._get_request(trf_file)))
        self.start()
        process = self._process

        if process is None or process.stdin is None or process.stdout is None:
            error_message = f"{type(self).__name__} is not running"
            raise EngineExecutionError(error_message)

        expired = threading.Event()

        def expire() -> None:
            expired.set()
            process.kill()

        timer = threading.Timer(timeout, expire)
        timer.start()

        try:
            process.stdin.write(request + "\n")
            process.stdin.flush()
            reply = json.loads(process.stdout.readline())
            if "error" in reply:
                raise ValueError(reply["error"])  # noqa: TRY301
            return [PairingNumbers(*pair) for pair in reply["result"]]
        except (OSError, ValueError, KeyError, TypeError) as e:
            self.close()
            timed_out = expired.is_set()
            error_type = EngineTimeoutError if timed_out else EngineExecutionError
            error_message = f"{type(self).__name__} failed: {e}"
            raise error_type(error_message) from e
        finally:
            timer.cancel()

    def _get_command(self) -> list[str]:
        """Return the command to run the pairing engine."""
        return [arg.format(adapter=self._adapter) for arg in self._COMMAND_TEMPLATE]

    @override
    def start(self) -> None:
        """Start the worker, unless it is running."""
        if self._process is not None and self._process.poll() is None:
            return
        self.close()

        self._process = subprocess.Popen(  # noqa: S603
            self._get_command(),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        )

    @override
    def close(self) -> None:
        """Stop the worker."""
        if self._process is None:
            return
        self._process.kill()

        with contextlib.suppress(OSError):
            self._process.communicate()
        self._process = None


@dataclass(frozen=True, slots=True)
class WorkerRequest:
    """Request to an engine worker."""

    method: str


@dataclass(frozen=True, slots=True)
class TrfFileRequest(WorkerRequest):
    """Request containing the path to a TRF file."""

    method: str
    trf_file: str


@dataclass(frozen=True, slots=True)
class PlayerHistory:
    """A player with one (opponent, color, result) entry per past round."""

    number: int
    rating: int
    history: list[tuple[int, str, str]]


@dataclass(frozen=True, slots=True)
class HistoryRequest(WorkerRequest):
    """Request containing the tournament for libraries without a TRF reader."""

    rounds: int
    initial_color: str
    absent: list[int]
    players: list[PlayerHistory]


def _get_history_request(method: str, trf_file: Path) -> HistoryRequest:
    """Convert a TRF file to a history request."""
    trf = trfparse.load(trf_file)

    if trf.accelerations or trf.forbidden_groups or trf.scoring:
        error_message = "Acceleration, forbidden pairs and scoring are not supported"
        raise EngineExecutionError(error_message)

    players = [
        PlayerHistory(
            number=player.number,
            rating=player.rating or 0,
            history=[
                (
                    r.opponent,
                    "-" if r.color is None else "w" if r.color == Color.WHITE else "b",
                    str(r.result),
                )
                for r in player.rounds
            ],
        )
        for player in sorted(trf.players, key=lambda player: player.number)
    ]
    round_number = max(len(player.history) for player in players) + 1

    return HistoryRequest(
        method=method,
        rounds=trf.rounds or 0,
        initial_color="white" if trf.initial_color == Color.WHITE else "black",
        absent=[bye.number for bye in trf.byes if bye.round_number == round_number],
        players=players,
    )


class BbpPairingsEngine(CliEngineWrapper):
    """Engine wrapper for bbpPairings."""

    name = "bbpPairings"
    methods = frozenset({"dutch"})
    _COMMAND_TEMPLATE = (
        str(_BIN / "bbpPairings"),
        "--dutch",
        "{input}",
        "-p",
        "{output}",
    )
    _NO_LEGAL_PAIRINGS_CODE = 1


class ChesspairingEngine(CliEngineWrapper):
    """Engine wrapper for chesspairing."""

    name = "chesspairing"
    methods = frozenset({"dutch", "dubov", "burstein"})
    _COMMAND_TEMPLATE = (
        str(_BIN / "chesspairing"),
        "pair",
        "--{method}",
        "{input}",
        "-o",
        "{output}",
    )
    _NO_LEGAL_PAIRINGS_CODE = 1


class Py4SwissEngine(WorkerEngineWrapper[TrfFileRequest]):
    """Engine wrapper for py4swiss."""

    name = "py4swiss"
    methods = frozenset({"dutch", "dubov", "burstein"})
    _COMMAND_TEMPLATE = (_venv_python("py4swiss"), "{adapter}")
    _DEFAULT_ADAPTER = _ADAPTERS / "py4swiss" / "worker.py"

    @override
    def _get_request(self, trf_file: Path) -> TrfFileRequest:
        """Return the request for the given TRF."""
        return TrfFileRequest(method=self._method, trf_file=str(trf_file))


class EchecsEngine(WorkerEngineWrapper[HistoryRequest]):
    """Engine wrapper for @echecs/swiss."""

    name = "echecs"
    methods = frozenset({"dutch", "dubov", "burstein"})
    _COMMAND_TEMPLATE = ("node", "{adapter}")
    _DEFAULT_ADAPTER = _ADAPTERS / "echecs" / "worker.mjs"

    @override
    def _get_request(self, trf_file: Path) -> HistoryRequest:
        """Return the request for the given TRF."""
        return _get_history_request(self._method, trf_file)


class GridSwissEngine(WorkerEngineWrapper[HistoryRequest]):
    """Engine wrapper for @openpairings/gridswiss."""

    name = "gridswiss"
    methods = frozenset({"dutch", "burstein"})
    _COMMAND_TEMPLATE = ("node", "{adapter}")
    _DEFAULT_ADAPTER = _ADAPTERS / "gridswiss" / "worker.mjs"

    @override
    def _get_request(self, trf_file: Path) -> HistoryRequest:
        """Return the request for the given TRF."""
        return _get_history_request(self._method, trf_file)


class OpenPairingEngine(WorkerEngineWrapper[TrfFileRequest]):
    """Engine wrapper for openpairing-php."""

    name = "openpairing-php"
    methods = frozenset({"dutch", "burstein"})
    _COMMAND_TEMPLATE = ("php", "{adapter}")
    _DEFAULT_ADAPTER = _ADAPTERS / "openpairing" / "worker.php"

    @override
    def _get_request(self, trf_file: Path) -> TrfFileRequest:
        """Return the request for the given TRF."""
        return TrfFileRequest(method=self._method, trf_file=str(trf_file))


class PairingCoreEngine(WorkerEngineWrapper[HistoryRequest]):
    """Engine wrapper for pairing-core."""

    name = "pairing-core"
    methods = frozenset({"dutch", "dubov", "burstein"})
    _COMMAND_TEMPLATE = (_venv_python("pairing_core"), "{adapter}")
    _DEFAULT_ADAPTER = _ADAPTERS / "pairing_core" / "worker.py"

    @override
    def _get_request(self, trf_file: Path) -> HistoryRequest:
        """Return the request for the given TRF."""
        return _get_history_request(self._method, trf_file)


@dataclass(frozen=True, slots=True)
class CaissifyRequest(TrfFileRequest):
    """Request for caissify-pairings, which misses some records of the TRF."""

    initial_color: str
    rounds: int
    absent: list[int]


class CaissifyEngine(WorkerEngineWrapper[CaissifyRequest]):
    """Engine wrapper for caissify-pairings."""

    name = "caissify-pairings"
    methods = frozenset({"dutch"})
    _COMMAND_TEMPLATE = (_venv_python("caissify"), "{adapter}")
    _DEFAULT_ADAPTER = _ADAPTERS / "caissify" / "worker.py"

    @override
    def _get_request(self, trf_file: Path) -> CaissifyRequest:
        """Return the request for the given TRF."""
        trf = trfparse.load(trf_file)
        return CaissifyRequest(
            method=self._method,
            trf_file=str(trf_file),
            initial_color="white" if trf.initial_color == Color.WHITE else "black",
            rounds=trf.rounds or 0,
            absent=_get_history_request(self._method, trf_file).absent,
        )


class FideSwissEngine(CliEngineWrapper):
    """Engine wrapper for fide-swiss-pairing-engine."""

    name = "fide-swiss"
    methods = frozenset({"dutch", "dubov", "burstein"})
    _COMMAND_TEMPLATE = (
        "java",
        "-jar",
        str(_BIN / "fide-swiss.jar"),
        "--{method}",
        "{input}",
        "-p",
        "{output}",
    )
    _NO_LEGAL_PAIRINGS_CODE = 1


class GacruxEngine(CliEngineWrapper):
    """Engine wrapper for Gacrux."""

    name = "gacrux"
    methods = frozenset({"dutch"})
    _COMMAND_TEMPLATE = (
        _venv_python("gacrux"),
        "-m",
        "gacrux.pairingchecker",
        "-i",
        "{input}",
        "-o",
        "{output}",
        "-p",
        "-F",
        "TXT",
        "-m",
        "{method}",
    )
    _NO_LEGAL_PAIRINGS_CODE = 1


class BragdEngine(CliEngineWrapper):
    """Engine wrapper for bragd."""

    name = "bragd"
    methods = frozenset({"dutch"})
    _COMMAND_TEMPLATE = (str(_BIN / "bragd-adapter"), "{input}", "{output}")
    _NO_LEGAL_PAIRINGS_CODE = 1

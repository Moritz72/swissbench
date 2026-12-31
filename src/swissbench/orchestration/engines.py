import contextlib
import json
import subprocess
import tempfile
import threading
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass
from pathlib import Path
from types import TracebackType
from typing import ClassVar, Self, override

from swissbench.common.pairing import PairingNumbers

_ADAPTERS = Path(__file__).parents[3] / "adapters"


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


class BbpPairingsEngine(CliEngineWrapper):
    """Engine wrapper for bbpPairings."""

    name = "bbpPairings"
    methods = frozenset({"dutch"})
    _COMMAND_TEMPLATE = (
        "bbpPairings",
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
        "chesspairing",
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
    _COMMAND_TEMPLATE = ("python", "{adapter}")
    _DEFAULT_ADAPTER = _ADAPTERS / "py4swiss" / "worker.py"

    @override
    def _get_request(self, trf_file: Path) -> TrfFileRequest:
        """Return the request for the given TRF."""
        return TrfFileRequest(method=self._method, trf_file=str(trf_file))

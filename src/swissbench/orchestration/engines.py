import subprocess
import tempfile
from abc import ABC, abstractmethod
from pathlib import Path
from typing import ClassVar, override

from swissbench.common.pairing import PairingNumbers


class EngineExecutionError(RuntimeError):
    """General error for pairing with an engine."""


class EngineTimeoutError(EngineExecutionError):
    """Timeout error for pairing with an engine."""


class EngineWrapper(ABC):
    """Wrapper for a pairing engine."""

    name: str
    _methods: frozenset[str]

    def __init__(self, method: str) -> None:
        """Initialize the instance."""
        if method not in self._methods:
            error_message = f"Unsupported method: {method} for {type(self).__name__}"
            raise ValueError(error_message)
        self._method = method

    @abstractmethod
    def __call__(self, trf_file: Path, *, timeout: float) -> list[PairingNumbers]:
        """Generate pairings for the given TRF file."""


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


class BbpPairingsEngine(CliEngineWrapper):
    """Engine wrapper for bbpPairings."""

    name = "bbpPairings"
    _methods = frozenset({"dutch"})
    _COMMAND_TEMPLATE = (
        "bbpPairings",
        "--dutch",
        "{input}",
        "-p",
        "{output}",
    )
    _NO_LEGAL_PAIRINGS_CODE = 1


class ChesspairingDutchEngine(CliEngineWrapper):
    """Engine wrapper for chesspairing."""

    name = "chesspairing"
    _methods = frozenset({"dutch", "dubov", "burstein"})
    _COMMAND_TEMPLATE = (
        "chesspairing",
        "pair",
        "--{method}",
        "{input}",
        "-o",
        "{output}",
    )
    _NO_LEGAL_PAIRINGS_CODE = 1


class Py4SwissDutchEngine(CliEngineWrapper):
    """Engine wrapper for py4swiss."""

    name = "py4swiss"
    _methods = frozenset({"dutch", "dubov", "burstein"})
    _COMMAND_TEMPLATE = (
        "py4swiss",
        "-e",
        "{method}",
        "-t",
        "{input}",
        "-p",
        "{output}",
    )
    _NO_LEGAL_PAIRINGS_CODE = 1

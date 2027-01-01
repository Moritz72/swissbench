import subprocess
import tempfile
from abc import ABC, abstractmethod
from pathlib import Path
from typing import ClassVar, override

from swissbench.common.pairing import PairingNumbers
from swissbench.engines.base import (
    EngineExecutionError,
    EngineTimeoutError,
    EngineWrapper,
)
from swissbench.engines.position import Position
from swissbench.engines.stopwatch import Stopwatch


class CliEngineWrapper(EngineWrapper, ABC):
    """Wrapper for an engine which ships its own command line program."""

    _NO_LEGAL_PAIRINGS_CODE: ClassVar[int] = 1

    @abstractmethod
    def _get_command(self, trf_file: Path, pairings_file: Path) -> list[str | Path]:
        """Return the command to run the pairing engine."""

    @override
    def _pair(
        self, position: Position, *, timeout: float, stopwatch: Stopwatch
    ) -> list[PairingNumbers]:
        """Generate pairings by running the program."""
        with tempfile.TemporaryDirectory() as directory:
            pairings_file = Path(directory) / "pairings.txt"
            command = self._get_command(position.trf_file, pairings_file)

            try:
                with stopwatch.measure():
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

            if result.returncode == self._NO_LEGAL_PAIRINGS_CODE:
                return []
            if result.returncode != 0:
                error_message = f"{type(self).__name__} failed: {result.returncode=}"
                raise EngineExecutionError(error_message)

            try:
                return PairingNumbers.from_file(pairings_file)
            except (OSError, ValueError) as e:
                error_message = f"{type(self).__name__} failed: {e}"
                raise EngineExecutionError(error_message) from e

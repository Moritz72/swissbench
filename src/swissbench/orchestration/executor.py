from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import NamedTuple

from swissbench.common.pairing import PairingNumbers
from swissbench.orchestration.engines import (
    EngineExecutionError,
    EngineWrapper,
)


class EngineResult(NamedTuple):
    """Result of a pairing process."""

    success: list[PairingNumbers]
    error: EngineExecutionError | None = None


class Executor:
    """Executor for pairing with multiple engines in parallel."""

    def __init__(self, engines: dict[str, EngineWrapper], *, timeout: float) -> None:
        """Initialize the instance."""
        self._engines = engines
        self._timeout = timeout

    def run(self, trf_file: Path) -> dict[str, EngineResult]:
        """Run the pairing process for the given TRF for all engines in parallel."""
        results = {}

        with ThreadPoolExecutor(max_workers=len(self._engines)) as runner:
            futures = {
                runner.submit(engine, trf_file, timeout=self._timeout): name
                for name, engine in self._engines.items()
            }

            for future in as_completed(futures):
                name = futures[future]

                try:
                    results[name] = EngineResult(success=future.result())
                except EngineExecutionError as e:
                    results[name] = EngineResult(success=[], error=e)

        return results

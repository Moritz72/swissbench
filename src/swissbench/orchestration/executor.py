from concurrent.futures import ThreadPoolExecutor, as_completed

from swissbench.engines.base import EngineResult, EngineWrapper
from swissbench.engines.position import Position


class Executor:
    """Executor for pairing with multiple engines in parallel."""

    def __init__(self, engines: dict[str, EngineWrapper], *, timeout: float) -> None:
        """Initialize the instance."""
        self._engines = engines
        self._timeout = timeout

    def run(self, position: Position) -> dict[str, EngineResult]:
        """Run the pairing process for the position for all engines in parallel."""
        results = {}

        with ThreadPoolExecutor(max_workers=len(self._engines)) as runner:
            futures = {
                runner.submit(engine, position, timeout=self._timeout): name
                for name, engine in self._engines.items()
            }

            for future in as_completed(futures):
                results[futures[future]] = future.result()

        return results

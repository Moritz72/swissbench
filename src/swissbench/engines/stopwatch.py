import time
from collections.abc import Generator
from contextlib import contextmanager


class Stopwatch:
    """Measures the time which an engine takes to answer."""

    def __init__(self) -> None:
        """Initialize the instance."""
        self.duration = 0.0

    @contextmanager
    def measure(self) -> Generator[None]:
        """Set the duration to the time spent inside of this context."""
        start = time.perf_counter()

        try:
            yield
        finally:
            self.duration = time.perf_counter() - start

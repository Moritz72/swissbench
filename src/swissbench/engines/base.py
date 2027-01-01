import time
from abc import ABC, abstractmethod
from types import TracebackType
from typing import NamedTuple, Self

from swissbench.common.pairing import PairingNumbers
from swissbench.engines.position import Feature, Position


class EngineExecutionError(RuntimeError):
    """General error for pairing with an engine."""


class EngineTimeoutError(EngineExecutionError):
    """Timeout error for pairing with an engine."""


class EngineResult(NamedTuple):
    """Result of a pairing process."""

    success: list[PairingNumbers]
    duration: float  # in seconds
    error: EngineExecutionError | None = None


class EngineWrapper(ABC):
    """Wrapper for a pairing engine."""

    name: str
    methods: frozenset[str]
    unsupported_features: frozenset[Feature] = frozenset()

    def __init__(self, method: str) -> None:
        """Initialize the instance."""
        if method not in self.methods:
            error_message = f"Unsupported method: {method} for {type(self).__name__}"
            raise ValueError(error_message)

        self._method = method

    def __call__(self, position: Position, *, timeout: float) -> EngineResult:
        """Generate pairings for the given position and measure the time it takes."""
        start = time.perf_counter()

        try:
            self._check_features(position)
            pairing_numbers = self._pair(position, timeout=timeout)
        except EngineExecutionError as e:
            duration = time.perf_counter() - start
            return EngineResult(success=[], duration=duration, error=e)

        duration = time.perf_counter() - start
        return EngineResult(success=pairing_numbers, duration=duration)

    def _check_features(self, position: Position) -> None:
        """Raise an error if the position uses features which are not supported."""
        unsupported = position.features & self.unsupported_features

        if unsupported:
            features = ", ".join(sorted(unsupported))
            error_message = f"{type(self).__name__} does not support: {features}"
            raise EngineExecutionError(error_message)

    @abstractmethod
    def _pair(self, position: Position, *, timeout: float) -> list[PairingNumbers]:
        """Generate pairings for a position with only supported features."""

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

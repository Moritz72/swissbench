from collections.abc import Hashable, Iterable, Mapping
from dataclasses import dataclass
from typing import Protocol, Self

from swissbench.common.pairing import Pairings
from swissbench.common.trf import Trf

type Evaluation = dict[str, AttemptCount]


class Comparable(Protocol):
    """Protocol for comparable types."""

    def __lt__(self, other: Self, /) -> bool:
        """Abstract less than comparison."""


@dataclass(slots=True)
class AttemptCount:
    """Counter for attempts."""

    failures: int = 0
    total: int = 0

    def __gt__(self, total: int) -> bool:
        """Check whether the total attempts are greather than the given total."""
        return self.total > total

    def __add__(self, other: AttemptCount) -> AttemptCount:
        """Combine two attempt counts."""
        if not isinstance(other, AttemptCount):
            return NotImplemented

        return AttemptCount(
            failures=self.failures + other.failures, total=self.total + other.total
        )

    @property
    def perfect(self) -> bool:
        """Check whether all attempts succeeded."""
        return self.failures == 0

    def increment(self, success: bool) -> None:  # noqa: FBT001
        """Record a new attempt."""
        if not success:
            self.failures += 1
        self.total += 1


class Evaluator(Protocol):
    """Evaluator for pairings."""

    def __call__(
        self, numbered_pairings: dict[str, Pairings[int] | None], *, trf: Trf
    ) -> dict[str, Evaluation]:
        """Evaluate the given pairings."""


def compare_values[T: Hashable, S: Comparable](
    values: Mapping[T, S],
) -> Iterable[tuple[T, bool]]:
    """Compare the given values."""
    if len(values) == 0:
        return ()

    minimum = min(values.values())
    return ((engine, value == minimum) for engine, value in values.items())

import tempfile
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Self

import trfparse

from swissbench.common.trf import Trf


class Feature(StrEnum):
    """Optional tournament feature which not every engine supports."""

    REQUESTED_BYES = "requested byes"
    ACCELERATION = "acceleration"
    FORBIDDEN_PAIRS = "forbidden pairs"
    CUSTOM_SCORING = "custom scoring"


@dataclass(frozen=True)
class Position:
    """A tournament whose next round is to be paired."""

    trf: Trf
    trf_file: Path

    @classmethod
    @contextmanager
    def create(cls, trf: Trf) -> Generator[Self]:
        """Write the tournament to a temporary file which lives as long as this."""
        with tempfile.TemporaryDirectory() as directory:
            trf_file = Path(directory) / "tournament.trf"
            trfparse.dump(trf, trf_file)  # ty: ignore[invalid-argument-type]
            yield cls(trf=trf, trf_file=trf_file)

    @property
    def round_number(self) -> int:
        """Return the number of the round to be paired."""
        return max(len(player.rounds) for player in self.trf.players) + 1

    @property
    def absent(self) -> list[int]:
        """Return the players with a requested bye in the round to be paired."""
        return [
            bye.number for bye in self.trf.byes if bye.round_number == self.round_number
        ]

    @property
    def forbidden_pairs(self) -> list[tuple[int, int]]:
        """Return the pairs which must not meet in the round to be paired."""
        return [
            (first, second)
            for group in self.trf.forbidden_groups
            if (group.first_round or 1)
            <= self.round_number
            <= (group.last_round or self.trf.rounds)
            for first in group.numbers
            for second in group.numbers
            if first < second
        ]

    @property
    def features(self) -> set[Feature]:
        """Return the optional features used by the tournament."""
        used = {
            Feature.REQUESTED_BYES: self.absent,
            Feature.ACCELERATION: self.trf.accelerations,
            Feature.FORBIDDEN_PAIRS: self.trf.forbidden_groups,
            Feature.CUSTOM_SCORING: self.trf.scoring,
        }
        return {feature for feature, value in used.items() if value}

from dataclasses import dataclass
from math import ceil, floor
from statistics import median, pstdev
from typing import Self

from swissbench.common.pairing import get_pairings
from swissbench.engines.base import EngineWrapper
from swissbench.engines.position import Position
from swissbench.orchestration.tournaments import TournamentManager


@dataclass(frozen=True, slots=True)
class TimingMetrics:
    """Performance metrics for the pairing process."""

    mean: float
    median: float
    std_dev: float
    p95: float
    minimum: float
    maximum: float
    errors: int

    @classmethod
    def from_timings(cls, timings: list[float], *, errors: int) -> Self:
        """Calculate the metrics for the given list of timings."""
        sorted_timings = sorted(timings)
        count = len(sorted_timings)

        position = (count - 1) * 0.95
        lower = floor(position)
        upper = ceil(position)

        p95 = sorted_timings[lower] + (
            sorted_timings[upper] - sorted_timings[lower]
        ) * (position - lower)

        return cls(
            mean=sum(timings) / count,
            median=median(timings),
            std_dev=pstdev(timings),
            p95=p95,
            minimum=sorted_timings[0],
            maximum=sorted_timings[-1],
            errors=errors,
        )


def check_performance(
    engine: EngineWrapper,
    *,
    tournament_manager: TournamentManager,
    tournaments: int,
    timeout: float,
) -> TimingMetrics:
    """Test performance of the given engine."""
    timings = []
    error_count = 0

    for _ in range(tournaments):
        trf = tournament_manager.new()
        round_number = max(len(player.rounds) for player in trf.players)

        for _ in range(round_number, trf.rounds):
            with Position.create(trf) as position:
                result = engine(position, timeout=timeout)

            if result.error is not None:
                error_count += 1
                break

            try:
                numbered_pairings = get_pairings(result.success, trf=trf)
            except ValueError:
                error_count += 1
                break

            timings.append(result.duration)

            if numbered_pairings is None:
                break
            trf = tournament_manager.add(numbered_pairings)

    return TimingMetrics.from_timings(timings=timings, errors=error_count)

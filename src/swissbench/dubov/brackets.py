from dataclasses import dataclass
from itertools import groupby

from swissbench.common.pairing import Pairing, Pairings
from swissbench.dubov.stats import PlayerStats


@dataclass(frozen=True, slots=True)
class TournamentState:
    """The state of the tournament."""

    rounds: int
    is_last_round: bool
    score_dict: dict[int, int]


def _pair_score(pairing: Pairing[PlayerStats]) -> int:
    """Return the maximum points of the given pair."""
    return max(
        pairing.white.points_with_acceleration, pairing.black.points_with_acceleration
    )


def get_brackets(pairings: Pairings[PlayerStats]) -> list[list[Pairing[PlayerStats]]]:
    """Reconstruct the brackets from the given pairings."""
    sorted_pairings = sorted(pairings.pairs, key=_pair_score, reverse=True)

    return [list(group) for _, group in groupby(sorted_pairings, key=_pair_score)]

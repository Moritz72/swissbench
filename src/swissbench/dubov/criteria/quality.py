from collections import Counter
from typing import Protocol

from swissbench.common.evaluation import Comparable
from swissbench.common.pairing import Pairing
from swissbench.common.stats import ColorPreferenceSide
from swissbench.dubov.brackets import TournamentState
from swissbench.dubov.stats import PlayerStats


class QualityCriterion(Protocol):
    """Protocol for a quality criterion applied to a bracket."""

    def __call__(
        self, pairs: list[Pairing[PlayerStats]], *, state: TournamentState
    ) -> Comparable:
        """Evalute the criterion on the given pairs."""


def c5(
    pairs: list[Pairing[PlayerStats]],
    *,
    state: TournamentState,  # noqa: ARG001
) -> int:
    """
    Return the number of pairs.

    Minimise the number of upfloaters.
    """
    return len(pairs)


def c6(pairs: list[Pairing[PlayerStats]], *, state: TournamentState) -> tuple[int, ...]:
    """
    Return the negative sorted score indices of all upfloaters.

    Minimise the score differences (taken in descending order) in the pairs involving
    upfloaters, i.e. maximise the scores (taken in ascending order) of the upfloaters.
    """
    max_score = max(
        player.points_with_acceleration for pair in pairs for player in pair
    )
    return tuple(
        sorted(
            (
                -state.score_dict[player.points_with_acceleration]
                for pair in pairs
                for player in pair
                if player.points_with_acceleration != max_score
            ),
            reverse=True,
        )
    )


def c7(
    pairs: list[Pairing[PlayerStats]],
    *,
    state: TournamentState,  # noqa: ARG001
) -> int:
    """
    Return the number of players who do not get their color preference.

    Minimise the number of players who do not get their colour preference.
    """
    return sum(
        int(white.color_preference.side == ColorPreferenceSide.BLACK)
        + int(black.color_preference.side == ColorPreferenceSide.WHITE)
        for white, black in pairs
    )


def c8(pairs: list[Pairing[PlayerStats]], *, state: TournamentState) -> int:
    """
    Return the number of upfloaters who are maximum upfloaters.

    Unless it is the last round, minimise the number of upfloaters who are maximum
    upfloaters (see Article 1.8).
    """
    if state.is_last_round:
        return 0

    max_score = max(
        player.points_with_acceleration for pair in pairs for player in pair
    )
    return sum(
        player.is_maximum_upfloater
        for pair in pairs
        for player in pair
        if player.points_with_acceleration != max_score
    )


def c9(pairs: list[Pairing[PlayerStats]], *, state: TournamentState) -> tuple[int, ...]:
    """
    Return the number of maximum upfloaters for each upfloat count, highest to lowest.

    Unless it is the last round, minimise the number of times a maximum upfloater is
    upfloated.
    """
    if state.is_last_round:
        return ()

    max_score = max(
        player.points_with_acceleration for pair in pairs for player in pair
    )

    upfloat_counts = Counter(
        player.upfloats
        for pair in pairs
        for player in pair
        if player.points_with_acceleration != max_score and player.is_maximum_upfloater
    )

    return tuple(upfloat_counts[count] for count in range(state.rounds - 1, -1, -1))


def c10(pairs: list[Pairing[PlayerStats]], *, state: TournamentState) -> int:
    """
    Return the number of upfloaters who upfloated in the previous round.

    Unless it is the last round, minimise the number of upfloaters who upfloated in the
    previous round.
    """
    if state.is_last_round:
        return 0

    max_score = max(
        player.points_with_acceleration for pair in pairs for player in pair
    )
    return sum(
        player.previous_upfloat
        for pair in pairs
        for player in pair
        if player.points_with_acceleration != max_score
    )

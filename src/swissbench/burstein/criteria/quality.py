from typing import Protocol

from swissbench.burstein.brackets import Bracket
from swissbench.common.evaluation import Comparable
from swissbench.common.stats import ColorPreferenceSide


class QualityCriterion(Protocol):
    """Protocol for a quality criterion applied to a bracket."""

    def __call__(self, i: int, *, brackets: list[Bracket]) -> Comparable:
        """Evalute the criterion on the given bracket."""


def c5(i: int, *, brackets: list[Bracket]) -> int:
    """
    Return the number of downfloaters.

    Maximise the number of pairs (equivalent to: minimise the number of outgoing
    floaters).
    """
    return len(brackets[i].unpaired)


def c6(i: int, *, brackets: list[Bracket]) -> tuple[int, ...]:
    """
    Return the sorted score indices of all downfloaters.

    Minimise the scores (taken in descending order) of the outgoing floaters.
    """
    score_dict = brackets[i].score_dict
    score_indices = (
        score_dict[player.points_with_acceleration] for player in brackets[i].unpaired
    )

    return tuple(sorted(score_indices, reverse=True))


def c7(i: int, *, brackets: list[Bracket]) -> tuple[int, ...]:
    """
    Return the result of C5 and C6 for the following brackets.

    Choose the outgoing floaters so that in the following bracket every criterion from
    [C1] to [C6] (see Articles 2.1 to 2.3.2) is complied with.
    """
    if i == len(brackets) - 1:
        return (0,)
    return c5(i + 1, brackets=brackets), *c6(i + 1, brackets=brackets)


def c8(i: int, *, brackets: list[Bracket]) -> int:
    """
    Return the number players who do not get their color preference.

    Minimise the number of players who do not get their colour preference.
    """
    return sum(
        int(white.color_preference.side == ColorPreferenceSide.BLACK)
        + int(black.color_preference.side == ColorPreferenceSide.WHITE)
        for white, black in brackets[i].pairs
    )

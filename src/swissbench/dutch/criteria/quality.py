from typing import Protocol

from swissbench.common.evaluation import Comparable
from swissbench.common.stats import ColorPreferenceStrength, Float
from swissbench.dutch.brackets import Bracket


class QualityCriterion(Protocol):
    """Protocol for a quality criterion applied to a bracket."""

    def __call__(self, i: int, *, brackets: list[Bracket]) -> Comparable:
        """Evalute the criterion on the given bracket."""


def c6(i: int, *, brackets: list[Bracket]) -> int:
    """
    Return the number of downfloaters.

    Minimise the number of downfloaters (equivalent to: maximise the number of pairs).
    """
    return len(brackets[i].unpaired)


def c7(i: int, *, brackets: list[Bracket]) -> tuple[int, ...]:
    """
    Return the sorted score indices of all downfloaters.

    Minimise the scores (taken in descending order) of the downfloaters.
    """
    score_dict = brackets[i].score_dict
    score_indices = (
        score_dict[player.points_with_acceleration] for player in brackets[i].unpaired
    )

    return tuple(sorted(score_indices, reverse=True))


def c8(i: int, *, brackets: list[Bracket]) -> tuple[int, ...]:
    """
    Return the result of C6 and C7 for the following brackets.

    Choose the set of downfloaters so that in the following bracket every criterion from
    [C1] to [C7] (see Articles 2.1 to 2.4.2) is complied with.
    """
    if i == len(brackets) - 1:
        return (0,)
    return c6(i + 1, brackets=brackets), *c7(i + 1, brackets=brackets)


def c9(i: int, *, brackets: list[Bracket]) -> int:
    """
    Return the negative number of unplayed games of the single downfloat bye assignee.

    Minimise the number of unplayed games of the assignee of the pairing-allocated-bye.
    """
    if not brackets[-1].is_bye_bracket:
        return False

    bye_assignee = brackets[-1].unpaired[0]

    if brackets[i].unpaired != [bye_assignee]:
        return 0
    return -len(bye_assignee.opponents)


def c10(i: int, *, brackets: list[Bracket]) -> int:
    """
    Return the number of topscorers and opponents with large color difference.

    Minimise the number of topscorers or topscorers' opponents who get a colour
    difference higher than +2 or lower than -2.
    """
    return sum(
        min(
            int(white.color_difference > 1) + int(black.color_difference < -1),
            int(black.color_difference > 1) + int(white.color_difference < -1),
        )
        for white, black in brackets[i].pairs
        if white.topscorer or black.topscorer
    )


def c11(i: int, *, brackets: list[Bracket]) -> int:
    """
    Return the number of topscorers and opponents with same colors three times in a row.

    Minimise the number of topscorers or topscorers' opponents who get the same colour
    three times in a row.
    """
    return sum(
        min(
            (
                int(first.color_difference > 1) + int(second.color_difference < -1),
                int(first.color_double and first.colors[-1])
                + int(second.color_double and not second.colors[-1]),
            )
            for first, second in ((white, black), (black, white))
        )[1]
        for white, black in brackets[i].pairs
        if white.topscorer or black.topscorer
    )


def c12(i: int, *, brackets: list[Bracket]) -> int:
    """
    Return the number players who do not get their color preference.

    Minimise the number of players who do not get their colour preference.
    """
    return sum(
        int(white.color_preference.side.conflicts(black.color_preference.side))
        for white, black in brackets[i].pairs
    )


def c13(i: int, *, brackets: list[Bracket]) -> int:
    """
    Return the number players who do not get their strong color preference.

    Minimise the number of players who do not get their strong colour preference.
    """
    return sum(
        int(
            white.color_preference.side.conflicts(black.color_preference.side)
            and min(white.color_preference.strength, black.color_preference.strength)
            >= ColorPreferenceStrength.STRONG
        )
        for white, black in brackets[i].pairs
    )


def c14(i: int, *, brackets: list[Bracket]) -> int:
    """
    Return the number of residents that receive a repeated downfloat.

    Minimise the number of resident downfloaters who received a downfloat the previous
    round.
    """
    return sum(
        player.float_1 == Float.DOWN
        for player in brackets[i].unpaired
        if player.points_with_acceleration == brackets[i].score
    )


def c15(i: int, *, brackets: list[Bracket]) -> int:
    """
    Return the number of residents that receive a repeated upfloat.

    Minimise the number of MDP opponents who received an upfloat the previous round.
    """
    candidates = (
        white
        if white.points_with_acceleration < black.points_with_acceleration
        else black
        for white, black in brackets[i].pairs
        if white.points_with_acceleration != black.points_with_acceleration
    )
    return sum(player.float_1 == Float.UP for player in candidates)


def c16(i: int, *, brackets: list[Bracket]) -> int:
    """
    Return the number of residents that receive a (once removed) repeated downfloat.

    Minimise the number of resident downfloaters who received a downfloat two rounds
    before.
    """
    return sum(
        player.float_2 == Float.DOWN
        for player in brackets[i].unpaired
        if player.points_with_acceleration == brackets[i].score
    )


def c17(i: int, *, brackets: list[Bracket]) -> int:
    """
    Return the number of residents that receive a (once removed) repeated upfloat.

    Minimise the number of MDP opponents who received an upfloat two rounds before.
    """
    candidates = (
        white
        if white.points_with_acceleration < black.points_with_acceleration
        else black
        for white, black in brackets[i].pairs
        if white.points_with_acceleration != black.points_with_acceleration
    )
    return sum(player.float_2 == Float.UP for player in candidates)


def c18(i: int, *, brackets: list[Bracket]) -> tuple[int, ...]:
    """
    Return the sorted score indices of unpaired MDPs that downfloated previously.

    Minimise the score differences (taken in descending order) of MDPs who received a
    downfloat the previous round.
    """
    score_dict = brackets[i].score_dict
    score_indices = (
        score_dict[player.points_with_acceleration]
        for player in brackets[i].unpaired
        if not brackets[i].is_resident(player) and player.float_1 == Float.DOWN
    )

    return tuple(sorted(score_indices, reverse=True))


def c19(i: int, *, brackets: list[Bracket]) -> tuple[int, ...]:
    """
    Return sorted the score indices of paired MDPs with previous resident upfloat.

    Minimise the score differences (taken in descending order) of MDP opponents who
    received an upfloat the previous round.
    """
    score_dict = brackets[i].score_dict
    candidates = (
        (white, black)
        if white.points_with_acceleration < black.points_with_acceleration
        else (black, white)
        for white, black in brackets[i].pairs
        if white.points_with_acceleration != black.points_with_acceleration
    )
    score_indices = (
        score_dict[mdp.points_with_acceleration]
        for resident, mdp in candidates
        if resident.float_1 == Float.UP
    )

    return tuple(sorted(score_indices, reverse=True))


def c20(i: int, *, brackets: list[Bracket]) -> tuple[int, ...]:
    """
    Return the sorted score indices of unpaired MDPs that downfloated previously (two).

    Minimise the score differences (taken in descending order) of MDPs who received a
    downfloat two rounds before.
    """
    score_dict = brackets[i].score_dict
    score_indices = (
        score_dict[player.points_with_acceleration]
        for player in brackets[i].unpaired
        if not brackets[i].is_resident(player) and player.float_2 == Float.DOWN
    )

    return tuple(sorted(score_indices, reverse=True))


def c21(i: int, *, brackets: list[Bracket]) -> tuple[int, ...]:
    """
    Return sorted the score indices of paired MDPs with previous resident upfloat (two).

    Minimise the score differences (taken in descending order) of MDP opponents who
    received an upfloat two rounds before.
    """
    score_dict = brackets[i].score_dict
    candidates = (
        (white, black)
        if white.points_with_acceleration < black.points_with_acceleration
        else (black, white)
        for white, black in brackets[i].pairs
        if white.points_with_acceleration != black.points_with_acceleration
    )
    score_indices = (
        score_dict[mdp.points_with_acceleration]
        for resident, mdp in candidates
        if resident.float_2 == Float.UP
    )

    return tuple(sorted(score_indices, reverse=True))

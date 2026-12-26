from trfparse import ForbiddenGroup

from swissbench.common.pairing import Pairing
from swissbench.common.stats import ColorPreferenceStrength
from swissbench.dutch.stats import PlayerStats


def c1(pair: Pairing[PlayerStats], *, forbidden_groups: list[ForbiddenGroup]) -> bool:
    """
    Check whether the pair has not played previously.

    See the Basic Rules for Swiss, Article 2 (Two participants shall not play against
    each other more than once).
    """
    white, black = pair.white.number, pair.black.number

    if black in pair.white.opponents:
        return False

    return not any(
        white in group.numbers and black in group.numbers for group in forbidden_groups
    )


def c2(bye_assignee: PlayerStats | None) -> bool:
    """
    Check whether the bye assignee has not received a bye yet.

    See the Basic Rules for Swiss, Article 4 (A participant who has already received a
    pairing-allocated bye, or has already scored in one single round, without playing,
    as many points as rewarded for a win, shall not receive the pairing-allocated bye).
    """
    return bye_assignee is None or not bye_assignee.bye_received


def c3(pair: Pairing[PlayerStats]) -> bool:
    """
    Check whether the pair does not have the same absolute color preference.

    Non-topscorers (see Article 1.8) with the same absolute colour preference (see
    Article 1.7.1) shall not meet (see the Basic Rules for Swiss, Articles 6 and 7).
    """
    if pair.white.topscorer or pair.black.topscorer:
        return True
    return (
        pair.white.color_preference.strength != ColorPreferenceStrength.ABSOLUTE
        or pair.black.color_preference.strength != ColorPreferenceStrength.ABSOLUTE
        or pair.white.color_preference.side != pair.black.color_preference.side
    )

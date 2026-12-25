from trfparse import Color

from swissbench.common.pairing import Pairing
from swissbench.common.stats import ColorPreferenceSide, ColorPreferenceStrength
from swissbench.dutch.stats import PlayerStats


def e1(pair: Pairing[PlayerStats]) -> bool | None:
    """
    Check if the given color assignment is correct (None means inconclusive).

    Grant both colour preferences.
    """
    if any(
        player.color_preference.strength == ColorPreferenceStrength.NONE
        for player in pair
    ):
        return None

    if pair.white.color_preference.side == pair.black.color_preference.side:
        return None

    return pair.white.color_preference.side == ColorPreferenceSide.WHITE


def e2(pair: Pairing[PlayerStats]) -> bool | None:
    """
    Check if the given color assignment is correct (None means inconclusive).

    Grant the stronger colour preference (see Article 1.7). If both are absolute
    (topscorers, see Article 1.8) grant the wider colour difference (see Article 1.6).
    """
    if all(
        player.color_preference.strength == ColorPreferenceStrength.ABSOLUTE
        for player in pair
    ):
        if abs(pair.white.color_difference) > abs(pair.black.color_difference):
            return pair.white.color_preference.side == ColorPreferenceSide.WHITE
        if abs(pair.white.color_difference) < abs(pair.black.color_difference):
            return pair.black.color_preference.side == ColorPreferenceSide.BLACK
        return None

    if pair.white.color_preference.strength > pair.black.color_preference.strength:
        return pair.white.color_preference.side == ColorPreferenceSide.WHITE
    if pair.white.color_preference.strength < pair.black.color_preference.strength:
        return pair.black.color_preference.side == ColorPreferenceSide.BLACK
    return None


def e3(pair: Pairing[PlayerStats]) -> bool | None:
    """
    Check if the given color assignment is correct (None means inconclusive).

    Alternate the colours to the most recent time in which one player had White and the
    other Black.
    """
    white_colors = pair.white.colors[::-1]
    black_colors = pair.black.colors[::-1]

    for white_color, black_color in zip(white_colors, black_colors, strict=False):
        if white_color != black_color:
            return not white_color

    return None


def e4(pair: Pairing[PlayerStats]) -> bool | None:
    """
    Check if the given color assignment is correct (None means inconclusive).

    Grant the colour preference of the higher ranked player (see Article 1.2).
    """
    if pair.white > pair.black:
        if pair.white.color_preference.side == ColorPreferenceSide.NONE:
            return None
        return pair.white.color_preference.side == ColorPreferenceSide.WHITE

    if pair.black.color_preference.side == ColorPreferenceSide.NONE:
        return None
    return pair.black.color_preference.side == ColorPreferenceSide.BLACK


def e5(pair: Pairing[PlayerStats], *, initial_color: Color) -> bool:
    """
    Check if the given color assignment is correct.

    If the higher ranked player has an odd TPN (see Article 1.1), give them the
    initial-colour; otherwise, give them the opposite colour.
    """
    if pair.white > pair.black:
        if pair.white.number % 2 == 1:
            return initial_color == Color.WHITE
        return initial_color == Color.BLACK

    if pair.black.number % 2 == 1:
        return initial_color == Color.BLACK
    return initial_color == Color.WHITE

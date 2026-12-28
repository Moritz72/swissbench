from trfparse import Color

from swissbench.burstein.stats import PlayerStats
from swissbench.common.pairing import Pairing
from swissbench.common.stats import ColorPreferenceSide, ColorPreferenceStrength


def e1(pair: Pairing[PlayerStats], *, initial_color: Color) -> bool | None:
    """
    Check if the given color assignment is correct (None means inconclusive).

    When both players have yet to play a game, if the higher ranked player (according to
    Article 1.8) has an odd TPN, give them the initial-colour; otherwise, give them the
    opposite colour.
    """
    if bool(pair.white.colors) or bool(pair.black.colors):
        return None

    if pair.white > pair.black:
        if pair.white.number % 2 == 1:
            return initial_color == Color.WHITE
        return initial_color == Color.BLACK

    if pair.black.number % 2 == 1:
        return initial_color == Color.BLACK
    return initial_color == Color.WHITE


def e2(pair: Pairing[PlayerStats]) -> bool | None:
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


def e3(pair: Pairing[PlayerStats]) -> bool | None:
    """
    Check if the given color assignment is correct (None means inconclusive).

    Grant the stronger colour preference.
    """
    if pair.white.color_preference.strength > pair.black.color_preference.strength:
        return pair.white.color_preference.side == ColorPreferenceSide.WHITE
    if pair.white.color_preference.strength < pair.black.color_preference.strength:
        return pair.black.color_preference.side == ColorPreferenceSide.BLACK
    return None


def e4(pair: Pairing[PlayerStats]) -> bool | None:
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


def e5(pair: Pairing[PlayerStats]) -> bool:
    """
    Check if the given color assignment is correct.

    Grant the colour preference of the higher ranked player (see Article 1.8).
    """
    if pair.white > pair.black:
        return pair.white.color_preference.side == ColorPreferenceSide.WHITE
    return pair.black.color_preference.side == ColorPreferenceSide.BLACK

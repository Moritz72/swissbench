from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass
from enum import IntEnum
from functools import total_ordering
from typing import Self, override

from trfparse import Color, Player, Result, RoundResult
from trfparse.reader import DEFAULT_POINTS

from swissbench.common.pairing import Pairing
from swissbench.common.trf import Trf

_CODE_DICT = {
    Result.FORFEIT_WIN: "FW",
    Result.FORFEIT_LOSS: "FL",
    Result.HALF_POINT_BYE: "HPB",
    Result.FULL_POINT_BYE: "FPB",
    Result.PAIRING_ALLOCATED_BYE: "PAB",
    Result.ZERO_POINT_BYE: "ZPB",
}
PLAYED_RESULTS = {
    Result.UNRATED_WIN,
    Result.UNRATED_DRAW,
    Result.UNRATED_LOSS,
    Result.WIN,
    Result.DRAW,
    Result.LOSS,
}


class ColorPreferenceSide(IntEnum):
    """Color preference side of a player."""

    WHITE = 1
    NONE = 0
    BLACK = -1

    def get_opposite(self) -> ColorPreferenceSide:
        """Return the opposite side to the given one."""
        return ColorPreferenceSide(-int(self))

    def conflicts(self, other: ColorPreferenceSide) -> bool:
        """Check whether the given sides conflict with each other."""
        return self == other and self is not ColorPreferenceSide.NONE


class ColorPreferenceStrength(IntEnum):
    """Color preference strength of a player."""

    ABSOLUTE = 3
    STRONG = 2
    MILD = 1
    NONE = 0


@dataclass(frozen=True, slots=True)
class ColorPreference:
    """Color preference of a player."""

    side: ColorPreferenceSide
    strength: ColorPreferenceStrength


class Float(IntEnum):
    """Float of a player."""

    UP = 1
    NONE = 0
    DOWN = -1


@total_ordering
@dataclass(frozen=True, slots=True)
class PlayerStatsBase:
    """A collection of relevant player related stats."""

    number: int
    points: int
    points_with_acceleration: int

    def __lt__(self, other: Self) -> bool:
        """Compare the rank of the given players."""
        # FIDE handbook: "1.2 Order"
        # For pairings purposes only, the players are ranked in order of, respectively
        # 1.2.1 Score
        # 1.2.2 TPN (in ascending order)
        own_score = (self.points_with_acceleration, -self.number)
        other_score = (other.points_with_acceleration, -other.number)
        return own_score < other_score

    def __le__(self, other: Self) -> bool:
        """Compare the rank of the given players."""
        return self == other or self < other

    @override
    def __eq__(self, other: object) -> bool:
        """Check equality."""
        if not isinstance(other, type(self)):
            return NotImplemented
        return self.number == other.number

    @override
    def __hash__(self) -> int:
        """Return the hash of the starting number."""
        return hash(self.number)


def _scoring_code(round_result: RoundResult) -> str:
    """Return the XXS scoring code for a round result."""
    result = round_result.result

    if result is None:
        error_message = "Cannot determine scoring code for an empty result"
        raise ValueError(error_message)

    if result in (Result.WIN, Result.UNRATED_WIN):
        suffix = "W"
    elif result in (Result.DRAW, Result.UNRATED_DRAW):
        suffix = "D"
    elif result in (Result.LOSS, Result.UNRATED_LOSS):
        suffix = "L"
    else:
        return _CODE_DICT[result]

    if round_result.color is Color.WHITE:
        prefix = "W"
    elif round_result.color is Color.BLACK:
        prefix = "B"
    else:
        error_message = f"Missing colour for result {result.value!r}"
        raise ValueError(error_message)

    return prefix + suffix


def get_pairable_players(trf: Trf, round_number: int) -> list[Player]:
    """Return all players to be paired in the given round."""
    round_byes = {bye.number for bye in trf.byes if bye.round_number == round_number}
    return [
        player
        for player in trf.players
        if len(player.rounds) == round_number - 1 and player.number not in round_byes
    ]


def get_round_points(trf: Trf, round_result: RoundResult) -> int:
    """Return the points (x10) received by the given result."""
    code = _scoring_code(round_result)
    points = trf.scoring[code] if code in trf.scoring else DEFAULT_POINTS[code]
    return round(points * 10)


def get_color_preference(player: Player) -> ColorPreference:
    """Return the color preference and color difference of the given player."""
    # Dutch and Burstein use the exact same rules whilst Dubov deviates slightly.
    colors = [
        round_result.color
        for round_result in player.rounds
        if round_result.result in PLAYED_RESULTS
    ]

    # FIDE handbook: "1.7 Colour Preference"
    # The colour preference is the colour that a player should ideally receive for the
    # next game. It can be determined for each player who has played at least one game.
    # 1.7.1 An absolute colour preference occurs when a player's colour difference is
    #       greater than +1 or less than -1, or when a player had the same colour in the
    #       two latest rounds they played. The preference is for White when the colour
    #       difference is less than -1 or when the last two games were played with
    #       Black. The preference is for Black when the colour difference is greater
    #       than +1, or when the last two games were played with White.
    # 1.7.2 A strong colour preference occurs when a player's colour difference is +1
    #       (preference for Black) or -1 (preference for White).
    # 1.7.3 A mild colour preference occurs when a player's colour difference is zero,
    #       the preference being to alternate the colour with respect to the previous
    #       game they played.
    # 1.7.4 Players who did not play any games have no colour preference (the preference
    #       of their opponents is granted).

    whites = colors.count(Color.WHITE)
    blacks = colors.count(Color.BLACK)
    difference = whites - blacks
    double = len(colors) > 1 and len(set(colors[-2:])) == 1

    if difference > 0:
        side = ColorPreferenceSide.BLACK
    elif difference < 0:
        side = ColorPreferenceSide.WHITE
    elif bool(colors):
        side = (
            ColorPreferenceSide.WHITE
            if colors[-1] == Color.BLACK
            else ColorPreferenceSide.BLACK
        )
    else:
        side = ColorPreferenceSide.NONE

    if abs(difference) > 1 or double:
        strength = ColorPreferenceStrength.ABSOLUTE
    elif abs(difference) == 1:
        strength = ColorPreferenceStrength.STRONG
    elif side != ColorPreferenceSide.NONE:
        strength = ColorPreferenceStrength.MILD
    else:
        strength = ColorPreferenceStrength.NONE

    return ColorPreference(side=side, strength=strength)


def iter_player_points(trf: Trf, player: Player) -> Iterator[int]:
    """
    Yield the cumulative points (x10) of the given player after each round.

    This includes acceleration.
    """
    acceleration_by_round = defaultdict(int)

    for acceleration in trf.accelerations:
        if acceleration.number == player.number:
            round_number = acceleration.round_number
            acceleration_by_round[round_number] += round(acceleration.points * 10)

    points = 0

    for round_number, round_result in enumerate(player.rounds, start=1):
        yield points + acceleration_by_round[round_number]

        if round_result.result is not None:
            points += get_round_points(trf, round_result)

    yield points + acceleration_by_round[len(player.rounds) + 1]


def received_bye(trf: Trf, player: Player, win_points: int) -> bool:
    """Check whether the given player already received a bye."""
    # FIDE handbook: "BASIC RULES FOR SWISS SYSTEMS | 4."
    # A participant who has already received a pairing allocated bye, or has already
    # scored in one single round, without playing, as many points as rewarded for a win,
    # shall not receive the pairing allocated bye.
    pab_received = any(
        round_result.result == Result.PAIRING_ALLOCATED_BYE
        for round_result in player.rounds
    )
    unplayed_win_received = any(
        round_result.result not in PLAYED_RESULTS
        and get_round_points(trf, round_result) >= win_points
        for round_result in player.rounds
    )
    return pab_received or unplayed_win_received


def get_pair_score(pair: Pairing[PlayerStatsBase]) -> tuple[int, int, int]:
    """Return a score for a pair of players for purpose of sorting the round pairing."""
    # FIDE handbook: "C.04.2 | 3 Pairing, Colour and Publishing Rules | 3.6"
    # After a pairing is complete, sort the pairs before publishing them. The
    # recommended sorting criteria are (with descending priority):
    # 3.6.1 the highest score of the higher ranked participant of the involved pairs;
    # 3.6.2 the highest sum of the scores of both participants of the involved pairs;
    # 3.6.3 the smallest TPN of the higher ranked participant of the involved pairs.

    # Note that for some reason, here, "score" and "ranked" uses the points without
    # acceleration while in all other cases the points with acceleration are used.

    white_score = (pair.white.points, -pair.white.number)
    black_score = (pair.black.points, -pair.black.number)

    if black_score > white_score:
        return pair.black.points, pair.white.points, -pair.black.number
    return pair.white.points, pair.black.points, -pair.white.number

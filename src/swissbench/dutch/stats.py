from dataclasses import dataclass
from functools import total_ordering
from typing import override

from trfparse import Color, Player, Result, RoundResult

from swissbench.common.stats import (
    PLAYED_RESULTS,
    ColorPreference,
    Float,
    get_color_preference,
    get_pairable_players,
    get_round_points,
    iter_player_points,
)
from swissbench.common.trf import Trf


@total_ordering
@dataclass(frozen=True, slots=True)
class PlayerStats:
    """A collection of relevant player related stats."""

    number: int
    points: int
    points_with_acceleration: int
    color_preference: ColorPreference
    color_difference: int
    color_double: bool
    float_1: Float
    float_2: Float
    opponents: set[int]
    colors: list[bool]
    bye_received: bool
    topscorer: bool

    def __lt__(self, other: PlayerStats) -> bool:
        """Compare the rank of the given players."""
        # FIDE handbook: "1.2 Order"
        # For pairings purposes only, the players are ranked in order of, respectively
        # 1.2.1 Score
        # 1.2.2 TPN (in ascending order)
        own_score = (self.points_with_acceleration, -self.number)
        other_score = (other.points_with_acceleration, -other.number)
        return own_score < other_score

    def __le__(self, other: PlayerStats) -> bool:
        """Compare the rank of the given players."""
        return self == other or self < other

    @override
    def __eq__(self, other: object) -> bool:
        """Check equality."""
        if not isinstance(other, PlayerStats):
            return NotImplemented
        return self.number == other.number

    @override
    def __hash__(self) -> int:
        """Return the hash of the starting number."""
        return hash(self.number)


def _received_bye(trf: Trf, player: Player, win_points: int) -> bool:
    """Check whether the given player already received a bye."""
    # FIDE handbook: "2.1 Absolute Criteria | 2.1.2"
    # See the Basic Rules for Swiss, Article 4 (A participant who has already received a
    # pairing-allocated bye, or has already scored in one single round, without playing,
    # as many points as rewarded for a win, shall not receive the pairing-allocated
    # bye).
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


def _get_floats(
    trf: Trf, player: Player, round_number: int, points_list_dict: dict[int, list[int]]
) -> Float:
    """Return the float of the given player in the round with the given number."""
    if round_number < 0:
        return Float.NONE

    # FIDE handbook: "1.4 Floaters and Floats"
    # 1.4.1 A downfloater is a player who remains unpaired in a bracket and is thus
    #       moved to the next bracket. In the destination bracket, such players are
    #       called "moved-down players" (MDPs for short).
    # 1.4.2 After two players with different scores have played each other in a round,
    #       the higher ranked player (see Article 1.2) receives a downfloat, the lower
    #       one an upfloat.
    # 1.4.3 A downfloat is also given to any player who receives a pairing-allocated bye
    #       (see Article 1.5) or who, without playing in a round, scores more points
    #       than those rewarded for a loss.
    # 1.4.4 No players other than those listed in the previous two articles can receive
    #       floats.

    player_point_list = points_list_dict[player.number]
    round_result = player.rounds[round_number]

    if round_result.result not in PLAYED_RESULTS:
        points = get_round_points(trf, round_result)
        white_loss = RoundResult(opponent=0, color=Color.WHITE, result=Result.LOSS)
        loss_points = get_round_points(trf, white_loss)
        return Float.DOWN if points > loss_points else Float.NONE

    opponent_point_list = points_list_dict[round_result.opponent]
    player_points = player_point_list[round_number]
    opponent_points = opponent_point_list[round_number]

    if player_points > opponent_points:
        return Float.DOWN
    if player_points < opponent_points:
        return Float.UP
    return Float.NONE


def get_stats(trf: Trf) -> dict[int, PlayerStats]:
    """Return player related stats for all players keyed by starting number."""
    stats_by_number = {}

    round_number = min(len(player.rounds) for player in trf.players)
    is_last_round = round_number == trf.rounds - 1

    # Assume a regular win with white as the best result
    white_win = RoundResult(opponent=0, color=Color.WHITE, result=Result.WIN)
    win_points = get_round_points(trf, white_win)
    max_points = win_points * round_number

    points_list_dict = {
        player.number: list(iter_player_points(trf, player)) for player in trf.players
    }
    players = get_pairable_players(trf, round_number + 1)

    for player in players:
        played_results = [
            round_result
            for round_result in player.rounds
            if round_result.result in PLAYED_RESULTS
        ]
        opponents = {round_result.opponent for round_result in played_results}
        colors = [round_result.color == Color.WHITE for round_result in played_results]
        bye_received = _received_bye(trf, player, win_points)

        color_preference = get_color_preference(player)
        color_difference = colors.count(True) - colors.count(False)
        color_double = len(colors) > 1 and len(set(colors[-2:])) == 1

        float_1 = _get_floats(trf, player, round_number - 1, points_list_dict)
        float_2 = _get_floats(trf, player, round_number - 2, points_list_dict)

        # FIDE handbook: "1.8 Topscorers"
        # Topscorers are players who have a score of over 50% of the maximum possible
        # score when pairing the final round of the tournament.
        topscorer = is_last_round and (
            points_list_dict[player.number][-1] > max_points / 2
        )

        stats = PlayerStats(
            number=player.number,
            points=round(player.points * 10),
            points_with_acceleration=points_list_dict[player.number][-1],
            color_preference=color_preference,
            color_difference=color_difference,
            color_double=color_double,
            float_1=float_1,
            float_2=float_2,
            opponents=opponents,
            colors=colors,
            bye_received=bye_received,
            topscorer=topscorer,
        )
        stats_by_number[player.number] = stats

    return stats_by_number

from dataclasses import dataclass

from trfparse import Color, Player, Result, RoundResult

from swissbench.common.stats import (
    PLAYED_RESULTS,
    ColorPreference,
    ColorPreferenceSide,
    ColorPreferenceStrength,
    PlayerStatsBase,
    get_color_preference,
    get_pairable_players,
    get_round_points,
    iter_player_points,
    received_bye,
)
from swissbench.common.trf import Trf


@dataclass(frozen=True, slots=True, eq=False)
class PlayerStats(PlayerStatsBase):
    """A collection of relevant player related stats."""

    color_preference: ColorPreference
    upfloats: int
    previous_upfloat: bool
    is_maximum_upfloater: bool
    aro: int
    opponents: set[int]
    colors: list[bool]
    bye_received: bool


def _get_floats(
    player: Player, points_list_dict: dict[int, list[int]]
) -> tuple[int, bool]:
    """Return the upfloats of the given player and whether they upfloated previously."""
    upfloats = 0
    current_upfloat = False
    player_point_list = points_list_dict[player.number]

    for i, round_result in enumerate(player.rounds):
        if round_result.result not in PLAYED_RESULTS:
            current_upfloat = False
            continue

        opponent_point_list = points_list_dict[round_result.opponent]
        player_points = player_point_list[i]
        opponent_points = opponent_point_list[i]

        current_upfloat = opponent_points > player_points
        upfloats += int(current_upfloat)

    return upfloats, current_upfloat


def _get_aro(trf: Trf) -> dict[int, int]:
    """Return a map from starting number to the ARO for all players."""
    rating_dict = {player.number: player.rating or 0 for player in trf.players}
    aro_dict = {}

    # FIDE handbook: "1.7 Average Rating of Opponents (ARO)"
    # 1.7.1 ARO is defined for each player who has played at least one game. It is given
    #       by the sum of the ratings of the opponents the player met over-the-board
    #       (i.e. only played games are used to compute ARO), divided by the number of
    #       such opponents, and rounded to the nearest integer number (the higher, if
    #       the division ends for 0.5).
    # 1.7.2 ARO is computed for each player after each round as a basis for the pairings
    #       of the next round.
    # 1.7.3 If a player has yet to play a game, their ARO is zero.
    for player in trf.players:
        ratings = [
            rating_dict[round_result.opponent]
            for round_result in player.rounds
            if round_result.result in PLAYED_RESULTS
        ]
        aro_dict[player.number] = int(sum(ratings) / max(len(ratings), 1) + 0.5)

    return aro_dict


def get_stats(trf: Trf) -> dict[int, PlayerStats]:
    """Return player related stats for all players keyed by starting number."""
    stats_by_number = {}

    round_number = min(len(player.rounds) for player in trf.players)

    # FIDE handbook: "1.8 Maximum Upfloater"
    # 1.8.1 A player is said to be a maximum upfloater when they have already been
    #       upfloated a maximum number of times (MaxT).
    # 1.8.2 MaxT is a parameter whose value depends on the number of rounds in the
    #       tournament (Rnds), and is computed with the following formula:
    #           MaxT = 2 + [Rnds/5]  noqa: ERA001
    #       where [Rnds/5] means Rnds divided by 5 and rounded downwards.
    max_t = 2 + trf.rounds // 5

    # Assume a regular win with white as the best result
    white_win = RoundResult(opponent=0, color=Color.WHITE, result=Result.WIN)
    win_points = get_round_points(trf, white_win)

    points_list_dict = {
        player.number: list(iter_player_points(trf, player)) for player in trf.players
    }
    aro_dict = _get_aro(trf)
    players = get_pairable_players(trf, round_number + 1)

    for player in players:
        played_results = [
            round_result
            for round_result in player.rounds
            if round_result.result in PLAYED_RESULTS
        ]
        opponents = {round_result.opponent for round_result in played_results}
        colors = [round_result.color == Color.WHITE for round_result in played_results]
        bye_received = received_bye(trf, player, win_points)

        # 1.6.4 Players who did not play any games are considered to have a mild colour
        #       preference for Black.
        if len(played_results) > 0:
            color_preference = get_color_preference(player)
        else:
            color_preference = ColorPreference(
                side=ColorPreferenceSide.BLACK, strength=ColorPreferenceStrength.MILD
            )

        upfloats, previous_upfloat = _get_floats(player, points_list_dict)
        is_maximum_upfloater = upfloats >= max_t

        stats = PlayerStats(
            number=player.number,
            points=round(player.points * 10),
            points_with_acceleration=points_list_dict[player.number][-1],
            color_preference=color_preference,
            upfloats=upfloats,
            previous_upfloat=previous_upfloat,
            is_maximum_upfloater=is_maximum_upfloater,
            aro=aro_dict[player.number],
            opponents=opponents,
            colors=colors,
            bye_received=bye_received,
        )
        stats_by_number[player.number] = stats

    return stats_by_number

from dataclasses import dataclass
from typing import Self, override

from trfparse import Color, Player, Result, RoundResult

from swissbench.common.stats import (
    PLAYED_RESULTS,
    ColorPreference,
    PlayerStatsBase,
    get_color_preference,
    get_pairable_players,
    get_round_points,
    received_bye,
)
from swissbench.common.trf import Trf


@dataclass(frozen=True, slots=True, eq=False)
class PlayerStats(PlayerStatsBase):
    """A collection of relevant player related stats."""

    color_preference: ColorPreference
    buchholz: int
    sonneborn_berger: int
    opponents: set[int]
    colors: list[bool]
    bye_received: bool

    @override
    def __lt__(self, other: Self) -> bool:
        """Compare the rank of the given players."""
        # FIDE handbook: "1.8 Ranking Order"
        # After the seeding rounds (see Article 1.6), for pairings purposes only, the
        # players in a bracket are ranked in order of, respectively:
        # 1.8.1 (Opposition Evaluation) Index, which is a sequence of the methods seen
        #       in Article 1.7.1, to be applied in the following order (any subsequent
        #       method is used when preceding method(s) yield equal values):
        #           1. Buchholz (see Article 1.7.1.1)
        #           2. Sonneborn-Berger (see Article 1.7.1.2)
        # 1.8.2 TPN, in ascending order (see Article 1.1)
        own_score = (self.buchholz, self.sonneborn_berger, -self.number)
        other_score = (other.buchholz, other.sonneborn_berger, -other.number)

        return own_score < other_score


def _get_player_points(trf: Trf, player: Player, round_number: int) -> int:
    """Return the score of the given player for purpose of calculating tiebreaks."""
    points = 0
    zero_byes = True
    white_draw = RoundResult(opponent=0, color=Color.WHITE, result=Result.DRAW)
    draw_points = get_round_points(trf, white_draw)

    # FIDE handbook: "1.7 Opposition Evaluation | 1.7.2 Common Rules | 3."
    # Exception: if a player has a series of consecutive zero-point-byes up to the
    # current round, each of the ones gathered in previous rounds, for the benefit of
    # the player's actual over-the-board opponents, is considered as a draw.

    for round_result in reversed(player.rounds[:round_number]):
        if round_result.result is None:
            continue

        if zero_byes and round_result.result == Result.ZERO_POINT_BYE:
            points += draw_points
        else:
            points += get_round_points(trf, round_result)
            zero_byes = False

    return points


def _get_buchholz_points(player: Player, points_dict: dict[int, int]) -> int:
    """Return the Buchholz score of the given player."""
    # FIDE handbook: "1.7 Opposition Evaluation | 1.7.1 Sorting Methods | 1. Buchholz"
    # It is the sum of the (current) scores of the opponents the player met.
    return sum(
        points_dict[round_result.opponent]
        if round_result.result in PLAYED_RESULTS
        else points_dict[player.number]
        for round_result in player.rounds
    )


def _get_sonneborn_berger_points(
    trf: Trf, player: Player, points_dict: dict[int, int]
) -> int:
    """Return Sonneborn Berger score of the given player."""
    # 1.7 Opposition Evaluation | 1.7.1  Sorting Methods | 1. Sonneborn-Berger
    # It is the sum of the products given by the points the player earned against each
    # opponent times the (current) scores of that opponent.
    scores = (
        points_dict[round_result.opponent]
        if round_result.result in PLAYED_RESULTS
        else points_dict[player.number]
        for round_result in player.rounds
    )
    return sum(
        score * get_round_points(trf, round_result)
        for score, round_result in zip(scores, player.rounds, strict=True)
    )


def get_stats(trf: Trf) -> dict[int, PlayerStats]:
    """Return player related stats for all players keyed by starting number."""
    stats_by_number = {}

    round_number = min(len(player.rounds) for player in trf.players)
    points_dict = {
        player.number: _get_player_points(trf, player, round_number)
        for player in trf.players
    }
    buchholz_dict = {
        player.number: _get_buchholz_points(player, points_dict)
        for player in trf.players
    }
    sonneborn_berger_dict = {
        player.number: _get_sonneborn_berger_points(trf, player, points_dict)
        for player in trf.players
    }

    # Assume a regular win with white as the best result
    white_win = RoundResult(opponent=0, color=Color.WHITE, result=Result.WIN)
    win_points = get_round_points(trf, white_win)

    round_number = min(len(player.rounds) for player in trf.players)
    players = get_pairable_players(trf, round_number + 1)

    accelerations = {}
    for acceleration in trf.accelerations:
        if acceleration.round_number == round_number + 1:
            accelerations[acceleration.number] = round(acceleration.points * 10)

    for player in players:
        played_results = [
            round_result
            for round_result in player.rounds
            if round_result.result in PLAYED_RESULTS
        ]
        opponents = {round_result.opponent for round_result in played_results}
        colors = [round_result.color == Color.WHITE for round_result in played_results]
        bye_received = received_bye(trf, player, win_points)

        acceleration = accelerations.get(player.number, 0)
        color_preference = get_color_preference(player)

        stats = PlayerStats(
            number=player.number,
            points=round(player.points * 10),
            points_with_acceleration=round(player.points * 10) + acceleration,
            color_preference=color_preference,
            buchholz=buchholz_dict[player.number],
            sonneborn_berger=sonneborn_berger_dict[player.number],
            opponents=opponents,
            colors=colors,
            bye_received=bye_received,
        )
        stats_by_number[player.number] = stats

    return stats_by_number

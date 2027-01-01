from dataclasses import dataclass

from trfparse import Color, Player, Result, RoundResult

from swissbench.common.stats import PLAYED_RESULTS, get_round_points
from swissbench.orchestration.engines.position import Feature, Position

_BYE_RESULTS = {
    Result.PAIRING_ALLOCATED_BYE,
    Result.FULL_POINT_BYE,
    Result.HALF_POINT_BYE,
    Result.ZERO_POINT_BYE,
}


@dataclass(frozen=True, slots=True)
class RoundEntry:
    """One past round from the view of a player."""

    opponent: int  # 0 if there is none
    color: Color | None
    result: Result | None
    points: float
    played: bool


@dataclass(frozen=True, slots=True)
class PlayerEntry:
    """A player with one entry per past round."""

    number: int
    rating: int
    rounds: list[RoundEntry]


@dataclass(frozen=True, slots=True)
class Game:
    """A pairing of a past round, including forfeits."""

    white: int
    black: int
    white_result: Result | None
    black_result: Result | None


@dataclass(frozen=True, slots=True)
class ByeEntry:
    """A bye of a past round."""

    player: int
    result: Result


@dataclass(frozen=True, slots=True)
class CompletedRound:
    """A past round as a whole."""

    games: list[Game]
    byes: list[ByeEntry]


@dataclass(frozen=True, slots=True)
class Request:
    """Request to pair the next round."""

    method: str
    trf_file: str
    features: list[Feature]
    total_rounds: int
    round_number: int
    initial_color: Color
    absent: list[int]
    forbidden_pairs: list[tuple[int, int]]
    players: list[PlayerEntry]
    completed_rounds: list[CompletedRound]


def _get_round_entry(position: Position, round_result: RoundResult) -> RoundEntry:
    """Return the entry for a round of a player."""
    result = round_result.result
    points = 0 if result is None else get_round_points(position.trf, round_result)
    return RoundEntry(
        opponent=round_result.opponent,
        color=round_result.color,
        result=result,
        points=points / 10,
        played=result in PLAYED_RESULTS,
    )


def _get_player_entry(position: Position, player: Player) -> PlayerEntry:
    """Return the entry for a player, padded to the number of past rounds."""
    missing_rounds = position.round_number - 1 - len(player.rounds)
    rounds = player.rounds + [RoundResult()] * missing_rounds
    return PlayerEntry(
        number=player.number,
        rating=player.rating or 0,
        rounds=[_get_round_entry(position, round_result) for round_result in rounds],
    )


def _get_completed_round(players: list[PlayerEntry], index: int) -> CompletedRound:
    """Return the games and byes of the round with the given index."""
    entries = {player.number: player.rounds[index] for player in players}
    games = []
    byes = []

    for number, entry in entries.items():
        if entry.result in _BYE_RESULTS:
            byes.append(ByeEntry(player=number, result=entry.result))
        elif entry.color == Color.WHITE:
            game = Game(
                white=number,
                black=entry.opponent,
                white_result=entry.result,
                black_result=entries[entry.opponent].result,
            )
            games.append(game)

    return CompletedRound(games=games, byes=byes)


def build_request(position: Position, *, method: str) -> Request:
    """Return the request for the given position."""
    players = [
        _get_player_entry(position, player)
        for player in sorted(position.trf.players, key=lambda player: player.number)
    ]
    completed_rounds = [
        _get_completed_round(players, index)
        for index in range(position.round_number - 1)
    ]

    return Request(
        method=method,
        trf_file=str(position.trf_file),
        features=sorted(position.features),
        total_rounds=position.trf.rounds,
        round_number=position.round_number,
        initial_color=position.trf.initial_color,
        absent=position.absent,
        forbidden_pairs=position.forbidden_pairs,
        players=players,
        completed_rounds=completed_rounds,
    )

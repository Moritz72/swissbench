import math
import random
from typing import Protocol

from trfparse import Bye, Color, Player, Result, RoundResult, Tournament

from swissbench.common.pairing import Pairing, Pairings
from swissbench.common.stats import get_round_points
from swissbench.common.trf import Trf, has_required_values


class ResultGenerator(Protocol):
    """Generator for tournament results."""

    def __call__(self, pair: Pairing[Player]) -> Pairing[Result]:
        """Return a result for the given pairing."""


class RandomResultGenerator:
    """Generator for randomized tournament results."""

    def __init__(
        self,
        *,
        rating_scale: float = 400.0,
        draw_rate_at_equal: float = 0.5,
        forfeit_rate: float = 0.05,
        seed: int | None = None,
    ) -> None:
        """Initialize the instance."""
        self._rating_scale = rating_scale
        self._draw_rate_at_equal = draw_rate_at_equal
        self._forfeit_rate = forfeit_rate
        self._rng = random.Random(seed)  # noqa: S311

        if draw_rate_at_equal == 0:
            self._log_draw_strength = -math.inf
        else:
            nu = 2 * draw_rate_at_equal / (1 - draw_rate_at_equal)
            self._log_draw_strength = math.log(nu)

    def _get_played_probabilities(
        self, pair: Pairing[Player]
    ) -> dict[Pairing[Result], float]:
        """Return the probabilities for the different possible played outcomes."""
        white_rating = pair.white.rating or 0
        black_rating = pair.black.rating or 0

        delta = (white_rating - black_rating) * math.log(10) / self._rating_scale
        x = delta / 2
        log_weights = [x, -x, self._log_draw_strength]

        max_log = max(log_weights)
        weights = [math.exp(w - max_log) for w in log_weights]
        total = sum(weights)

        return {
            Pairing(white=Result.WIN, black=Result.LOSS): weights[0] / total,
            Pairing(white=Result.LOSS, black=Result.WIN): weights[1] / total,
            Pairing(white=Result.DRAW, black=Result.DRAW): weights[2] / total,
        }

    def _get_probabilities(self, pair: Pairing[Player]) -> dict[Pairing[Result], float]:
        """Return the probabilities for the different possible outcomes."""
        probabilities = self._get_played_probabilities(pair)
        played_rate = 1 - self._forfeit_rate

        for result, probability in probabilities.items():
            probabilities[result] = probability * played_rate

        forfeit_white = Pairing(white=Result.FORFEIT_LOSS, black=Result.FORFEIT_WIN)
        forfeit_black = Pairing(white=Result.FORFEIT_WIN, black=Result.FORFEIT_LOSS)
        probabilities[forfeit_white] = self._forfeit_rate / 2
        probabilities[forfeit_black] = self._forfeit_rate / 2

        return probabilities

    def __call__(self, pair: Pairing[Player]) -> Pairing[Result]:
        """Return a result for the given pairing."""
        probabilities = self._get_probabilities(pair)
        random_value = self._rng.random()
        cumulative_probability = 0.0

        for result, probability in probabilities.items():
            cumulative_probability += probability

            if random_value < cumulative_probability:
                return result

        return list(probabilities.keys())[-1]


class TournamentGenerator(Protocol):
    """Generator for tournaments."""

    def __call__(self) -> Trf:
        """Generate a tournament."""


class RandomTournamentGenerator:
    """Generator for randomized tournaments."""

    def __init__(  # noqa: PLR0913
        self,
        *,
        player_range: tuple[int, int] = (20, 30),
        round_range: tuple[int, int] = (5, 9),
        rating_range: tuple[int, int] = (1400, 2500),
        half_bye_rate: float = 0.0,
        zero_by_rate: float = 0.0,
        seed: int | None = None,
    ) -> None:
        """Initialize the instance."""
        self._player_range = player_range
        self._round_range = round_range
        self._rating_range = rating_range
        self._half_bye_rate = half_bye_rate
        self._zero_by_rate = zero_by_rate
        self._rng = random.Random(seed)  # noqa: S311

    def _get_player(self, number: int, rating: int) -> Player:
        """Return a player with a given rating."""
        return Player(
            number=number,
            name=f"Player {number}",
            rating=rating,
        )

    def _get_bye(self, number: int, round_number: int) -> Bye | None:
        roll = self._rng.random()

        if roll < self._half_bye_rate:
            return Bye(
                number=number,
                round_number=round_number,
                result=Result.HALF_POINT_BYE,
            )
        if roll < self._half_bye_rate + self._zero_by_rate:
            return Bye(
                number=number,
                round_number=round_number,
                result=Result.ZERO_POINT_BYE,
            )
        return None

    def __call__(self) -> Trf:
        """Generate a tournament."""
        initial_color = Color.WHITE if self._rng.random() < 1 / 2 else Color.BLACK
        player_count = self._rng.randint(*self._player_range)
        rounds = self._rng.randint(*self._round_range)

        ratings = [self._rng.randint(*self._rating_range) for _ in range(player_count)]
        ratings.sort(reverse=True)
        players = [self._get_player(i + 1, rating) for i, rating in enumerate(ratings)]

        byes = []

        for player in players:
            for i in range(rounds):
                bye = self._get_bye(player.number, i + 1)
                if bye is not None:
                    byes.append(bye)

        trf = Tournament(
            initial_color=initial_color, rounds=rounds, players=players, byes=byes
        )

        if not has_required_values(trf):
            error_message = "Unsupported tournament configuration"
            raise RuntimeError(error_message)
        return trf


class TournamentManager:
    """Manager for tournament."""

    def __init__(
        self,
        *,
        tournament_generator: TournamentGenerator,
        result_generator: ResultGenerator,
    ) -> None:
        """Initialize the instance."""
        self._tournament_generator = tournament_generator
        self._result_generator = result_generator
        self._trf = self._tournament_generator()

    def new(self) -> Trf:
        """Generate a new tournament."""
        self._trf = self._tournament_generator()
        return self._trf

    def add(self, pairings: Pairings[int]) -> Trf:
        """Add results for the given pairings to the current tournament."""
        players = {player.number: player for player in self._trf.players}
        results = {}

        for pair in pairings.pairs:
            player_pair = Pairing(white=players[pair.white], black=players[pair.black])
            result = self._result_generator(player_pair)
            results[pair.white] = RoundResult(
                opponent=pair.black, color=Color.WHITE, result=result.white
            )
            results[pair.black] = RoundResult(
                opponent=pair.white, color=Color.BLACK, result=result.black
            )
        if pairings.bye_assignee is not None:
            result = Result.PAIRING_ALLOCATED_BYE
            results[pairings.bye_assignee] = RoundResult(result=result)

        for number, result in results.items():
            player = players[number]
            player.rounds.append(result)
            player.points += get_round_points(self._trf, result) / 10

        return self._trf

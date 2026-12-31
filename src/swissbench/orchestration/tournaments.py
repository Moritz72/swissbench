import math
import random
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import trfparse
from trfparse import (
    Acceleration,
    Bye,
    Color,
    ForbiddenGroup,
    Player,
    Result,
    RoundResult,
    Tournament,
)

from swissbench.common.pairing import Pairing, Pairings, get_pairings
from swissbench.common.stats import get_round_points
from swissbench.common.trf import Trf, has_required_values
from swissbench.orchestration.engines import EngineWrapper


class SeedingRoundsSetter(Protocol):
    """Setter for the number of seeding rounds of a tournament."""

    def __call__(self, trf: Trf) -> int:
        """Return the number of seeding rounds."""


def no_seeding(trf: Trf) -> int:  # noqa: ARG001
    """Return zero."""
    return 0


def burstein_seeding(trf: Trf) -> int:
    """Return the minimum of four and half the number of total rounds."""
    return min(4, trf.rounds // 2)


class PairingGenerator(Protocol):
    """Generator for tournament pairings."""

    def __call__(self, trf: Trf) -> Pairings[int]:
        """Return a pairing for the given tournament."""


class EnginePairingGenerator:
    """Generator for tournament pairings using an engine."""

    def __init__(
        self,
        engine: EngineWrapper,
        *,
        timeout: int = 3,
    ) -> None:
        """Initialize the instance."""
        self._engine = engine
        self._timeout = timeout

    def __call__(self, trf: Trf) -> Pairings[int]:
        """Return a pairing for the given tournament."""
        with tempfile.TemporaryDirectory() as tmp:
            trf_file = Path(tmp) / "tournament.trf"
            trfparse.dump(trf, trf_file)  # ty: ignore[invalid-argument-type])
            pairing_numbers = self._engine(trf_file, timeout=self._timeout)

        pairings = get_pairings(pairing_numbers, trf=trf)
        if pairings is None:
            error_message = "No pairings found for the given tournament."
            raise RuntimeError(error_message)
        return pairings


class ResultGenerator(Protocol):
    """Generator for tournament results."""

    def __call__(self, pair: Pairing[Player]) -> Pairing[Result]:
        """Return a result for the given pairing."""


@dataclass(slots=True)
class RandomResultConfig:
    """Settings of the random results generator."""

    rating_scale: float = 400.0
    draw_rate_at_equal: float = 0.5
    forfeit_rate: float = 0.05


class RandomResultGenerator:
    """Generator for randomized tournament results."""

    def __init__(
        self,
        *,
        config: RandomResultConfig | None = None,
        seed: int | None = None,
    ) -> None:
        """Initialize the instance."""
        self.config = config or RandomResultConfig()
        self._rng = random.Random(seed)  # noqa: S311

    def _get_log_draw_strength(self) -> float:
        """Return the log draw strength."""
        if self.config.draw_rate_at_equal == 0:
            return -math.inf

        nu = 2 * self.config.draw_rate_at_equal / (1 - self.config.draw_rate_at_equal)
        return math.log(nu)

    def _get_played_probabilities(
        self, pair: Pairing[Player]
    ) -> dict[Pairing[Result], float]:
        """Return the probabilities for the different possible played outcomes."""
        white_rating = pair.white.rating or 0
        black_rating = pair.black.rating or 0

        delta = (white_rating - black_rating) * math.log(10) / self.config.rating_scale
        x = delta / 2
        log_weights = [x, -x, self._get_log_draw_strength()]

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
        played_rate = 1 - self.config.forfeit_rate

        for result, probability in probabilities.items():
            probabilities[result] = probability * played_rate

        forfeit_white = Pairing(white=Result.FORFEIT_LOSS, black=Result.FORFEIT_WIN)
        forfeit_black = Pairing(white=Result.FORFEIT_WIN, black=Result.FORFEIT_LOSS)
        probabilities[forfeit_white] = self.config.forfeit_rate / 2
        probabilities[forfeit_black] = self.config.forfeit_rate / 2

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


@dataclass(slots=True)
class RandomTournamentConfig:
    """Settings of the random tournament generator."""

    player_range: tuple[int, int] = (20, 30)
    round_range: tuple[int, int] = (5, 9)
    rating_range: tuple[int, int] = (1400, 2500)
    half_bye_rate: float = 0.0
    zero_bye_rate: float = 0.0
    acceleration_rate: float = 0.0
    acceleration_choices: tuple[float, ...] = (0.5, 1.0)
    forbidden_group_count_range: tuple[int, int] = (0, 0)
    forbidden_group_size_range: tuple[int, int] = (2, 3)


class RandomTournamentGenerator:
    """Generator for randomized tournaments."""

    def __init__(
        self,
        *,
        config: RandomTournamentConfig | None = None,
        seed: int | None = None,
    ) -> None:
        """Initialize the instance."""
        self.config = config or RandomTournamentConfig()
        self._rng = random.Random(seed)  # noqa: S311

    @staticmethod
    def _get_player(number: int, rating: int) -> Player:
        """Return a player with a given rating."""
        return Player(
            number=number,
            name=f"Player {number}",
            rating=rating,
        )

    def _get_bye(self, number: int, round_number: int) -> Bye | None:
        """Decide if the given player receives a bye in the given round."""
        roll = self._rng.random()

        if roll < self.config.half_bye_rate:
            return Bye(
                number=number,
                round_number=round_number,
                result=Result.HALF_POINT_BYE,
            )
        if roll < self.config.half_bye_rate + self.config.zero_bye_rate:
            return Bye(
                number=number,
                round_number=round_number,
                result=Result.ZERO_POINT_BYE,
            )
        return None

    def _get_acceleration(self, number: int, round_number: int) -> Acceleration | None:
        """Decide if the given player receives an acceleration in the given round."""
        roll = self._rng.random()

        if roll < self.config.acceleration_rate:
            return Acceleration(
                number=number,
                round_number=round_number,
                points=self._rng.choice(self.config.acceleration_choices),
            )
        return None

    def _get_forbidden_groups(self, players: list[Player]) -> list[ForbiddenGroup]:
        """Return random disjoint groups of players, forbidden for all rounds."""
        numbers = [player.number for player in players]
        self._rng.shuffle(numbers)

        groups = []
        count = self._rng.randint(*self.config.forbidden_group_count_range)

        for _ in range(count):
            size = self._rng.randint(*self.config.forbidden_group_size_range)
            if size > len(numbers):
                break

            members, numbers = numbers[:size], numbers[size:]
            groups.append(ForbiddenGroup(numbers=tuple(sorted(members))))

        return groups

    def __call__(self) -> Trf:
        """Generate a tournament."""
        initial_color = Color.WHITE if self._rng.random() < 1 / 2 else Color.BLACK
        player_count = self._rng.randint(*self.config.player_range)
        rounds = self._rng.randint(*self.config.round_range)

        ratings = [
            self._rng.randint(*self.config.rating_range) for _ in range(player_count)
        ]
        ratings.sort(reverse=True)
        players = [self._get_player(i + 1, rating) for i, rating in enumerate(ratings)]

        byes = []
        accelerations = []

        for player in players:
            for i in range(rounds):
                bye = self._get_bye(player.number, i + 1)
                if bye is not None:
                    byes.append(bye)

                acceleration = self._get_acceleration(player.number, i + 1)
                if acceleration is not None:
                    accelerations.append(acceleration)

        forbidden_groups = self._get_forbidden_groups(players)

        trf = Tournament(
            initial_color=initial_color,
            rounds=rounds,
            players=players,
            byes=byes,
            accelerations=accelerations,
            forbidden_groups=forbidden_groups,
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
        tournament_generator: TournamentGenerator | None = None,
        pairing_generator: PairingGenerator | None = None,
        result_generator: ResultGenerator | None = None,
        seeding_round_setter: SeedingRoundsSetter | None = None,
    ) -> None:
        """Initialize the instance."""
        self.tournament_generator = tournament_generator or RandomTournamentGenerator()
        self.pairing_generator: PairingGenerator | None = pairing_generator
        self.result_generator = result_generator or RandomResultGenerator()
        self.seeding_round_setter = seeding_round_setter or no_seeding
        self._trf = self.new()

    def new(self) -> Trf:
        """Generate a new tournament."""
        self._trf = self.tournament_generator()

        for _ in range(self.seeding_round_setter(self._trf)):
            self._trf = self.add_random()

        return self._trf

    def add(self, pairings: Pairings[int]) -> Trf:
        """Add results for the given pairings to the current tournament."""
        players = {player.number: player for player in self._trf.players}
        round_number = max(len(player.rounds) for player in players.values()) + 1
        results = {}

        for pair in pairings.pairs:
            player_pair = Pairing(white=players[pair.white], black=players[pair.black])
            result = self.result_generator(player_pair)
            results[pair.white] = RoundResult(
                opponent=pair.black, color=Color.WHITE, result=result.white
            )
            results[pair.black] = RoundResult(
                opponent=pair.white, color=Color.BLACK, result=result.black
            )

        if pairings.bye_assignee is not None:
            result = Result.PAIRING_ALLOCATED_BYE
            results[pairings.bye_assignee] = RoundResult(result=result)

        for bye in self._trf.byes:
            if bye.round_number != round_number:
                continue
            results[bye.number] = RoundResult(result=bye.result)

        for number, result in results.items():
            player = players[number]
            player.rounds.append(result)
            player.points += get_round_points(self._trf, result) / 10

        return self._trf

    def add_random(self) -> Trf:
        """Add results for random pairings to the current tournament."""
        if self.pairing_generator is None:
            error_message = "No pairing generator configured"
            raise RuntimeError(error_message)
        return self.add(self.pairing_generator(self._trf))

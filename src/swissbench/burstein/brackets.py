from dataclasses import dataclass

from swissbench.burstein.stats import PlayerStats
from swissbench.common.pairing import Pairing, Pairings


@dataclass(frozen=True, slots=True)
class Bracket:
    """A pairing bracket."""

    score: int
    paired: list[PlayerStats]
    unpaired: list[PlayerStats]
    pairs: list[Pairing[PlayerStats]]

    @property
    def is_bye_bracket(self) -> bool:
        """Check if this is an imaginary bracket containing only the bye assignee."""
        return self.score == -1

    @property
    def score_dict(self) -> dict[int, int]:
        """Return the sorted score index mapping."""
        scores = sorted(
            {player.points_with_acceleration for player in self.paired + self.unpaired}
        )
        return {score: i for i, score in enumerate(scores)}

    def is_resident(self, player: PlayerStats) -> bool:
        """Check if the given player is a resident of the bracket."""
        return player.points_with_acceleration == self.score


def _pair_score(pairing: Pairing[PlayerStats]) -> int:
    """Return the minimum points of the given pair."""
    return min(
        pairing.white.points_with_acceleration, pairing.black.points_with_acceleration
    )


def get_brackets(pairings: Pairings[PlayerStats]) -> list[Bracket]:
    """Reconstruct the brackets from the given pairings."""
    bye_assignee = pairings.bye_assignee
    brackets = []
    downfloats = []

    if bye_assignee is not None:
        brackets.append(Bracket(score=-1, paired=[], unpaired=[bye_assignee], pairs=[]))
        downfloats.append(bye_assignee)

    scores = sorted({player.points_with_acceleration for player in pairings.players})

    for score in scores:
        pairs = [pair for pair in pairings.pairs if _pair_score(pair) == score]
        players = [player for pair in pairs for player in pair]
        downfloats = [
            player for player in downfloats if player.points_with_acceleration >= score
        ]
        brackets.append(
            Bracket(score=score, paired=players, unpaired=downfloats, pairs=pairs)
        )
        downfloats = [
            player
            for player in players + downfloats
            if player.points_with_acceleration > score
        ]

    return brackets[::-1]

from dataclasses import dataclass
from itertools import groupby

from swissbench.common.pairing import Pairing, Pairings
from swissbench.dutch.stats import PlayerStats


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
        """Return the sorted score index dictionary."""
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
    sorted_pairs = sorted(pairings.pairs, key=_pair_score)
    bracket_pairs = [list(group) for _, group in groupby(sorted_pairs, key=_pair_score)]
    bracket_players = [
        [player for pair in pairs for player in pair] for pairs in bracket_pairs
    ]

    brackets = []
    downfloats = []

    if pairings.bye_assignee is not None:
        bye_assignee = pairings.bye_assignee
        brackets.append(Bracket(score=-1, paired=[], unpaired=[bye_assignee], pairs=[]))

        score = min(player.points_with_acceleration for player in bracket_players[0])
        if score <= bye_assignee.points_with_acceleration:
            downfloats.append(bye_assignee)

    for pairs, players in zip(bracket_pairs, bracket_players, strict=True):
        score = min(player.points_with_acceleration for player in players)

        downfloats = [
            player
            for player in downfloats
            if player.points_with_acceleration >= score
        ]

        bracket = Bracket(score=score, paired=players, unpaired=downfloats, pairs=pairs)
        brackets.append(bracket)

        downfloats = [
            player
            for player in players + downfloats
            if player.points_with_acceleration > score
        ]

    return brackets[::-1]

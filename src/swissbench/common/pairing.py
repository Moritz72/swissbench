from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple, Self

from swissbench.common.trf import Trf


class PairingNumbers(NamedTuple):
    """A pairing of two players identified by their starting numbers."""

    white: int
    black: int

    @classmethod
    def from_file(cls, file_path: Path) -> list[Self]:
        """Convert the contents of the given file to a list of pairings."""
        with file_path.open("r", encoding="utf-8") as fh:
            lines = [line.rstrip() for line in fh if line.strip()]
        pair_list = [[int(item) for item in line.split(" ")] for line in lines[1:]]

        # Pairs need to consist of exactly two items separated by whitespace.
        if not all(len(pair) == 1 + 1 for pair in pair_list):
            error_message = "Malformed pair"
            raise ValueError(error_message)

        # A pair must consist of two distinct IDs.
        for pair in pair_list:
            if pair[0] == pair[1]:
                error_message = "Malformed pair"
                raise ValueError(error_message)

        return [cls(white=pair[0], black=pair[1]) for pair in pair_list]


class Pairing[T](NamedTuple):
    """A pairing of two players."""

    white: T
    black: T


@dataclass(frozen=True, slots=True)
class Pairings[T]:
    """Pairings of a round."""

    pairs: list[Pairing[T]]
    bye_assignee: T | None

    def __len__(self) -> int:
        """Return the number of items."""
        return 2 * len(self.pairs) + (self.bye_assignee is not None)

    @property
    def players(self) -> Iterator[T]:
        """Yield all players in the pairings."""
        for pair in self.pairs:
            yield pair.white
            yield pair.black

        if self.bye_assignee is not None:
            yield self.bye_assignee

    def mapped[S](self, mapping: dict[T, S]) -> Pairings[S]:
        """Return a mapped version of the give instance."""
        pairs = [Pairing(mapping[white], mapping[black]) for white, black in self.pairs]
        bye_assignee = None if self.bye_assignee is None else mapping[self.bye_assignee]
        return Pairings(pairs=pairs, bye_assignee=bye_assignee)


def get_pairings(
    pairing_numbers: list[PairingNumbers], *, trf: Trf
) -> Pairings[int] | None:
    """Return the list of pairings as well as an optinal bye assignee."""
    if len(pairing_numbers) == 0:
        return None

    number_to_player = {player.number: player for player in trf.players}
    pairs = []
    bye_assignee = None

    for white_number, black_number in pairing_numbers:
        if black_number == 0:
            if bye_assignee is not None:
                error_message = "Multiple bye assignees"
                raise ValueError(error_message)

            white = number_to_player.get(white_number)

            if white is None:
                error_message = f"Bye assignee {white_number} not found"
                raise ValueError(error_message)

            bye_assignee = white_number
        else:
            white = number_to_player.get(white_number)
            black = number_to_player.get(black_number)

            if white is None or black is None:
                error_message = f"Pair ({white_number}, {black_number}) not found"
                raise ValueError(error_message)

            pairs.append(Pairing(white=white_number, black=black_number))

    return Pairings(pairs=pairs, bye_assignee=bye_assignee)

from swissbench.burstein.brackets import Bracket


def transposition(bracket: Bracket) -> tuple[int, ...]:
    """
    Return the negative opponent indices of all players.

    In order to sort all the possible pairings, apply the following rule: a pairing
    precedes another if its BSN #1's opponent has a larger BSN (i.e. lower ranking) than
    the other's. If BSN #1's opponents are the same, then compare BSN #2's opponents;
    and so on.
    """
    players = sorted(bracket.paired + bracket.unpaired, reverse=True)
    bsn = {player: i for i, player in enumerate(players, start=1)}
    opponents = {}

    for white, black in bracket.pairs:
        opponents[bsn[white]] = bsn[black]
        opponents[bsn[black]] = bsn[white]

    for player in bracket.unpaired:
        opponents[bsn[player]] = 0

    return tuple(-opponents[i] for i in range(1, len(players) + 1))

from swissbench.dutch.brackets import Bracket


def heterogeneous_exchange_and_transposition(
    bracket: Bracket,
) -> tuple[tuple[int, ...], tuple[int, ...]]:
    """
    Return the S1 to Limbo exchange priorities and the S1 transposition (heterogeneous).

    If no more transpositions and exchanges are available for S1R and S2R, alter the
    order of the players in S2 with a transposition (see Article 4.2), forming a new
    MDP-Pairing and possibly a new remainder (to be processed as written in Article
    3.4.1).

    If no more transpositions in S2 are available for the current S1, alter, if possible
    (i.e. if there is a Limbo), the original S1 and Limbo (see Article 3.2), selecting
    the next set of pairable MDPs according to Article 4.4.2 and restoring S2 to its
    original composition.
    """
    players = sorted(bracket.paired + bracket.unpaired, reverse=True)
    bsn = {player: i for i, player in enumerate(players, start=1)}

    mdp_pairs = sorted(
        (bsn[white], bsn[black])
        if white.points_with_acceleration > black.points_with_acceleration
        else (bsn[black], bsn[white])
        for white, black in bracket.pairs
        if white.points_with_acceleration != black.points_with_acceleration
    )

    exchange = tuple(mdp for mdp, _ in mdp_pairs)
    transposition = tuple(resident for _, resident in mdp_pairs)

    return exchange, transposition


def homogeneous_exchange_and_transposition(
    bracket: Bracket,
) -> tuple[tuple[int, int, tuple[int, ...], tuple[int, ...]], tuple[int, ...]]:
    """
    Return the S1 to S2 exchange priorities and the S2 transposition (homogeneous).

    Alter the order of the players in S2 with a transposition (see Article 4.2). If no
    more transpositions of S2 are available for the current S1, alter the original S1
    and S2 (see Article 3.2) applying an exchange of resident players between S1 and S2
    (see Article 4.3) and reordering the newly formed S1 and S2 according to Article
    1.2.
    """
    pairs = [
        pair
        for pair in bracket.pairs
        if bracket.is_resident(pair.white) and bracket.is_resident(pair.black)
    ]
    unpaired = [player for player in bracket.unpaired if bracket.is_resident(player)]
    paired = [player for players in pairs for player in players]
    players = sorted(paired + unpaired, reverse=True)

    bsn = {player: i for i, player in enumerate(players, start=1)}
    max_pairs = len(pairs)

    leavers = [bsn[player] for player in unpaired if bsn[player] <= max_pairs]
    entrants = []
    partner = {}

    for white, black in pairs:
        low, high = sorted((bsn[white], bsn[black]))
        if high <= max_pairs:
            leavers.append(high)
        elif low > max_pairs:
            entrants.append(low)
        partner[low] = high

    exchange = (
        len(leavers),
        sum(entrants) - sum(leavers),
        tuple(-x for x in sorted(leavers, reverse=True)),
        tuple(sorted(entrants)),
    )
    transposition = tuple(partner[i] for i in sorted(partner))

    return exchange, transposition

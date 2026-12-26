from swissbench.common.pairing import Pairing
from swissbench.common.stats import ColorPreferenceSide
from swissbench.dubov.stats import PlayerStats


def upfloater_transposition(
    pairs: list[Pairing[PlayerStats]], lower_pairs: list[list[Pairing[PlayerStats]]]
) -> tuple[int, ...]:
    """
    Return the upfloater permutation.

    Choose the first set of upfloaters (first in the order given by Article 4.2) that,
    together with the (remaining) resident players of this scoregroup, produces a
    pairing that complies at best with all the pairing criteria ([C1] to [C10], see
    Articles 2.1 to 2.3).
    """
    max_score = max(
        player.points_with_acceleration for pair in pairs for player in pair
    )
    upfloaters = [
        player
        for pair in pairs
        for player in pair
        if player.points_with_acceleration != max_score
    ]

    players = sorted(
        [player for pairs in lower_pairs for pair in pairs for player in pair]
        + upfloaters,
        reverse=True,
    )
    bsn = {player: i for i, player in enumerate(players, start=1)}

    return tuple(sorted(bsn[player] for player in upfloaters))


def _initial_g1(players: list[PlayerStats]) -> set[PlayerStats]:
    """
    Return the players in the initial G1.

    This subgroup initially contains the players who have a colour preference for White,
    unless all the players in the bracket have yet to play a game (like, for instance,
    in the first round). In the latter case, this subgroup contains the first half of
    the players of the bracket (according to their TPN).
    """
    if not any(player.colors for player in players):
        return set(sorted(players, key=lambda p: p.number)[: len(players) // 2])

    return {
        player
        for player in players
        if player.color_preference.side is ColorPreferenceSide.WHITE
    }


def _g1_score(player: PlayerStats) -> tuple[int, int]:
    """
    Return the score of the give player for purpose of sorting G1.

    Sort the players in (the possibly new) G1 in order of ascending ARO or, when AROs
    are equal, according to their ascending TPN.
    """
    return player.aro, player.number


def _g2_score(player: PlayerStats) -> int:
    """
    Return the score of the give player for purpose of sorting G1.

    Black seekers are sorted according to their ascending TPN.
    """
    return player.number


def _middle_out(players: list[PlayerStats]) -> dict[PlayerStats, int]:
    """
    Traverse an already sorted list from the middle outwards.

    With the list sorted as in 4.3.2, assign the sequence numbers, starting with the
    player in the (remaining) middle of the list or, when two players are in the
    (remaining) middle, to the one with a higher position in the list.
    """
    middle = (len(players) - 1) / 2
    positions = sorted(range(len(players)), key=lambda i: abs(i - middle))
    return {players[i]: number for number, i in enumerate(positions, start=1)}


def bracket_shifts_and_transposition(
    pairs: list[Pairing[PlayerStats]],
) -> tuple[tuple[int, ...], tuple[int, ...], tuple[int, ...]]:
    """
    Return the shifts in G1 and G2 as well as the transposition of T2.

    If players from the smaller subgroup (or from G1, if their sizes are equal) must
    unavoidably be paired together, a number of players equal to the number of such
    pairs must be shifted from that subgroup into the other one. Find the best set of
    such players and proceed with the shift.

    Now, if the number of players in (the possibly new) G1 is different from the number
    of players in (the possibly new) G2, in order to equalise the size of the two
    subgroups, extract the best set of players from the larger subgroup, and shift those
    players into the smaller subgroup.

    Choose T2, which is the first such transposition of G2 players (transpositions are
    sorted by Article 4.4) that can yield a legal pairing, according to the following
    generation rule: the first player of S1 is paired with the first player of T2, the
    second player of S1 with the second player of T2, and so on.
    """
    players = [player for pair in pairs for player in pair]
    g1 = _initial_g1(players)
    g2 = {player for player in players if player not in g1}

    white_seekers = sorted(g1, key=_g1_score)
    black_seekers = sorted(g2, key=_g2_score)
    shifter_number = _middle_out(white_seekers) | _middle_out(black_seekers)

    white_shifters = []
    black_shifters = []
    final_pairs = []

    for pair in pairs:
        first, second = sorted(pair, key=lambda p: shifter_number[p])

        match first in g1, second in g1:
            case True, True:
                white_shifters.append(shifter_number[first])
                final_pairs.append((second, first))
            case False, False:
                black_shifters.append(shifter_number[first])
                final_pairs.append((first, second))
            case True, False:
                final_pairs.append((first, second))
            case False, True:
                final_pairs.append((second, first))

    white_shifters.sort()
    black_shifters.sort()

    if len(g1) <= len(pairs):
        first_shift, second_shift = white_shifters, black_shifters
    else:
        first_shift, second_shift = black_shifters, white_shifters

    s1_order = sorted(final_pairs, key=lambda pair: _g1_score(pair[0]))
    t2 = tuple(player.number for _, player in s1_order)

    return tuple(first_shift), tuple(second_shift), t2

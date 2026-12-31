from swissbench.burstein.stats import PlayerStats
from swissbench.common.pairing import Pairings
from swissbench.common.stats import get_pairable_players
from swissbench.common.trf import Trf


def c4(pairings: Pairings[PlayerStats], *, trf: Trf) -> bool:
    """
    Check whether all players are paired except for one optional bye assignee.

    A pairing complying with all the absolute criteria (see Article 2.1) shall always
    exist for all players not yet paired.
    """
    players = trf.players or []
    if len(players) == 0:
        return True
    round_number = min(len(player.rounds) for player in players)

    numbers_to_pair = {
        player.number for player in get_pairable_players(trf, round_number + 1)
    }

    paired_numbers = {
        player.number for pair in pairings.pairs for player in (pair.white, pair.black)
    }

    if pairings.bye_assignee is not None:
        paired_numbers.add(pairings.bye_assignee.number)

    if len(numbers_to_pair) != len(pairings):
        return False
    return numbers_to_pair <= paired_numbers

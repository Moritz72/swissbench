from swissbench.burstein.stats import PlayerStats


def b1(bye_assignee: PlayerStats | None) -> int:
    """
    Return the score of the bye assignee.

    The pairing-allocated-bye is assigned to the player who has the lowest score.
    """
    if bye_assignee is None:
        return 0
    return bye_assignee.points_with_acceleration


def b2(bye_assignee: PlayerStats | None) -> int:
    """
    Return the negative number of unplayed games of the bye assignee.

    The pairing-allocated-bye is assigned to the player who has played the highest
    number of games.
    """
    if bye_assignee is None:
        return 0
    return -len(bye_assignee.opponents)


def b3(bye_assignee: PlayerStats | None) -> tuple[int, int, int]:
    """
    Return the tuple of (BH, SB, -starting number) of the bye assignee.

    The pairing-allocated-bye is assigned to the player who occupies the lowest ranking
    (according to Article 1.8)
    """
    if bye_assignee is None:
        return (0, 0, 0)
    return (bye_assignee.buchholz, bye_assignee.sonneborn_berger, -bye_assignee.number)

from swissbench.dubov.stats import PlayerStats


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


def b3(bye_assignee: PlayerStats | None) -> int:
    """
    Return the negative starting number of the bye assignee.

    The pairing-allocated-bye is assigned to the player who has the largest TPN (see
    Article 1.2).
    """
    if bye_assignee is None:
        return 0
    return -bye_assignee.number

from swissbench.dutch.stats import PlayerStats


def c5(bye_assignee: PlayerStats | None) -> int:
    """
    Return the score of the bye assignee.

    Minimise the score of the assignee of the pairing-allocated-bye.
    """
    if bye_assignee is None:
        return 0
    return bye_assignee.points_with_acceleration

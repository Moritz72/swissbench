# The library expects scores, colours and floats to be derived by the caller.
from pairing_core.fide2026 import P26Player, P26Request, pair_2026
from serve import serve

# The library only knows rated results.
RESULT_CODES = {"1": "W", "=": "D", "0": "L", "W": "W", "D": "D", "L": "L"}


def get_score(rounds: list[dict]) -> float:
    """Return the points received in the given rounds."""
    return sum(entry["points"] for entry in rounds)


def get_float(players: dict[int, dict], number: int, index: int) -> str:
    """Return "U" or "D" if the player floated up or down in the given round."""
    rounds = players[number]["rounds"]
    entry = rounds[index]

    if not entry["played"]:
        return "D" if entry["points"] > 0 else ""

    own_score = get_score(rounds[:index])
    opponent_score = get_score(players[entry["opponent"]]["rounds"][:index])

    if own_score > opponent_score:
        return "D"
    if own_score < opponent_score:
        return "U"
    return ""


def get_player(players: dict[int, dict], number: int) -> P26Player:
    """Return the player in the representation of the library."""
    rounds = players[number]["rounds"]
    played = [entry for entry in rounds if entry["played"]]
    colors = "".join(
        entry["color"].upper() if entry["played"] else "u" for entry in rounds
    )

    return P26Player(
        id=number,
        tpn=number,
        rating=players[number]["rating"],
        score=get_score(rounds),
        colors=colors,
        opponents=tuple(entry["opponent"] for entry in played),
        played=len(played),
        unplayed=len(rounds) - len(played),
        last_float=get_float(players, number, -1) if rounds else "",
        prev_float=get_float(players, number, -2) if len(rounds) > 1 else "",
        got_pab=any(entry["result"] == "U" for entry in rounds),
        forfeit_win=any(entry["result"] == "+" for entry in rounds),
    )


def get_pairs(request: dict) -> list[list[int]]:
    """Return the pairs for the next round."""
    players = {player["number"]: player for player in request["players"]}
    entrants = tuple(
        get_player(players, number)
        for number in players
        if number not in request["absent"]
    )
    round_results = tuple(
        (
            number,
            tuple(
                RESULT_CODES[entry["result"]]
                for entry in player["rounds"]
                if entry["played"]
            ),
        )
        for number, player in players.items()
    )
    pairing = pair_2026(
        P26Request(
            players=entrants,
            ruleset=f"{request['method']}-2026",
            round_number=request["round_number"],
            total_rounds=request["total_rounds"],
            is_last_round=request["round_number"] == request["total_rounds"],
            initial_colour=request["initial_color"].upper(),
            round_results=round_results,
        )
    )

    pairs = [[pair.white_id, pair.black_id] for pair in pairing.pairs]
    if pairing.bye_id is not None:
        pairs.append([pairing.bye_id, 0])
    return pairs


serve(get_pairs)

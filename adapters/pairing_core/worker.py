# The library expects scores, colours and floats to be derived by the caller.
import sys
from pathlib import Path

from pairing_core.fide2026 import P26Player, P26Request, pair_2026

sys.path.append(str(Path(__file__).parents[1]))

from serve import serve

POINTS = dict.fromkeys("1+WFU", 1.0) | dict.fromkeys("=DH", 0.5)
PLAYED = "1=0WDL"


def _get_float(players: dict, number: int, index: int) -> str:
    opponent, _, result = players[number][index]

    if result not in PLAYED:
        return "D" if POINTS.get(result, 0) > 0 else ""

    own, other = (
        sum(POINTS.get(r, 0) for _, _, r in players[n][:index])
        for n in (number, opponent)
    )
    return "D" if own > other else "U" if own < other else ""


def _get_player(players: dict, number: int, rating: int) -> P26Player:
    history = players[number]
    played = [(o, c, r) for o, c, r in history if r in PLAYED]
    return P26Player(
        id=number,
        tpn=number,
        rating=rating,
        score=sum(POINTS.get(r, 0) for _, _, r in history),
        colors="".join(c.upper() if r in PLAYED else "u" for _, c, r in history),
        opponents=tuple(o for o, _, _ in played),
        played=len(played),
        unplayed=len(history) - len(played),
        last_float=_get_float(players, number, -1) if history else "",
        prev_float=_get_float(players, number, -2) if len(history) > 1 else "",
        got_pab=any(r == "U" for _, _, r in history),
        forfeit_win=any(r == "+" for _, _, r in history),
    )


def _get_pairs(request: dict) -> list[list[int]]:
    players = {p["number"]: p["history"] for p in request["players"]}
    round_number = max(map(len, players.values()), default=0) + 1
    entrants = tuple(
        _get_player(players, p["number"], p["rating"])
        for p in request["players"]
        if p["number"] not in request["absent"]
    )
    pairing = pair_2026(
        P26Request(
            players=entrants,
            ruleset=f"{request['method']}-2026",
            round_number=round_number,
            total_rounds=request["rounds"],
            is_last_round=round_number == request["rounds"],
            initial_colour=request["initial_color"][0].upper(),
            round_results=tuple(
                (
                    n,
                    tuple(
                        {"1": "W", "=": "D", "0": "L"}.get(r, r)
                        for _, _, r in h
                        if r in PLAYED
                    ),
                )
                for n, h in players.items()
            ),
        )
    )
    pairs = [[p.white_id, p.black_id] for p in pairing.pairs]
    return pairs if pairing.bye_id is None else [*pairs, [pairing.bye_id, 0]]


serve(_get_pairs)

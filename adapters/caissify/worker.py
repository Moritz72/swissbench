# Follows the way in which the library's own checker builds its input.
import sys
from pathlib import Path

from caissify_pairings import fpc
from caissify_pairings.engines.dutch import DutchEngine
from caissify_pairings.trf import TRFParser

sys.path.append(str(Path(__file__).parents[1]))

from serve import serve


def _get_pairs(request: dict) -> list[list[int]]:
    text = Path(request["trf_file"]).read_text("utf-8")
    # The library insists on a tournament name.
    parsed = TRFParser(f"012 swissbench\n{text}").parse()
    players = {p["starting_number"]: p for p in parsed["players"]}
    round_number = fpc._max_round(parsed["players"]) + 1
    # The helpers only include players with an entry for the round to be paired.
    for number, player in players.items():
        if number not in request["absent"]:
            player["results"][round_number] = {"opponent": None, "result": "U"}

    engine = DutchEngine(
        players=fpc._build_engine_players(players, round_number),
        previous_pairings=fpc._build_previous_pairings(players, round_number),
        round_number=round_number,
        total_rounds=request["rounds"],
        initial_color=fpc._infer_initial_color(players)
        if round_number > 1
        else request["initial_color"],
    )
    return [
        [p["white_id"], 0 if p.get("bye") else p.get("black_id") or 0]
        for p in engine.generate_pairings()
    ]


serve(_get_pairs)

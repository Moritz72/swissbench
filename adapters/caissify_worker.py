# Reads the TRF file and builds the engine input with the helpers which the library
# uses for its own checker.
from pathlib import Path

from caissify_pairings import fpc
from caissify_pairings.engines.dutch import DutchEngine
from caissify_pairings.trf import TRFParser
from serve import serve

COLORS = {"w": "white", "b": "black"}


def get_pairs(request: dict) -> list[list[int]]:
    """Return the pairs for the next round."""
    text = Path(request["trf_file"]).read_text("utf-8")
    # The library insists on a tournament name.
    parsed = TRFParser(f"012 swissbench\n{text}").parse()
    players = {player["starting_number"]: player for player in parsed["players"]}
    round_number = request["round_number"]

    # The helpers only include players with an entry for the round to be paired.
    for number, player in players.items():
        if number not in request["absent"]:
            player["results"][round_number] = {"opponent": None, "result": "U"}

    engine = DutchEngine(
        players=fpc._build_engine_players(players, round_number),
        previous_pairings=fpc._build_previous_pairings(players, round_number),
        round_number=round_number,
        total_rounds=request["total_rounds"],
        initial_color=COLORS[request["initial_color"]],
    )
    return [
        [pair["white_id"], 0 if pair.get("bye") else pair.get("black_id") or 0]
        for pair in engine.generate_pairings()
    ]


serve(get_pairs)

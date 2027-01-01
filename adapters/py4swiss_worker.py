# The library reads the TRF file itself.
from pathlib import Path

from py4swiss.burstein import Engine as BursteinEngine
from py4swiss.common.exceptions import PairingError
from py4swiss.common.tournament import has_required_values
from py4swiss.dubov import Engine as DubovEngine
from py4swiss.dutch import Engine as DutchEngine
from serve import serve
from trfparse import load, validate

ENGINES = {"burstein": BursteinEngine, "dubov": DubovEngine, "dutch": DutchEngine}


def get_pairs(request: dict) -> list[list[int]]:
    """Return the pairs for the next round."""
    trf = load(Path(request["trf_file"]))
    validate(trf)

    if not has_required_values(trf):
        error_message = "Missing round number or initial color"
        raise ValueError(error_message)

    try:
        pairings = ENGINES[request["method"]].generate_pairings(trf)
    except PairingError:
        return []

    return [[int(number) for number in p.to_string().split()] for p in pairings]


serve(get_pairs)

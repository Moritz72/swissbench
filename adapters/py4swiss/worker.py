import contextlib
import json
import sys
from pathlib import Path

from trfparse import load, validate

from py4swiss.burstein import Engine as BursteinEngine
from py4swiss.common.exceptions import PairingError
from py4swiss.common.tournament import has_required_values
from py4swiss.dubov import Engine as DubovEngine
from py4swiss.dutch import Engine as DutchEngine


def _get_pairings(method: str, trf_file: Path) -> list[list[int]]:
    """Generate pairings for the given TRF."""
    trf = load(trf_file)
    validate(trf)

    if not has_required_values(trf):
        error_message = "Missing round number or initial color"
        raise ValueError(error_message)

    match method:
        case "burstein":
            engine = BursteinEngine
        case "dubov":
            engine = DubovEngine
        case "dutch":
            engine = DutchEngine
        case _:
            error_message = f"Invalid pairing engine '{method}'"
            raise ValueError(error_message)

    try:
        pairings = engine.generate_pairings(trf)
    except PairingError:
        return []

    return [[int(n) for n in pairing.to_string().split()] for pairing in pairings]


if __name__ == "__main__":
    for line in sys.stdin:
        request = json.loads(line)
        method = str(request["method"])
        trf_file = Path(request["trf_file"])

        try:
            with contextlib.redirect_stdout(sys.stderr):
                reply = {"result": _get_pairings(method, trf_file)}
        except Exception as error:  # noqa: BLE001
            reply = {"error": repr(error)}

        sys.stdout.write(json.dumps(reply) + "\n")
        sys.stdout.flush()

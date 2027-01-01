# Gacrux is a command line program without a library interface, so its checker is run
# inside this process with the arguments which it would get on the command line.
import sys
import tempfile
from pathlib import Path

from gacrux.pairingchecker import pairingchecker
from serve import serve

# Status codes of Gacrux
SUCCESS = 0
NO_PAIRS = 2
NO_LEGAL_PAIRING = 505


def get_pairs(request: dict) -> list[list[int]]:
    """Return the pairs for the next round."""
    with tempfile.TemporaryDirectory() as directory:
        pairings_file = Path(directory) / "pairings.txt"
        sys.argv = [
            "pairingchecker",
            *("-i", request["trf_file"]),
            *("-o", str(pairings_file)),
            "-p",
            *("-F", "TXT"),
            *("-m", request["method"]),
        ]
        checker = pairingchecker()
        checker.common_main()
        status = checker.resultjson["status"]

        if status["code"] in (NO_PAIRS, NO_LEGAL_PAIRING):
            return []
        if status["code"] != SUCCESS:
            raise RuntimeError(status)

        # The first line holds the number of pairs.
        lines = pairings_file.read_text("utf-8").split("\n")[1:]
        return [[int(number) for number in line.split()] for line in lines if line]


serve(get_pairs)

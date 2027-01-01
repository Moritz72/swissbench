import contextlib
import json
import sys
from collections.abc import Callable


def serve(get_pairs: Callable[[dict], list[list[int]]]) -> None:
    """Read one JSON request per line and write one JSON reply per line."""
    for line in sys.stdin:
        try:
            with contextlib.redirect_stdout(sys.stderr):
                reply = {"result": get_pairs(json.loads(line))}
        except Exception as error:  # noqa: BLE001
            reply = {"error": repr(error)}

        sys.stdout.write(json.dumps(reply) + "\n")
        sys.stdout.flush()

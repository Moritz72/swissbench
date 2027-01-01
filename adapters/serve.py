"""The adapter side of the protocol of WorkerEngineWrapper, for Python."""

import contextlib
import json
import sys
from collections.abc import Callable


def serve(get_pairs: Callable[[dict], list[list[int]]]) -> None:
    """Answer each line with a JSON request by one line with a JSON reply."""
    for line in sys.stdin:
        try:
            # Anything which a library prints must not end up between the replies.
            with contextlib.redirect_stdout(sys.stderr):
                reply = {"result": get_pairs(json.loads(line))}
        except Exception as error:  # noqa: BLE001
            reply = {"error": repr(error)}

        sys.stdout.write(json.dumps(reply) + "\n")
        sys.stdout.flush()

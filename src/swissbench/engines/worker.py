import contextlib
import json
import subprocess
import threading
from abc import ABC
from dataclasses import asdict
from pathlib import Path
from typing import Any, ClassVar, override

from swissbench.common.pairing import PairingNumbers
from swissbench.engines.base import (
    EngineExecutionError,
    EngineTimeoutError,
    EngineWrapper,
)
from swissbench.engines.position import Position
from swissbench.engines.request import build_request
from swissbench.engines.stopwatch import Stopwatch


class WorkerEngineWrapper(EngineWrapper, ABC):
    """Wrapper for an engine which runs in a long living process, called an adapter."""

    _RUNTIME: ClassVar[tuple[str | Path, ...]]
    _DEFAULT_ADAPTER: ClassVar[Path]

    def __init__(self, method: str, *, adapter: Path | None = None) -> None:
        """Initialize the instance."""
        super().__init__(method)
        self._adapter = adapter or self._DEFAULT_ADAPTER
        self._process: subprocess.Popen[str] | None = None

    @override
    def start(self) -> None:
        """Start the adapter, unless it is running."""
        self._get_process()

    @override
    def close(self) -> None:
        """Stop the adapter."""
        if self._process is None:
            return
        self._process.kill()

        with contextlib.suppress(OSError):
            self._process.communicate()
        self._process = None

    def _get_process(self) -> subprocess.Popen[str]:
        """Return the running adapter and (re)start it if necessary."""
        if self._process is not None and self._process.poll() is None:
            return self._process
        self.close()

        if not self._adapter.is_file():
            error_message = (
                f"Adapter of {type(self).__name__} not found: {self._adapter}"
            )
            raise FileNotFoundError(error_message)

        self._process = subprocess.Popen(  # noqa: S603
            [*self._RUNTIME, self._adapter.resolve()],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        )
        return self._process

    def _exchange(self, request: str, *, timeout: float, stopwatch: Stopwatch) -> Any:  # noqa: ANN401
        """Send a request to the adapter and return its decoded reply."""
        timed_out = threading.Event()

        try:
            process = self._get_process()
            assert process.stdin is not None  # noqa: S101
            assert process.stdout is not None  # noqa: S101

            def kill_on_timeout() -> None:
                timed_out.set()
                process.kill()

            timer = threading.Timer(timeout, kill_on_timeout)
            timer.start()

            try:
                with stopwatch.measure():
                    process.stdin.write(request + "\n")
                    process.stdin.flush()
                    reply = process.stdout.readline()
            finally:
                timer.cancel()

            return json.loads(reply)
        except (OSError, ValueError) as e:
            self.close()
            if timed_out.is_set():
                error_message = f"{type(self).__name__} timed out"
                raise EngineTimeoutError(error_message) from e
            error_message = f"{type(self).__name__} failed: {e}"
            raise EngineExecutionError(error_message) from e

    @override
    def _pair(
        self, position: Position, *, timeout: float, stopwatch: Stopwatch
    ) -> list[PairingNumbers]:
        """Generate pairings by asking the adapter."""
        request = build_request(position, method=self._method)
        line = json.dumps(asdict(request))
        reply = self._exchange(line, timeout=timeout, stopwatch=stopwatch)

        try:
            if "error" in reply:
                error_message = f"{type(self).__name__} failed: {reply['error']}"
                raise EngineExecutionError(error_message)
            return [PairingNumbers(*pair) for pair in reply["result"]]
        except (KeyError, TypeError) as e:
            self.close()
            error_message = f"{type(self).__name__} sent a malformed reply: {reply}"
            raise EngineExecutionError(error_message) from e

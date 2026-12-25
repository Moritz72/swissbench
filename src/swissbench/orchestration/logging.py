from collections import Counter
from collections.abc import Mapping
from pathlib import Path
from typing import Protocol, override

import trfparse

from swissbench.common.evaluation import AttemptCount
from swissbench.common.trf import Trf


class FailureLogger(Protocol):
    """Record the failures of non-perfect engines."""

    def log(
        self,
        trf: Trf,
        *,
        prefix: str,
        engine: str,
        evaluation: Mapping[str, AttemptCount],
    ) -> None:
        """Record the tournament if the evaluation contains a failed criterion."""


class FileFailureLogger(FailureLogger):
    """Record the TRF files of non-perfect engines with failed criterion."""

    def __init__(self, directory: Path, *, limit: int = 10) -> None:
        """Initialize the instance."""
        self._directory = directory
        self._limit = limit
        self._counts = Counter()

        self._directory.mkdir(parents=True, exist_ok=True)

    @override
    def log(
        self,
        trf: Trf,
        *,
        prefix: str,
        engine: str,
        evaluation: Mapping[str, AttemptCount],
    ) -> None:
        """Save the TRF to a file with an indication of the failed criterion."""
        failures = (
            criterion
            for criterion, count in evaluation.items()
            if not count.perfect and self._counts[engine, criterion] < self._limit
        )
        failure = next(failures, None)

        if failure is None:
            return

        name = f"{prefix}_{engine}_{failure}.trf"
        trfparse.dump(trf, self._directory / name)  # ty: ignore[invalid-argument-type]
        self._counts[engine, failure] += 1

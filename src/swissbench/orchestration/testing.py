import tempfile
from collections import defaultdict
from collections.abc import Mapping, Sequence
from enum import StrEnum
from pathlib import Path

import trfparse

from swissbench.common.evaluation import AttemptCount, Evaluation, Evaluator
from swissbench.common.pairing import Pairings, get_pairings
from swissbench.common.trf import Trf
from swissbench.orchestration.engines import (
    EngineExecutionError,
    EngineTimeoutError,
    EngineWrapper,
)
from swissbench.orchestration.executor import EngineResult, Executor
from swissbench.orchestration.logging import FailureLogger
from swissbench.orchestration.tournaments import TournamentManager


class ErrorCriterion(StrEnum):
    """Criterion for engine execution errors."""

    TIMEOUT_ERROR = "T"
    UNKNOWN_ERROR = "U"

    @classmethod
    def from_error(cls, error: EngineExecutionError) -> ErrorCriterion:
        """Return an instance from the given error."""
        if isinstance(error, EngineTimeoutError):
            return ErrorCriterion.TIMEOUT_ERROR
        return ErrorCriterion.UNKNOWN_ERROR


def _add_errors(evaluation: Evaluation, *, engine_result: EngineResult) -> None:
    """Add the error attempt counts to the given evaluation."""
    timeout_attempts = AttemptCount()
    unknown_attempts = AttemptCount()

    match engine_result.error:
        case None:
            timeout_attempts.increment(success=True)
            unknown_attempts.increment(success=True)
        case EngineTimeoutError():
            timeout_attempts.increment(success=False)
            unknown_attempts.increment(success=True)
        case EngineExecutionError():
            unknown_attempts.increment(success=False)

    evaluation[ErrorCriterion.TIMEOUT_ERROR] = timeout_attempts
    evaluation[ErrorCriterion.UNKNOWN_ERROR] = unknown_attempts


def _get_pairings(
    engine_results: dict[str, EngineResult], *, trf: Trf
) -> dict[str, Pairings[int] | None]:
    """Convert the given engine results to pairings."""
    engine_pairings = {}

    for engine, result in engine_results.items():
        if result.error is not None:
            continue

        try:
            pairings = get_pairings(result.success, trf=trf)
            engine_pairings[engine] = pairings
        except ValueError as e:
            error_message = f"Invalid pairings: {e}"
            error = EngineExecutionError(error_message)
            engine_results[engine] = EngineResult(success=[], error=error)

    return engine_pairings


def check_optimality(  # noqa: PLR0913
    evaluator: Evaluator,
    engines: Sequence[EngineWrapper],
    *,
    tournament_manager: TournamentManager,
    tournaments: int,
    timeout: float,
    failure_logger: FailureLogger | None = None,
) -> Mapping[str, Evaluation]:
    """Test optimality of different engines with the given evaluator."""
    evaluations = {
        engine.name: defaultdict[str, AttemptCount](AttemptCount) for engine in engines
    }

    engine_wrappers = {engine.name: engine for engine in engines}
    executor = Executor(engine_wrappers, timeout=timeout)

    with tempfile.TemporaryDirectory() as tmp:
        trf_file = Path(tmp) / "tournament.trf"

        for i in range(tournaments):
            trf = tournament_manager.new()
            round_number = max(len(player.rounds) for player in trf.players)

            for j in range(round_number, trf.rounds):
                trfparse.dump(trf, trf_file)  # ty: ignore[invalid-argument-type]
                engine_results = executor.run(trf_file)

                numbered_pairings = _get_pairings(engine_results, trf=trf)
                round_evaluations = evaluator(numbered_pairings, trf=trf)

                for engine, engine_result in engine_results.items():
                    evaluation = round_evaluations.get(engine, {})
                    _add_errors(evaluation, engine_result=engine_result)
                    round_evaluations[engine] = evaluation

                perfect_engine = None
                for engine, evaluation in round_evaluations.items():
                    is_perfect = all(
                        attempt_count.perfect for attempt_count in evaluation.values()
                    )

                    if is_perfect:
                        perfect_engine = engine
                    elif failure_logger is not None:
                        prefix = f"{i + 1:0{len(str(tournaments))}d}_{j + 1:04d}"
                        failure_logger.log(
                            trf, prefix=prefix, engine=engine, evaluation=evaluation
                        )

                    for criterion, value in evaluation.items():
                        evaluations[engine][criterion] += value

                if perfect_engine is None:
                    break
                perfect_pairings = numbered_pairings[perfect_engine]
                if perfect_pairings is None:
                    break
                trf = tournament_manager.add(perfect_pairings)

    return evaluations

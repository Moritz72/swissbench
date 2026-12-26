from argparse import ArgumentParser
from collections.abc import Mapping, Sequence
from pathlib import Path

from scripts.draw_table import get_markdown_table
from swissbench.common.evaluation import Evaluation, Evaluator
from swissbench.dubov.evaluation import evaluate as evaluate_dubov
from swissbench.dutch.evaluation import evaluate as evaluate_dutch
from swissbench.orchestration.engines import (
    ChesspairingDutchEngine,
    EngineWrapper,
    Py4SwissDutchEngine, BbpPairingsEngine,
)
from swissbench.orchestration.logging import FileFailureLogger
from swissbench.orchestration.testing import check_optimality
from swissbench.orchestration.tournaments import (
    RandomResultGenerator,
    RandomTournamentConfig,
    RandomTournamentGenerator,
    TournamentManager,
)


def _get_engines(method: str) -> list[EngineWrapper]:
    """Return the engines for the given method."""
    engines = []
    engines_classes = (BbpPairingsEngine, ChesspairingDutchEngine, Py4SwissDutchEngine)

    for engine_class in engines_classes:
        try:
            engines.append(engine_class(method))
        except ValueError:
            pass

    return engines


def _run(
    evaluator: Evaluator,
    engines: Sequence[EngineWrapper],
    *,
    tournaments: int,
    seed: int | None,
    log_directory: Path | None,
) -> Mapping[str, Evaluation]:
    """Compare the given engines in terms of optimality."""
    config = RandomTournamentConfig()
    tournament_generator = RandomTournamentGenerator(config=config, seed=seed)

    result_generator = RandomResultGenerator(seed=seed)

    tournament_manager = TournamentManager(
        tournament_generator=tournament_generator, result_generator=result_generator
    )

    if log_directory is not None:
        failure_logger = FileFailureLogger(log_directory)
    else:
        failure_logger = None

    return check_optimality(
        evaluator,
        engines,
        tournament_manager=tournament_manager,
        tournaments=tournaments,
        timeout=3,
        failure_logger=failure_logger,
    )


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("-m", "--method", type=str, default="dutch")
    parser.add_argument("-n", "--tournaments", type=int, default=100)
    parser.add_argument("-s", "--seed", type=int)
    parser.add_argument("-l", "--log-directory", type=Path)
    args = parser.parse_args()

    match args.method:
        case "dutch":
            evaluator = evaluate_dutch
        case "dubov":
            evaluator = evaluate_dubov
        case _:
            error_message = "Invalid method"
            raise ValueError(error_message)

    evaluations = _run(
        evaluator,
        _get_engines(args.method),
        tournaments=args.tournaments,
        seed=args.seed,
        log_directory=args.log_directory,
    )

    table = get_markdown_table(evaluations)
    print(table)

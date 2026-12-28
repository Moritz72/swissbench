from argparse import ArgumentParser
from collections.abc import Mapping, Sequence
from pathlib import Path

from scripts.draw_table import get_markdown_table
from swissbench.burstein.evaluation import evaluate as evaluate_burstein
from swissbench.common.evaluation import Evaluation
from swissbench.dubov.evaluation import evaluate as evaluate_dubov
from swissbench.dutch.evaluation import evaluate as evaluate_dutch
from swissbench.orchestration.engines import (
    BbpPairingsEngine,
    ChesspairingEngine,
    EngineWrapper,
    Py4SwissEngine,
)
from swissbench.orchestration.logging import FileFailureLogger
from swissbench.orchestration.testing import check_optimality
from swissbench.orchestration.tournaments import (
    RandomPairingGenerator,
    RandomResultGenerator,
    RandomTournamentGenerator,
    TournamentManager,
    burstein_seeding,
    no_seeding,
)


def _get_engines(method: str) -> list[EngineWrapper]:
    """Return the engines for the given method."""
    engines_classes = (BbpPairingsEngine, ChesspairingEngine, Py4SwissEngine)
    return [
        engine_class(method)
        for engine_class in engines_classes
        if method in engine_class.methods
    ]


def _run(
    method: str,
    engines: Sequence[EngineWrapper],
    *,
    tournaments: int,
    seed: int | None,
    log_directory: Path | None,
) -> Mapping[str, Evaluation]:
    """Compare the given engines in terms of optimality."""
    match method:
        case "dutch":
            evaluator = evaluate_dutch
            seeding_round_setter = no_seeding
        case "dubov":
            evaluator = evaluate_dubov
            seeding_round_setter = no_seeding
        case "burstein":
            evaluator = evaluate_burstein
            seeding_round_setter = burstein_seeding
        case _:
            error_message = "Invalid method"
            raise ValueError(error_message)

    tournament_generator = RandomTournamentGenerator(seed=seed)
    pairing_generator = RandomPairingGenerator(seed=seed)
    result_generator = RandomResultGenerator(seed=seed)

    tournament_manager = TournamentManager(
        tournament_generator=tournament_generator,
        pairing_generator=pairing_generator,
        result_generator=result_generator,
        seeding_round_setter=seeding_round_setter,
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

    evaluations = _run(
        args.method,
        _get_engines(args.method),
        tournaments=args.tournaments,
        seed=args.seed,
        log_directory=args.log_directory,
    )

    table = get_markdown_table(evaluations)
    print(table)

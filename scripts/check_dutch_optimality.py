from argparse import ArgumentParser
from collections.abc import Mapping, Sequence
from pathlib import Path

from scripts.draw_table import get_markdown_table
from swissbench.common.evaluation import Evaluation
from swissbench.dutch.evaluation import evaluate
from swissbench.orchestration.engines import (
    BbpPairingsEngine,
    ChesspairingDutchEngine,
    EngineWrapper,
    Py4SwissDutchEngine,
)
from swissbench.orchestration.logging import FileFailureLogger
from swissbench.orchestration.testing import check_optimality
from swissbench.orchestration.tournaments import (
    RandomResultGenerator,
    RandomTournamentConfig,
    RandomTournamentGenerator,
    TournamentManager,
)


def run(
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
        evaluate,
        engines,
        tournament_manager=tournament_manager,
        tournaments=tournaments,
        timeout=3,
        failure_logger=failure_logger,
    )


if __name__ == "__main__":
    engines = [BbpPairingsEngine(), ChesspairingDutchEngine(), Py4SwissDutchEngine()]

    parser = ArgumentParser()
    parser.add_argument("-n", "--tournaments", type=int, default=100)
    parser.add_argument("-s", "--seed", type=int)
    parser.add_argument("-l", "--log-directory", type=Path)
    args = parser.parse_args()

    evaluations = run(
        engines,
        tournaments=args.tournaments,
        seed=args.seed,
        log_directory=args.log_directory,
    )

    table = get_markdown_table(evaluations)
    print(table)

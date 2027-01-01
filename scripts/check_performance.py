from argparse import ArgumentParser

from swissbench.engines import ENGINES
from swissbench.engines.base import EngineWrapper
from swissbench.engines.wrappers import BbpPairingsEngine
from swissbench.orchestration.performance import TimingMetrics, check_performance
from swissbench.orchestration.tournaments import (
    EnginePairingGenerator,
    RandomResultGenerator,
    RandomTournamentGenerator,
    TournamentManager,
    burstein_seeding,
    no_seeding,
)


def _run(
    method: str,
    engine_class: type[EngineWrapper],
    *,
    tournaments: int,
    seed: int | None,
) -> TimingMetrics:
    """Test the performance of the given engine."""
    if method == "burstein":
        seeding_round_setter = burstein_seeding
        pairing_generator = EnginePairingGenerator(BbpPairingsEngine("dutch"))
    else:
        seeding_round_setter = no_seeding
        pairing_generator = None

    tournament_generator = RandomTournamentGenerator(seed=seed)
    result_generator = RandomResultGenerator(seed=seed)

    tournament_manager = TournamentManager(
        tournament_generator=tournament_generator,
        pairing_generator=pairing_generator,
        result_generator=result_generator,
        seeding_round_setter=seeding_round_setter,
    )

    with engine_class(method) as engine:
        return check_performance(
            engine,
            tournament_manager=tournament_manager,
            tournaments=tournaments,
            timeout=3,
        )


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("-e", "--engine", type=str)
    parser.add_argument("-m", "--method", type=str, default="dutch")
    parser.add_argument("-n", "--tournaments", type=int, default=100)
    parser.add_argument("-s", "--seed", type=int)
    args = parser.parse_args()

    metrics = _run(
        args.method, ENGINES[args.engine], tournaments=args.tournaments, seed=args.seed
    )
    print(metrics)

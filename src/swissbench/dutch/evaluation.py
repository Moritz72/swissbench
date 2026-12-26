from enum import StrEnum

from trfparse import Color, ForbiddenGroup

from swissbench.common.evaluation import AttemptCount, Evaluation, compare_values
from swissbench.common.pairing import Pairing, Pairings
from swissbench.common.trf import Trf
from swissbench.dutch.brackets import Bracket, get_brackets
from swissbench.dutch.criteria import (
    absolute,
    bye,
    color,
    completion,
    permutation,
    quality,
)
from swissbench.dutch.stats import PlayerStats, get_stats


class Criterion(StrEnum):
    """Criteria to evaluate."""

    ABSOLUTE_C1 = "C1"
    ABSOLUTE_C2 = "C2"
    ABSOLUTE_C3 = "C3"
    COMPLETION_C4 = "C4"
    BYE_C5 = "C5"
    QUALITY_C6 = "C6"
    QUALITY_C7 = "C7"
    QUALITY_C8 = "C8"
    QUALITY_C9 = "C9"
    QUALITY_C10 = "C10"
    QUALITY_C11 = "C11"
    QUALITY_C12 = "C12"
    QUALITY_C13 = "C13"
    QUALITY_C14 = "C14"
    QUALITY_C15 = "C15"
    QUALITY_C16 = "C16"
    QUALITY_C17 = "C17"
    QUALITY_C18 = "C18"
    QUALITY_C19 = "C19"
    QUALITY_C20 = "C20"
    QUALITY_C21 = "C21"
    HETEROGENEOUS_EXCHANGE = "D1"
    HETEROGENEOUS_TRANSPOSITION = "D2"
    HOMOGENEOUS_EXCHANGE_1 = "D3-1"
    HOMOGENEOUS_EXCHANGE_2 = "D3-2"
    HOMOGENEOUS_EXCHANGE_3 = "D3-3"
    HOMOGENEOUS_EXCHANGE_4 = "D3-4"
    HOMOGENEOUS_TRANSPOSITION = "D4"
    COLOR = "E"
    MISSING_PAIRING = "M"
    NOT_TO_PAIR = "N"
    ORDER = "O"


_QUALITY_FUNCTIONS = {
    Criterion.QUALITY_C6: quality.c6,
    Criterion.QUALITY_C7: quality.c7,
    Criterion.QUALITY_C8: quality.c8,
    Criterion.QUALITY_C9: quality.c9,
    Criterion.QUALITY_C10: quality.c10,
    Criterion.QUALITY_C11: quality.c11,
    Criterion.QUALITY_C12: quality.c12,
    Criterion.QUALITY_C13: quality.c13,
    Criterion.QUALITY_C14: quality.c14,
    Criterion.QUALITY_C15: quality.c15,
    Criterion.QUALITY_C16: quality.c16,
    Criterion.QUALITY_C17: quality.c17,
    Criterion.QUALITY_C18: quality.c18,
    Criterion.QUALITY_C19: quality.c19,
    Criterion.QUALITY_C20: quality.c20,
    Criterion.QUALITY_C21: quality.c21,
}


def _get_pair_score(pair: Pairing[PlayerStats]) -> tuple[int, int, int]:
    """Return a score for a pair of players for purpose of sorting the round pairing."""
    # FIDE handbook: "C.04.2 | 3 Pairing, Colour and Publishing Rules | 3.6"
    # After a pairing is complete, sort the pairs before publishing them. The
    # recommended sorting criteria are (with descending priority):
    # 3.6.1 the highest score of the higher ranked participant of the involved pairs;
    # 3.6.2 the highest sum of the scores of both participants of the involved pairs;
    # 3.6.3 the smallest TPN of the higher ranked participant of the involved pairs.

    # Note that for some reason, here, "score" and "ranked" uses the points without
    # acceleration while in all other cases the points with acceleration are used.

    white_score = (pair.white.points, -pair.white.number)
    black_score = (pair.black.points, -pair.black.number)

    if black_score > white_score:
        return pair.black.points, pair.white.points, -pair.black.number
    return pair.white.points, pair.black.points, -pair.white.number


def _evaluate_order(pairings: Pairings[PlayerStats], *, evaluation: Evaluation) -> None:
    """Evaluate the given pairings with respect its ordering."""
    sorted_pairs = sorted(pairings.pairs, key=_get_pair_score, reverse=True)
    evaluation[Criterion.ORDER].increment(pairings.pairs == sorted_pairs)


def _evaluate_color(
    pairings: Pairings[PlayerStats], *, initial_color: Color, evaluation: Evaluation
) -> None:
    """Evaluate the given pairings with respect to the color criteria."""
    for pair in pairings.pairs:
        results = (
            color.e1(pair),
            color.e2(pair),
            color.e3(pair),
            color.e4(pair),
            color.e5(pair, initial_color=initial_color),
        )

        first_conclusive = next(result for result in results if result is not None)
        evaluation[Criterion.COLOR].increment(first_conclusive)


def _evaluate_absolute(
    pairings: Pairings[PlayerStats],
    *,
    forbidden_groups: list[ForbiddenGroup],
    evaluation: Evaluation,
) -> None:
    """Evaluate the given pairings with respect to the absolute criteria."""
    for pair in pairings.pairs:
        c1_evluation = absolute.c1(pair, forbidden_groups=forbidden_groups)
        evaluation[Criterion.ABSOLUTE_C1].increment(c1_evluation)

        c3_evaluation = absolute.c3(pair)
        evaluation[Criterion.ABSOLUTE_C3].increment(c3_evaluation)

    c2_evaluation = absolute.c2(pairings.bye_assignee)
    evaluation[Criterion.ABSOLUTE_C2].increment(c2_evaluation)


def _evaluate_completion(
    pairings: Pairings[PlayerStats], *, trf: Trf, evaluation: Evaluation
) -> None:
    """Evaluate the given pairings with respect to the completion criterion."""
    evaluation[Criterion.COMPLETION_C4].increment(completion.c4(pairings, trf=trf))


def _evaluate_bye(
    pairings: dict[str, Pairings[PlayerStats]],
    *,
    evaluations: dict[str, Evaluation],
) -> None:
    """Evaluate the given pairings with respect to the PAB criterion."""
    values = {
        engine: bye.c5(pairings.bye_assignee) for engine, pairings in pairings.items()
    }
    for engine, success in compare_values(values):
        evaluations[engine][Criterion.BYE_C5].increment(success)


def _is_legal_pairing(evaluation: Evaluation) -> bool:
    """Check whether the pairings are evaluated as being legal."""
    criteria = (
        Criterion.ABSOLUTE_C1,
        Criterion.ABSOLUTE_C2,
        Criterion.ABSOLUTE_C3,
        Criterion.COMPLETION_C4,
    )
    return all(evaluation[criterion].perfect for criterion in criteria)


def _evaluate_quality(
    i: int,
    brackets_lists: dict[str, list[Bracket]],
    *,
    evaluations: dict[str, Evaluation],
) -> None:
    """Evaluate the given brackets with respect to the quality criteria."""
    for criterion, function in _QUALITY_FUNCTIONS.items():
        values = {
            engine: function(i, brackets=brackets)
            for engine, brackets in brackets_lists.items()
        }

        for engine, success in compare_values(values):
            evaluations[engine][criterion].increment(success)
            if not success:
                brackets_lists.pop(engine)


def _evaluate_permutation(
    i: int,
    brackets_lists: dict[str, list[Bracket]],
    *,
    evaluations: dict[str, Evaluation],
) -> None:
    """Evaluate the given brackets with respect to permutation criteria."""
    values = {
        engine: permutation.heterogeneous_exchange_and_transposition(brackets[i])
        for engine, brackets in brackets_lists.items()
    }
    hetero_exchange = {engine: value[0] for engine, value in values.items()}
    hetero_transpo = {engine: value[1] for engine, value in values.items()}

    values = {
        engine: permutation.homogeneous_exchange_and_transposition(brackets[i])
        for engine, brackets in brackets_lists.items()
    }
    homo_exchange_1 = {engine: value[0][0] for engine, value in values.items()}
    homo_exchange_2 = {engine: value[0][1] for engine, value in values.items()}
    homo_exchange_3 = {engine: value[0][2] for engine, value in values.items()}
    homo_exchange_4 = {engine: value[0][3] for engine, value in values.items()}
    homo_transpo = {engine: value[1] for engine, value in values.items()}

    values_tuple = (
        (Criterion.HETEROGENEOUS_EXCHANGE, hetero_exchange),
        (Criterion.HETEROGENEOUS_TRANSPOSITION, hetero_transpo),
        (Criterion.HOMOGENEOUS_EXCHANGE_1, homo_exchange_1),
        (Criterion.HOMOGENEOUS_EXCHANGE_2, homo_exchange_2),
        (Criterion.HOMOGENEOUS_EXCHANGE_3, homo_exchange_3),
        (Criterion.HOMOGENEOUS_EXCHANGE_4, homo_exchange_4),
        (Criterion.HOMOGENEOUS_TRANSPOSITION, homo_transpo),
    )

    for criterion, values in values_tuple:
        active_values = {
            engine: value
            for engine, value in values.items()
            if engine in brackets_lists
        }

        for engine, success in compare_values(active_values):
            evaluations[engine][criterion].increment(success)
            if not success:
                brackets_lists.pop(engine)


def _loop_brackets(
    brackets_lists: dict[str, list[Bracket]], *, evaluations: dict[str, Evaluation]
) -> None:
    """Evaluate the given brackets and stop on failure."""
    i = 0

    while brackets_lists:
        brackets_lists = {
            engine: brackets
            for engine, brackets in brackets_lists.items()
            if len(brackets) > i and not brackets[i].is_bye_bracket
        }

        _evaluate_quality(i, brackets_lists, evaluations=evaluations)
        _evaluate_permutation(i, brackets_lists, evaluations=evaluations)

        i += 1


def _get_mapped_pairings(
    pairings: Pairings[int], *, stats: dict[int, PlayerStats]
) -> Pairings[PlayerStats] | None:
    """Map the given pairing numbers to player stats."""
    try:
        return pairings.mapped(stats)
    except KeyError:
        return None


def evaluate(
    numbered_pairings: dict[str, Pairings[int] | None], *, trf: Trf
) -> dict[str, Evaluation]:
    """Evaluate the given pairings."""
    evaluations: dict[str, Evaluation] = {
        engine: {criterion: AttemptCount() for criterion in Criterion}
        for engine in numbered_pairings
    }

    initial_color = trf.initial_color
    forbidden_groups = trf.forbidden_groups or []
    stats = get_stats(trf)
    engine_pairings = {}
    missing_pairings = set()

    for engine, pairings in numbered_pairings.items():
        if pairings is None:
            missing_pairings.add(engine)
            evaluations[engine][Criterion.NOT_TO_PAIR].increment(success=True)
            continue

        mapped = _get_mapped_pairings(pairings, stats=stats)
        if mapped is None:
            evaluations[engine][Criterion.NOT_TO_PAIR].increment(success=False)
        else:
            evaluations[engine][Criterion.NOT_TO_PAIR].increment(success=True)
            engine_pairings[engine] = mapped

    for engine, pairings in engine_pairings.items():
        evaluation = evaluations[engine]
        _evaluate_order(pairings, evaluation=evaluation)
        _evaluate_color(pairings, initial_color=initial_color, evaluation=evaluation)
        _evaluate_absolute(
            pairings, evaluation=evaluation, forbidden_groups=forbidden_groups
        )
        _evaluate_completion(pairings, trf=trf, evaluation=evaluation)

    engine_pairings = {
        engine: pairings
        for engine, pairings in engine_pairings.items()
        if _is_legal_pairing(evaluations[engine])
    }

    _evaluate_bye(engine_pairings, evaluations=evaluations)

    brackets_lists = {
        engine: get_brackets(pairings) for engine, pairings in engine_pairings.items()
    }

    if len(brackets_lists) > 0:
        for engine in missing_pairings:
            evaluations[engine][Criterion.MISSING_PAIRING].increment(success=False)

    _loop_brackets(brackets_lists, evaluations=evaluations)

    return evaluations

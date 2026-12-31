from enum import StrEnum

from trfparse import Color, ForbiddenGroup

from swissbench.burstein.brackets import Bracket, get_brackets
from swissbench.burstein.criteria import (
    absolute,
    bye,
    color,
    completion,
    permutation,
    quality,
)
from swissbench.burstein.stats import PlayerStats, get_stats
from swissbench.common.evaluation import AttemptCount, Evaluation, compare_values
from swissbench.common.pairing import Pairings
from swissbench.common.stats import get_pair_score
from swissbench.common.trf import Trf


class Criterion(StrEnum):
    """Criteria to evaluate."""

    BYE_B1 = "B1"
    BYE_B2 = "B2"
    BYE_B3 = "B3"
    ABSOLUTE_C1 = "C1"
    ABSOLUTE_C2 = "C2"
    ABSOLUTE_C3 = "C3"
    COMPLETION_C4 = "C4"
    QUALITY_C5 = "C5"
    QUALITY_C6 = "C6"
    QUALITY_C7 = "C7"
    QUALITY_C8 = "C8"
    TRANSPOSITION = "D"
    COLOR = "E"
    MISSING_PAIRING = "M"
    NOT_TO_PAIR = "N"
    ORDER = "O"


_BYE_FUNCTIONS = {
    Criterion.BYE_B1: bye.b1,
    Criterion.BYE_B2: bye.b2,
    Criterion.BYE_B3: bye.b3,
}
_QUALITY_FUNCTIONS = {
    Criterion.QUALITY_C5: quality.c5,
    Criterion.QUALITY_C6: quality.c6,
    Criterion.QUALITY_C7: quality.c7,
    Criterion.QUALITY_C8: quality.c8,
}


def _evaluate_order(pairings: Pairings[PlayerStats], *, evaluation: Evaluation) -> None:
    """Evaluate the given pairings with respect its ordering."""
    sorted_pairs = sorted(pairings.pairs, key=get_pair_score, reverse=True)
    evaluation[Criterion.ORDER].increment(pairings.pairs == sorted_pairs)


def _evaluate_color(
    pairings: Pairings[PlayerStats], *, initial_color: Color, evaluation: Evaluation
) -> None:
    """Evaluate the given pairings with respect to the color criteria."""
    for pair in pairings.pairs:
        results = (
            color.e1(pair, initial_color=initial_color),
            color.e2(pair),
            color.e3(pair),
            color.e4(pair),
            color.e5(pair),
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
    """Evaluate the given pairings with respect to the bye criteria."""
    bye_assignees = {
        engine: pairings.bye_assignee for engine, pairings in pairings.items()
    }

    for criterion, function in _BYE_FUNCTIONS.items():
        values = {
            engine: function(bye_assignee)
            for engine, bye_assignee in bye_assignees.items()
        }

        for engine, success in compare_values(values):
            evaluations[engine][criterion].increment(success)
            if not success:
                bye_assignees.pop(engine)


def _is_legal_pairing(evaluation: Evaluation) -> bool:
    """Check whether the pairings are evaluated as being legal."""
    criteria = (
        Criterion.ABSOLUTE_C1,
        Criterion.ABSOLUTE_C2,
        Criterion.ABSOLUTE_C3,
        Criterion.COMPLETION_C4,
    )
    return all(evaluation[criterion].perfect for criterion in criteria)


def _has_optimal_bye(evaluation: Evaluation) -> bool:
    """Check whether the pairings chose the best bye assignee."""
    criteria = (Criterion.BYE_B1, Criterion.BYE_B2, Criterion.BYE_B3)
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
        engine: permutation.transposition(brackets[i])
        for engine, brackets in brackets_lists.items()
    }

    for engine, success in compare_values(values):
        evaluations[engine][Criterion.TRANSPOSITION].increment(success)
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

    if len(engine_pairings) == 0:
        return evaluations

    for engine in numbered_pairings:
        success = engine not in missing_pairings
        evaluations[engine][Criterion.MISSING_PAIRING].increment(success=success)

    _evaluate_bye(engine_pairings, evaluations=evaluations)

    brackets_lists = {
        engine: get_brackets(pairings)
        for engine, pairings in engine_pairings.items()
        if _has_optimal_bye(evaluations[engine])
    }

    _loop_brackets(brackets_lists, evaluations=evaluations)

    return evaluations

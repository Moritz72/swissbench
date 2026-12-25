import re
from collections.abc import Iterable, Mapping
from typing import Any

from swissbench.common.evaluation import AttemptCount, Evaluation


def _criterion_sort_key(criterion: str) -> tuple[Any, ...]:
    """Return a natural sort key for a criterion."""
    return tuple(
        int(part) if part.isdecimal() else part
        for part in re.split(r"(\d+)", criterion)
    )


def _get_markdown_row(values: Iterable[str]) -> str:
    """Return a table row."""
    return f"| {' | '.join(values)} |"


def _get_markdown_cell(counts: dict[str, AttemptCount], criterion: str) -> str:
    """Return a table entry for indicating pass or fail."""
    if criterion not in counts:
        return "–"  # noqa: RUF001
    return "✅" if counts[criterion].perfect else "❌"


def get_markdown_table(evaluations: Mapping[str, Evaluation]) -> str:
    """Render the given evaluations as a Markdown table."""
    if not evaluations:
        return ""
    criteria = sorted(
        set().union(*(d.keys() for d in evaluations.values())),
        key=_criterion_sort_key,
    )

    header = _get_markdown_row(["Criterion", *map(str, evaluations)])
    separator = _get_markdown_row(["---", *[":---:"] * len(evaluations)])

    body = []
    for criterion in criteria:
        cells = [str(criterion)]
        cells.extend(
            _get_markdown_cell(counts, criterion) for counts in evaluations.values()
        )
        body.append(_get_markdown_row(cells))

    return "\n".join([header, separator, *body])

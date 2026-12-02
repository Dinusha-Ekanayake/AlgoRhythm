"""Validation and normalisation of submitted answers.

Converts JSON answer values into the hashable forms used as Experta fact
values and rejects anything the knowledge module does not define.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from app.engine.base import UNKNOWN
from app.knowledge.loader import KnowledgeModule, Question


@dataclass(frozen=True)
class AnswerIssue:
    question: str
    message: str


class AnswerValidationError(ValueError):
    def __init__(self, issues: list[AnswerIssue]) -> None:
        super().__init__("; ".join(f"{i.question}: {i.message}" for i in issues))
        self.issues = issues


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _number(q: Question, value: Any, label: str = "value") -> float | int:
    if not _is_number(value):
        raise ValueError(f"{label} must be a number")
    if not math.isfinite(value):
        raise ValueError(f"{label} must be finite")
    if q.min is not None and value < q.min:
        raise ValueError(f"{label} must be at least {q.min:g}")
    if q.max is not None and value > q.max:
        raise ValueError(f"{label} must be at most {q.max:g}")
    if q.integer:
        if float(value) != int(value):
            raise ValueError(f"{label} must be a whole number")
        return int(value)
    return float(value)


def _normalise_one(q: Question, value: Any) -> Any:
    if value == UNKNOWN:
        if not q.allow_unknown:
            raise ValueError("this question needs an answer; 'unknown' is not accepted")
        return UNKNOWN
    if q.type == "single":
        if not isinstance(value, str) or value not in q.option_ids():
            raise ValueError(f"'{value}' is not a valid option")
        return value
    if q.type == "multi":
        if not isinstance(value, list) or not value:
            raise ValueError("expected a non-empty list of options")
        if any(not isinstance(v, str) for v in value):
            raise ValueError("options must be strings")
        if len(set(value)) != len(value):
            raise ValueError("duplicate options")
        invalid = set(value) - q.option_ids()
        if invalid:
            raise ValueError(f"invalid options: {sorted(invalid)}")
        exclusive = {o.id for o in q.options if o.exclusive}
        if len(value) > 1 and exclusive & set(value):
            raise ValueError(f"'{sorted(exclusive & set(value))[0]}' cannot be combined with other options")
        return tuple(sorted(value))
    if q.type == "count":
        return _number(q, value)
    if q.type == "range":
        if not isinstance(value, dict) or set(value) != {"min", "max"}:
            raise ValueError("expected an object with 'min' and 'max'")
        low = _number(q, value["min"], "min")
        high = _number(q, value["max"], "max")
        if low > high:
            raise ValueError("min must not exceed max")
        return (low, high)
    raise ValueError(f"unsupported question type {q.type}")  # pragma: no cover


def normalise_answers(module: KnowledgeModule, answers: dict[str, Any]) -> dict[str, Any]:
    issues: list[AnswerIssue] = []
    result: dict[str, Any] = {}
    for qid, value in answers.items():
        if value is None:
            continue
        try:
            question = module.question(qid)
        except KeyError:
            issues.append(AnswerIssue(qid, f"not a question in the {module.title} consultation"))
            continue
        try:
            result[qid] = _normalise_one(question, value)
        except ValueError as exc:
            issues.append(AnswerIssue(qid, str(exc)))
    if issues:
        raise AnswerValidationError(issues)
    return result


def denormalise(question: Question, value: Any) -> Any:
    """Convert a normalised value back to its JSON form."""
    if value == UNKNOWN:
        return UNKNOWN
    if question.type == "multi":
        return list(value)
    if question.type == "range":
        return {"min": value[0], "max": value[1]}
    return value


def display_value(question: Question, value: Any) -> str:
    if value == UNKNOWN:
        return question.unknown_label
    labels = {o.id: o.label for o in question.options}
    if question.type == "single":
        return labels.get(value, str(value))
    if question.type == "multi":
        return ", ".join(labels.get(v, v) for v in value)
    if question.type == "range":
        return f"{value[0]:,} to {value[1]:,}"
    if question.type == "count":
        return f"{value:,}" + (f" {question.unit}" if question.unit else "")
    return str(value)  # pragma: no cover

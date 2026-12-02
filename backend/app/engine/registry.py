"""Rule metadata and the ``rule`` decorator.

Every Experta rule in AlgoRhythm is declared with :func:`rule`, which attaches
a :class:`RuleMeta` record (identifier, type, salience, explanation template,
sources, review status, provisional weight) and then wraps the function in an
Experta ``Rule`` with the salience implied by the rule type.

Salience implements the documented conflict-resolution policy: when several
activations are on the agenda at once, Experta fires the highest salience
first. Validation and exclusion therefore always run before ordinary
suitability conclusions.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

from .compat import Rule

RULE_TYPES = (
    "validation",
    "derivation",
    "exclusion",
    "condition",
    "question",
    "suitability",
    "explanation",
)

#: Conflict-resolution priorities (higher fires first).
SALIENCE: dict[str, int] = {
    "validation": 100,
    "derivation": 90,
    "exclusion": 80,
    "condition": 70,
    "question": 60,
    "suitability": 40,
    "explanation": 20,
}

REVIEW_STATUSES = (
    "sourced",  # correctness condition or property backed by a cited source
    "provisional",  # practical heuristic, not yet reviewed by a domain expert
    "expert_reviewed",  # reviewed by a named local expert (none yet)
    "user_defined",  # added through the knowledge-base editor
)


@dataclass(frozen=True)
class RuleMeta:
    id: str
    type: str
    salience: int
    conditions: str
    conclusion: str
    explanation: str
    sources: tuple[str, ...] = ()
    status: str = "provisional"
    weight: float | None = None
    dim: str | None = None
    gates: tuple[str, ...] = ()
    extra: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "type": self.type,
            "salience": self.salience,
            "conditions": self.conditions,
            "conclusion": self.conclusion,
            "explanation": self.explanation,
            "sources": list(self.sources),
            "status": self.status,
            "weight": self.weight,
            "dimension": self.dim,
            "gates": list(self.gates),
        }


def rule(
    rule_id: str,
    rule_type: str,
    *patterns: Any,
    conditions: str,
    conclusion: str,
    explanation: str,
    sources: tuple[str, ...] | list[str] = (),
    status: str = "provisional",
    weight: float | None = None,
    dim: str | None = None,
    gates: tuple[str, ...] = (),
) -> Callable[[Callable[..., Any]], Rule]:
    """Declare an Experta rule together with its documented metadata.

    ``gates`` lists questions whose answers only establish that the rule is
    *applicable* (for example the objective). They are recorded as context in
    the provenance of a support, but are not treated as the evidence whose
    reuse would make two supports correlated (see uncertainty_method.md).
    """
    if rule_type not in SALIENCE:
        raise ValueError(f"{rule_id}: unknown rule type {rule_type!r}")
    if status not in REVIEW_STATUSES:
        raise ValueError(f"{rule_id}: unknown review status {status!r}")
    if rule_type == "suitability" and (weight is None or dim is None):
        raise ValueError(f"{rule_id}: suitability rules need a weight and a dimension")
    if weight is not None and not -1.0 <= weight <= 1.0:
        raise ValueError(f"{rule_id}: weight must lie in [-1, 1]")

    meta = RuleMeta(
        id=rule_id,
        type=rule_type,
        salience=SALIENCE[rule_type],
        conditions=conditions,
        conclusion=conclusion,
        explanation=explanation,
        sources=tuple(sources),
        status=status,
        weight=weight,
        dim=dim,
        gates=tuple(gates),
    )

    def decorate(fn: Callable[..., Any]) -> Rule:
        fn.meta = meta  # type: ignore[attr-defined]
        return Rule(*patterns, salience=meta.salience)(fn)

    return decorate


def rules_of(engine_cls: type) -> list[RuleMeta]:
    """Return the metadata of every rule declared on an engine class."""
    metas: list[RuleMeta] = []
    seen: set[str] = set()
    for klass in reversed(engine_cls.__mro__):
        for value in vars(klass).values():
            meta = getattr(value, "meta", None)
            if isinstance(value, Rule) and isinstance(meta, RuleMeta) and meta.id not in seen:
                seen.add(meta.id)
                metas.append(meta)
    return metas

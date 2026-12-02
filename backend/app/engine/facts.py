"""Fact types held in Experta working memory.

Working memory is rebuilt from the current answer set on every evaluation,
so no conclusion can outlive the evidence it was derived from.

Fact fields
-----------
Answer(q, v)
    A user answer. ``v`` is an option id (str), a number, a sorted tuple of
    option ids (multi-select) or a ``(min, max)`` tuple (range). The string
    ``"unknown"`` is a first-class value meaning "the user does not know";
    it is never treated as ``False``.
Candidate(id)
    An algorithm in the scope of the current consultation.
Prop(cand, key, value)
    A machine-readable property of a candidate, loaded from the knowledge
    files (for example ``stable=False``).
Derived(name, value, cf, evidence)
    An intermediate conclusion. ``cf`` is the certainty of the conclusion
    (0..1) and ``evidence`` is the frozenset of question ids it rests on.
Excluded / Conditional / Support / Ask / Conflict / Unsupported / Note /
Pipeline
    Conclusions asserted by rules through the helpers in ``base.py``.
"""

from __future__ import annotations

from .compat import Fact


class Answer(Fact):
    """A user answer: q (question id), v (value)."""


class Candidate(Fact):
    """A candidate algorithm within the consultation scope: id."""


class Prop(Fact):
    """Candidate property: cand, key, value."""


class Derived(Fact):
    """Intermediate conclusion: name, value, cf, evidence, rule."""


class Excluded(Fact):
    """A known essential condition is violated: cand, rule, reason, evidence."""


class Conditional(Fact):
    """An essential condition is unknown: cand, rule, reason, question, evidence."""


class Support(Fact):
    """Suitability evidence: cand, rule, cf, dim, reason, evidence."""


class Ask(Fact):
    """The consultation needs this question answered: q, rule, reason."""


class Conflict(Fact):
    """Contradictory requirements: rule, reason, relax, evidence."""


class Unsupported(Fact):
    """The request is outside the supported scope: rule, reason, steps, evidence."""


class Note(Fact):
    """Explanatory note, optionally tied to a candidate: cand, rule, text."""


class Pipeline(Fact):
    """A required pipeline step for a candidate: cand, rule, order, step."""

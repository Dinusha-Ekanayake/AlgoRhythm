"""Shared recommendation engine: instrumented Experta forward chaining.

Each knowledge module subclasses :class:`RecommendationEngine` and declares its
rules with :func:`app.engine.registry.rule`. This base class supplies:

* working-memory loading from the current answer set (rebuilt on every
  evaluation, so changed answers can never leave stale conclusions behind);
* an instrumented copy of Experta's ``run`` loop that records, per cycle, the
  agenda (conflict set) in priority order and the activation selected;
* assertion helpers that derive *evidence provenance* (which questions a
  conclusion rests on) and *premise certainty* (minimum CF of matched derived
  facts) automatically from the facts the firing rule actually matched.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable

from .compat import KnowledgeEngine
from .facts import (
    Answer,
    Ask,
    Candidate,
    Conditional,
    Conflict,
    Derived,
    Excluded,
    Note,
    Pipeline,
    Prop,
    Support,
    Unsupported,
)
from .registry import RuleMeta

UNKNOWN = "unknown"


class _SafeDict(dict):
    def __missing__(self, key: str) -> str:
        return "{" + key + "}"


def describe_fact(fact: Any) -> str | None:
    """Short human-readable form of a fact for the reasoning trace."""
    if isinstance(fact, Answer):
        return f"Answer {fact['q']} = {_fmt(fact['v'])}"
    if isinstance(fact, Derived):
        return f"Derived {fact['name']} = {_fmt(fact['value'])} (cf {fact['cf']:.2f})"
    if isinstance(fact, Prop):
        return f"Property {fact['cand']}.{fact['key']} = {_fmt(fact['value'])}"
    if isinstance(fact, Excluded):
        return f"Excluded {fact['cand']}"
    if isinstance(fact, Conditional):
        return f"Conditional {fact['cand']} on {fact['question']}"
    if isinstance(fact, Support):
        return f"Support {fact['cand']} {fact['cf']:+.2f} [{fact['dim']}]"
    if isinstance(fact, Ask):
        return f"Ask {fact['q']}"
    if isinstance(fact, Conflict):
        return "Conflict"
    if isinstance(fact, Unsupported):
        return "Unsupported request"
    if isinstance(fact, Note):
        return f"Note{(' for ' + fact['cand']) if fact['cand'] else ''}"
    if isinstance(fact, Pipeline):
        return f"Pipeline step for {fact['cand']}"
    return None


def _fmt(value: Any) -> str:
    if isinstance(value, tuple):
        return "[" + ", ".join(_fmt(v) for v in value) + "]"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


@dataclass
class _Firing:
    meta: RuleMeta
    facts: frozenset
    entry: dict[str, Any]
    evidence: frozenset[str] = field(default_factory=frozenset)
    context: frozenset[str] = field(default_factory=frozenset)
    premise_cf: float = 1.0

    @property
    def provenance(self) -> frozenset[str]:
        """Every question the conclusion depends on (evidence and gates)."""
        return self.evidence | self.context


class RecommendationEngine(KnowledgeEngine):
    """Base engine. Subclasses set ``category`` and declare rules."""

    category: str = ""

    def __init__(self, module: Any) -> None:
        super().__init__()
        self.module = module
        self.trace: list[dict[str, Any]] = []
        self.agenda_log: list[dict[str, Any]] = []
        self._firing: _Firing | None = None

    # ------------------------------------------------------------------ setup
    def load(self, answers: dict[str, Any]) -> None:
        self.reset()
        self.trace.clear()
        self.agenda_log.clear()
        facts: list[Any] = []
        for cand in self.module.candidates:
            facts.append(Candidate(id=cand.id))
            facts.extend(Prop(cand=cand.id, key=key, value=_hashable(value)) for key, value in cand.props.items())
        facts.extend(Answer(q=q.id, v=answers[q.id]) for q in self.module.questions if q.id in answers)
        # One batch: Experta updates the match network once instead of once per fact (much faster).
        self.declare(*facts)

    # ------------------------------------------------------------- inference
    def run(self, steps: float = float("inf")) -> None:  # noqa: C901 (mirrors Experta)
        """Experta's run loop, instrumented to snapshot the conflict set."""
        self.running = True
        cycle = 0
        while steps > 0 and self.running:
            added, removed = self.get_activations()
            self.strategy.update_agenda(self.agenda, added, removed)
            snapshot = list(reversed(self.agenda.activations))  # next-to-fire first
            activation = self.agenda.get_next()
            if activation is None:
                break
            steps -= 1
            cycle += 1
            meta: RuleMeta = activation.rule.meta
            self._log_agenda(cycle, snapshot)
            entry = {
                "cycle": cycle,
                "rule": meta.id,
                "type": meta.type,
                "salience": meta.salience,
                "matched": sorted(
                    d for d in (describe_fact(f) for f in activation.facts) if d
                ),
                "asserted": [],
            }
            self.trace.append(entry)
            self._firing = self._make_firing(meta, activation.facts, entry)
            activation.rule(
                self,
                **{k: v for k, v in activation.context.items() if not k.startswith("__")},
            )
            self._firing = None
        self.running = False

    def _log_agenda(self, cycle: int, snapshot: list[Any]) -> None:
        members: list[dict[str, Any]] = []
        for act in snapshot:
            meta: RuleMeta = act.rule.meta
            if members and members[-1]["rule"] == meta.id:
                members[-1]["count"] += 1
            else:
                members.append({"rule": meta.id, "type": meta.type, "salience": meta.salience, "count": 1})
        self.agenda_log.append(
            {
                "cycle": cycle,
                "size": len(snapshot),
                "selected": members[0]["rule"] if members else None,
                "members": members,
            }
        )

    @staticmethod
    def _make_firing(meta: RuleMeta, facts: Iterable[Any], entry: dict[str, Any]) -> _Firing:
        evidence: set[str] = set()
        context: set[str] = set()
        premise = 1.0
        for fact in facts:
            if isinstance(fact, Answer):
                (context if fact["q"] in meta.gates else evidence).add(fact["q"])
            elif isinstance(fact, Derived):
                evidence |= set(fact["evidence"])
                premise = min(premise, float(fact["cf"]))
        return _Firing(meta, frozenset(facts), entry, frozenset(evidence), frozenset(context), premise)

    # --------------------------------------------------------------- helpers
    def _cur(self) -> _Firing:
        if self._firing is None:  # pragma: no cover - programming error
            raise RuntimeError("assertion helpers may only be called from a firing rule")
        return self._firing

    def _text(self, template: str | None, cand: str | None = None, **fmt: Any) -> str:
        values = _SafeDict(fmt)
        if cand is not None:
            values.setdefault("name", self.module.candidate(cand).name)
        return (template or self._cur().meta.explanation).format_map(values)

    def _assert(self, fact: Any) -> None:
        self.declare(fact)
        described = describe_fact(fact)
        if described:
            self._cur().entry["asserted"].append(described)

    def answer(self, q: str) -> Any:
        """Value of an answer in working memory, or None if absent."""
        for fact in self.facts.values():
            if isinstance(fact, Answer) and fact["q"] == q:
                return fact["v"]
        return None

    def derive(self, name: str, value: Any, cf: float | None = None, extra_evidence: Iterable[str] = ()) -> None:
        certainty = self._cur().premise_cf if cf is None else min(cf, self._cur().premise_cf)
        self._assert(
            Derived(
                name=name,
                value=_hashable(value),
                cf=round(certainty, 4),
                evidence=self._cur().evidence | frozenset(extra_evidence),
                rule=self._cur().meta.id,
            )
        )

    def exclude(self, cand: str, reason: str | None = None, scope: bool = False, **fmt: Any) -> None:
        self._assert(
            Excluded(
                cand=cand,
                rule=self._cur().meta.id,
                reason=self._text(reason, cand, **fmt),
                evidence=self._cur().provenance,
                scope=scope,
            )
        )

    def condition(self, cand: str, question: str, reason: str | None = None, **fmt: Any) -> None:
        self._assert(
            Conditional(
                cand=cand,
                rule=self._cur().meta.id,
                reason=self._text(reason, cand, **fmt),
                question=question,
                evidence=self._cur().provenance | {question},
            )
        )

    def support(self, cand: str, reason: str | None = None, factor: float = 1.0, **fmt: Any) -> None:
        meta = self._cur().meta
        assert meta.weight is not None and meta.dim is not None
        cf = round(meta.weight * self._cur().premise_cf * factor, 4)
        if cf == 0:
            return
        self._assert(
            Support(
                cand=cand,
                rule=meta.id,
                cf=cf,
                dim=meta.dim,
                reason=self._text(reason, cand, **fmt),
                evidence=self._cur().evidence,
                context=self._cur().context,
            )
        )

    def ask(self, *questions: str, reason: str | None = None) -> None:
        for q in questions:
            self._assert(Ask(q=q, rule=self._cur().meta.id, reason=self._text(reason)))

    def conflict(self, relax: Iterable[str], reason: str | None = None, **fmt: Any) -> None:
        self._assert(
            Conflict(
                rule=self._cur().meta.id,
                reason=self._text(reason, **fmt),
                relax=tuple(relax),
                evidence=self._cur().provenance,
            )
        )

    def unsupported(
        self, steps: Iterable[str], reason: str | None = None, advice: tuple[str, str, str, float] | None = None, **fmt: Any
    ) -> None:
        """Outside the detailed knowledge base. `advice` names the method an expert would point to: (name, why, also, confidence)."""
        self._assert(
            Unsupported(
                rule=self._cur().meta.id,
                reason=self._text(reason, **fmt),
                steps=tuple(steps),
                advice=advice or ("", "", "", 0.0),
                evidence=self._cur().provenance,
            )
        )

    def note(self, cand: str | None = None, text: str | None = None, **fmt: Any) -> None:
        self._assert(Note(cand=cand, rule=self._cur().meta.id, text=self._text(text, cand, **fmt)))

    def pipeline(self, cand: str, order: int, step: str) -> None:
        self._assert(Pipeline(cand=cand, rule=self._cur().meta.id, order=order, step=step))


def _hashable(value: Any) -> Any:
    if isinstance(value, list):
        return tuple(_hashable(v) for v in value)
    if isinstance(value, dict):
        return tuple(sorted((k, _hashable(v)) for k, v in value.items()))
    return value

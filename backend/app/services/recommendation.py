"""Recommendation service: runs the Experta engine for a set of answers.

Every evaluation rebuilds working memory from the submitted answers, so a
changed answer can never leave behind a conclusion derived from the old one.

Question selection policy
-------------------------
Questions are asked only when a question rule (type ``question``) asserts an
``Ask`` fact. Answers to questions that no rule currently asks for are ignored
(and reported), because the rule that justified them no longer applies. As
answers can switch question rules on or off, evaluation iterates to a fixed
point: run -> keep answers to asked questions -> run again until stable.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.engine.base import UNKNOWN
from app.engine.facts import Ask, Conditional, Conflict, Excluded, Unsupported
from app.knowledge.modules import ModuleBinding, get_binding

from .results import assemble, facts_of, summary_of
from .validation import denormalise, display_value, normalise_answers

#: Upper bound on counterfactual re-runs for "what would change".
MAX_COUNTERFACTUAL_RUNS = 40


@dataclass
class _Run:
    engine: Any
    answers: dict[str, Any]
    asked: list[Any]
    pending: list[str]
    ignored: list[str]

    @property
    def unsupported(self) -> bool:
        return bool(facts_of(self.engine, Unsupported))

    @property
    def complete(self) -> bool:
        return not self.pending or self.unsupported


def _engine_run(binding: ModuleBinding, answers: dict[str, Any]) -> Any:
    engine = binding.engine_cls(binding.module)
    engine.load(answers)
    engine.run()
    return engine


def assumed_answers(binding: ModuleBinding) -> dict[str, Any]:
    """Answers the system assumes for questions it does not ask by default."""
    raw = {q.id: q.assume for q in binding.module.questions if q.assume is not None}
    return normalise_answers(binding.module, raw)


def _settle(binding: ModuleBinding, answers: dict[str, Any]) -> _Run:
    defaults = assumed_answers(binding)
    active = dict(answers)
    engine = _engine_run(binding, {**defaults, **active})
    for _ in range(len(binding.module.questions) + 2):
        asked_ids = {f["q"] for f in facts_of(engine, Ask)}
        # An answer to an assumed question is always honoured, even when it is not asked.
        kept = {q: v for q, v in answers.items() if q in asked_ids or q in defaults}
        if kept == active:
            break
        active = kept
        engine = _engine_run(binding, {**defaults, **active})
    asks: dict[str, Any] = {}
    for fact in sorted(facts_of(engine, Ask), key=lambda f: f["rule"]):
        asks.setdefault(fact["q"], fact)
    ordered = [asks[q.id] for q in binding.module.questions if q.id in asks]
    pending = [f["q"] for f in ordered if f["q"] not in active]
    ignored = sorted(set(answers) - set(active))
    return _Run(engine, active, ordered, pending, ignored)


def _question_json(binding: ModuleBinding, ask: Any, answers: dict[str, Any]) -> dict[str, Any]:
    q = binding.module.question(ask["q"])
    return {
        "id": q.id,
        "step": q.step,
        "prompt": q.prompt,
        "help": q.help,
        "type": q.type,
        "options": [
            {"id": o.id, "label": o.label, "description": o.description, "exclusive": o.exclusive}
            for o in q.options
        ],
        "allow_unknown": q.allow_unknown,
        "unknown_label": q.unknown_label,
        "min": q.min,
        "max": q.max,
        "integer": q.integer,
        "unit": q.unit,
        "presets": list(q.presets),
        "why": ask["reason"],
        "asked_by": ask["rule"],
        "answer": denormalise(q, answers[q.id]) if q.id in answers else None,
    }


def evaluate(category: str, raw_answers: dict[str, Any], *, explain_changes: bool = True) -> dict[str, Any]:
    binding = get_binding(category)
    answers = normalise_answers(binding.module, raw_answers)
    run = _settle(binding, answers)
    module = binding.module

    response: dict[str, Any] = {
        "category": category,
        "complete": run.complete,
        "steps": [{"id": s.id, "title": s.title, "description": s.description} for s in module.steps],
        "questions": [_question_json(binding, a, run.answers) for a in run.asked],
        "pending": run.pending,
        "ignored_answers": run.ignored,
        "result": None,
    }
    if not run.complete:
        return response

    result = assemble(run.engine, module)
    result["assumptions"] = [
        {"question": q.id, "prompt": q.prompt, "step": q.step}
        for q in module.questions
        if run.answers.get(q.id) == UNKNOWN
    ]
    result["answers"] = [
        {"question": q.id, "prompt": q.prompt, "step": q.step, "display": display_value(q, run.answers[q.id])}
        for q in module.questions
        if q.id in run.answers
    ]
    result["assumed"] = [
        {"question": q.id, "note": q.assume_note}
        for q in module.questions
        if q.assume is not None and q.id not in run.answers
    ]
    result["trace"] = run.engine.trace
    result["agenda"] = run.engine.agenda_log
    result["what_would_change"] = _what_would_change(binding, run, result) if explain_changes else []
    response["result"] = result
    return response


# ---------------------------------------------------------- counterfactuals
def _questions_to_probe(binding: ModuleBinding, run: _Run) -> list[str]:
    """Questions whose answer could plausibly change the outcome.

    These are taken from the reasoning itself: unknown answers that left a
    candidate conditional, answers that caused exclusions, and requirements
    named in conflicts. Only single-choice questions are probed.
    """
    engine = run.engine
    probe: list[str] = []
    for f in facts_of(engine, Conditional):
        probe.append(f["question"])
    for f in facts_of(engine, Excluded):
        if not f["scope"]:
            probe.extend(f["evidence"])
    for f in facts_of(engine, Conflict):
        probe.extend(f["relax"])
    seen: set[str] = set()
    ordered: list[str] = []
    for q in binding.module.questions:
        if q.id in probe and q.id not in seen and q.type == "single" and q.probe:
            seen.add(q.id)
            ordered.append(q.id)
    return ordered


def _describe_change(binding: ModuleBinding, before: dict[str, Any], after: dict[str, Any]) -> str | None:
    module = binding.module

    def names(ids: tuple[str, ...]) -> str:
        return ", ".join(module.candidate(i).name for i in ids) or "none"

    if after["status"] == "pending":
        return None
    if before["status"] != after["status"] or before["primary"] != after["primary"]:
        outcome = {
            "recommendation": f"the recommendation would become {names(after['primary'])}",
            "only_option": f"{names(after['primary'])} would be the only, weakly supported, option",
            "tie": f"{names(after['primary'])} would be equally plausible leaders",
            "conditional_only": "only conditional candidates would remain",
            "no_candidate": "no candidate would satisfy every requirement",
            "conflict": "your requirements would conflict",
            "unsupported": "the request would fall outside the supported scope",
            "insufficient_evidence": f"compatible candidates ({names(after['compatible'])}) would not be distinguishable",
        }[after["status"]]
        return outcome
    gained = [c for c in after["compatible"] if c not in before["compatible"]]
    lost = [c for c in before["compatible"] if c not in after["compatible"]]
    parts = []
    if gained:
        parts.append(f"{names(tuple(gained))} would become compatible")
    if lost:
        parts.append(f"{names(tuple(lost))} would no longer be compatible")
    return " and ".join(parts) or None


def _what_would_change(binding: ModuleBinding, run: _Run, result: dict[str, Any]) -> list[dict[str, Any]]:
    before = summary_of(result)
    changes: list[dict[str, Any]] = []
    runs = 0
    for qid in _questions_to_probe(binding, run):
        q = binding.module.question(qid)
        for option in q.options:
            if option.id == run.answers.get(qid) or runs >= MAX_COUNTERFACTUAL_RUNS:
                continue
            runs += 1
            trial = dict(run.answers)
            trial[qid] = option.id
            trial_run = _settle(binding, trial)
            if not trial_run.complete:
                after = {"status": "pending"}
                new_questions = [binding.module.question(p).prompt for p in trial_run.pending]
                changes.append(
                    {
                        "question": qid,
                        "prompt": q.prompt,
                        "current": display_value(q, run.answers[qid]) if qid in run.answers else None,
                        "alternative": option.label,
                        "effect": "this would raise a follow-up question: " + "; ".join(new_questions),
                    }
                )
                continue
            after = summary_of(assemble(trial_run.engine, binding.module))
            effect = _describe_change(binding, before, after)
            if effect:
                changes.append(
                    {
                        "question": qid,
                        "prompt": q.prompt,
                        "current": display_value(q, run.answers[qid]) if qid in run.answers else None,
                        "alternative": option.label,
                        "effect": effect,
                    }
                )
    return changes

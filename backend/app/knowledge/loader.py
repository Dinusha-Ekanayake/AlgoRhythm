"""Loads version-controlled knowledge files into immutable structures.

Each module directory contains:

* ``module.json``     - title, consultation steps, comparison columns,
                        documented heuristic thresholds;
* ``questions.json``  - question definitions (types, options, help text);
* ``algorithms.json`` - candidate algorithms with machine-readable ``props``
                        (used by rules) and documented display knowledge.

Rules live beside them in ``rules.py`` as an Experta engine subclass.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

KNOWLEDGE_DIR = Path(__file__).resolve().parent

QUESTION_TYPES = ("single", "multi", "count", "range")


@dataclass(frozen=True)
class Option:
    id: str
    label: str
    description: str = ""
    exclusive: bool = False


@dataclass(frozen=True)
class Question:
    id: str
    step: str
    prompt: str
    type: str
    help: str = ""
    options: tuple[Option, ...] = ()
    allow_unknown: bool = True
    unknown_label: str = "Not sure"
    min: float | None = None
    max: float | None = None
    unit: str = ""
    presets: tuple[dict[str, Any], ...] = ()
    integer: bool = False
    probe: bool = True
    # When set, the question is not asked by default: this answer is assumed instead (and stated in the result).
    assume: Any = None
    assume_note: str = ""

    def option_ids(self) -> set[str]:
        return {o.id for o in self.options}


@dataclass(frozen=True)
class CandidateInfo:
    id: str
    name: str
    family: str
    variant: str
    summary: str
    props: dict[str, Any]
    complexity: tuple[dict[str, str], ...]
    memory: str
    advantages: tuple[str, ...]
    limitations: tuple[str, ...]
    tradeoff: str
    sources: tuple[str, ...]
    comparison: dict[str, str]
    # Brief complexity: best/average/worst/space, or training/prediction/space for models.
    complexity_summary: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Step:
    id: str
    title: str
    description: str = ""


@dataclass(frozen=True)
class KnowledgeModule:
    id: str
    title: str
    description: str
    steps: tuple[Step, ...]
    questions: tuple[Question, ...]
    candidates: tuple[CandidateInfo, ...]
    comparison_columns: tuple[dict[str, str], ...]
    heuristics: dict[str, Any] = field(default_factory=dict)
    scope_note: str = ""

    def question(self, qid: str) -> Question:
        for q in self.questions:
            if q.id == qid:
                return q
        raise KeyError(qid)

    def candidate(self, cid: str) -> CandidateInfo:
        for c in self.candidates:
            if c.id == cid:
                return c
        raise KeyError(cid)

    def h(self, key: str) -> Any:
        """Value of a documented heuristic threshold."""
        return self.heuristics[key]["value"]


def _read(path: Path) -> Any:
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def _question(raw: dict[str, Any]) -> Question:
    if raw["type"] not in QUESTION_TYPES:
        raise ValueError(f"question {raw['id']}: unknown type {raw['type']}")
    return Question(
        id=raw["id"],
        step=raw["step"],
        prompt=raw["prompt"],
        type=raw["type"],
        help=raw.get("help", ""),
        options=tuple(Option(**o) for o in raw.get("options", [])),
        allow_unknown=raw.get("allow_unknown", True),
        unknown_label=raw.get("unknown_label", "Not sure"),
        min=raw.get("min"),
        max=raw.get("max"),
        unit=raw.get("unit", ""),
        presets=tuple(raw.get("presets", [])),
        integer=raw.get("integer", False),
        probe=raw.get("probe", True),
        assume=raw.get("assume"),
        assume_note=raw.get("assume_note", ""),
    )


def _candidate(raw: dict[str, Any]) -> CandidateInfo:
    return CandidateInfo(
        id=raw["id"],
        name=raw["name"],
        family=raw["family"],
        variant=raw["variant"],
        summary=raw["summary"],
        props=dict(raw["props"]),
        complexity=tuple(raw.get("complexity", [])),
        memory=raw.get("memory", ""),
        advantages=tuple(raw.get("advantages", [])),
        limitations=tuple(raw.get("limitations", [])),
        tradeoff=raw.get("tradeoff", ""),
        sources=tuple(raw.get("sources", [])),
        comparison=dict(raw.get("comparison", {})),
        complexity_summary=dict(raw.get("complexity_summary", {})),
    )


@lru_cache(maxsize=None)
def load_module(module_id: str) -> KnowledgeModule:
    base = KNOWLEDGE_DIR / module_id
    meta = _read(base / "module.json")
    module = KnowledgeModule(
        id=module_id,
        title=meta["title"],
        description=meta["description"],
        steps=tuple(Step(**s) for s in meta["steps"]),
        questions=tuple(_question(q) for q in _read(base / "questions.json")),
        candidates=tuple(_candidate(c) for c in _read(base / "algorithms.json")),
        comparison_columns=tuple(meta["comparison_columns"]),
        heuristics=meta.get("heuristics", {}),
        scope_note=meta.get("scope_note", ""),
    )
    _check(module)
    return module


def _check(module: KnowledgeModule) -> None:
    step_ids = {s.id for s in module.steps}
    seen: set[str] = set()
    for q in module.questions:
        if q.step not in step_ids:
            raise ValueError(f"{module.id}: question {q.id} uses unknown step {q.step}")
        if q.id in seen:
            raise ValueError(f"{module.id}: duplicate question {q.id}")
        if q.assume is not None and q.type == "single" and q.assume not in q.option_ids():
            raise ValueError(f"{module.id}: question {q.id} assumes unknown option {q.assume}")
        if q.assume is not None and not q.assume_note:
            raise ValueError(f"{module.id}: question {q.id} has an assumption without an assume_note")
        seen.add(q.id)
    known = set(load_sources())
    for c in module.candidates:
        missing = set(c.sources) - known
        if missing:
            raise ValueError(f"{module.id}: {c.id} cites unknown sources {sorted(missing)}")


@lru_cache(maxsize=None)
def load_sources() -> dict[str, dict[str, Any]]:
    return {s["id"]: s for s in _read(KNOWLEDGE_DIR / "common" / "sources.json")}


@lru_cache(maxsize=None)
def load_scenarios() -> tuple[dict[str, Any], ...]:
    return tuple(_read(KNOWLEDGE_DIR / "common" / "scenarios.json"))

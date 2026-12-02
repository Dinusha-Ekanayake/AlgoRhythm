"""User-editable knowledge: rules added through the knowledge-base editor, and switched-off rules.

Built-in rules are Python code. Rules added by a user are stored as data (one JSON file
per module) and turned into real Experta rules when the engine class is built, so they
fire, appear in explanations and count towards confidence like built-in rules.

A user rule reads: IF every condition holds THEN apply the action to the chosen algorithms.

* conditions: an answer to a single-choice question ("is"), an option of a multiple-choice
  question ("includes"), or a number compared with a threshold ("at least" / "at most").
* actions: "support" (recommend more), "penalise" (recommend less), "exclude" (rule out),
  "note" (add advice).

Switching a built-in rule off hides it from the engine. Only rules that judge algorithms
can be switched off; question and validation rules always stay on so sessions work.
"""

from __future__ import annotations

import json
import logging
import os
import shutil
import re
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.engine.base import UNKNOWN, RecommendationEngine
from app.engine.compat import MATCH, P, Rule
from app.engine.facts import Answer, Candidate
from app.engine.registry import RuleMeta, rule

from .loader import KnowledgeModule

ACTIONS = ("support", "penalise", "exclude", "note")
OPERATORS = ("is", "includes", "at_least", "at_most")
SWITCHABLE_TYPES = ("exclusion", "condition", "suitability", "explanation")
USER_SOURCE = "USER-RULE"
MAX_RULES_PER_MODULE = 200
MAX_TEXT = 300

_LOCK = threading.Lock()
logger = logging.getLogger(__name__)


class UserRuleError(ValueError):
    """A user rule or switch request is invalid; the message is safe to show."""


def storage_dir() -> Path:
    default = Path(__file__).resolve().parents[2] / "data" / "user_rules"
    return Path(os.environ.get("ALGORHYTHM_USER_RULES_DIR", default))


def _path(module_id: str) -> Path:
    return storage_dir() / f"{module_id}.json"


def read_store(module_id: str) -> dict[str, Any]:
    path = _path(module_id)
    if not path.is_file():
        return {"rules": [], "disabled": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        rules, disabled = data.get("rules", []), data.get("disabled", [])
        if not isinstance(rules, list) or not isinstance(disabled, list):
            raise ValueError("rules and disabled must be lists")
    except (OSError, ValueError, AttributeError) as exc:
        # A damaged file must not take the module down: run with the built-in rules only.
        logger.error("Ignoring unreadable knowledge-base edits in %s: %s", path, exc)
        return {"rules": [], "disabled": []}
    return {"rules": [r for r in rules if isinstance(r, dict)], "disabled": [d for d in disabled if isinstance(d, str)]}


def _write_store(module_id: str, data: dict[str, Any]) -> None:
    path = _path(module_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file():
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            # Keep a copy of a damaged file before it is replaced, so nothing is lost silently.
            shutil.copyfile(path, path.with_suffix(".damaged.json"))
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def store_version(module_id: str) -> float:
    path = _path(module_id)
    return path.stat().st_mtime if path.is_file() else 0.0


# ------------------------------------------------------------------ validation
def _clean_text(value: Any, field: str, required: bool = True) -> str:
    text = str(value or "").strip()
    if required and not text:
        raise UserRuleError(f"{field} is required.")
    if len(text) > MAX_TEXT:
        raise UserRuleError(f"{field} must be at most {MAX_TEXT} characters.")
    return text


def validate_rule(module: KnowledgeModule, raw: dict[str, Any]) -> dict[str, Any]:
    """Check a user rule against the module and return its normalised form."""
    action = raw.get("action")
    if action not in ACTIONS:
        raise UserRuleError(f"Action must be one of: {', '.join(ACTIONS)}.")

    conditions = raw.get("conditions") or []
    if not isinstance(conditions, list) or not 1 <= len(conditions) <= 6:
        raise UserRuleError("Give between 1 and 6 conditions.")
    clean_conditions = []
    for c in conditions:
        try:
            q = module.question(str(c.get("question")))
        except KeyError as exc:
            raise UserRuleError(f"Unknown question: {c.get('question')}.") from exc
        op = c.get("operator", "is")
        if op not in OPERATORS:
            raise UserRuleError(f"Unknown comparison: {op}.")
        value = c.get("value")
        if q.type == "single" and op == "is":
            if value not in q.option_ids() and not (value == UNKNOWN and q.allow_unknown):
                raise UserRuleError(f"'{value}' is not an answer to: {q.prompt}")
        elif q.type == "multi" and op == "includes":
            if value not in q.option_ids():
                raise UserRuleError(f"'{value}' is not an option of: {q.prompt}")
        elif q.type == "count" and op in ("at_least", "at_most"):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value or abs(value) > 1e15:
                raise UserRuleError(f"Give a number for: {q.prompt}")
        else:
            raise UserRuleError(f"'{op}' cannot be used with: {q.prompt}")
        clean_conditions.append({"question": q.id, "operator": op, "value": value})

    candidates = raw.get("candidates") or []
    known = {c.id for c in module.candidates}
    if action != "note" and not candidates:
        raise UserRuleError("Choose at least one algorithm.")
    if not set(candidates) <= known:
        raise UserRuleError(f"Unknown algorithms: {', '.join(sorted(set(candidates) - known))}.")

    strength = raw.get("strength", 0.5)
    if action in ("support", "penalise"):
        if isinstance(strength, bool) or not isinstance(strength, (int, float)) or not 0.05 <= strength <= 1.0:
            raise UserRuleError("Strength must be between 0.05 and 1.")
    return {
        "action": action,
        "conditions": clean_conditions,
        "candidates": sorted(set(candidates), key=[c.id for c in module.candidates].index),
        "strength": round(float(strength), 2) if action in ("support", "penalise") else None,
        "explanation": _clean_text(raw.get("explanation"), "Explanation"),
        "title": _clean_text(raw.get("title"), "Title", required=False),
    }


def add_rule(module: KnowledgeModule, raw: dict[str, Any]) -> dict[str, Any]:
    clean = validate_rule(module, raw)
    with _LOCK:
        data = read_store(module.id)
        if len(data["rules"]) >= MAX_RULES_PER_MODULE:
            raise UserRuleError(f"A module can hold at most {MAX_RULES_PER_MODULE} added rules.")
        prefix = f"USER-{module.id[:4].upper()}-"
        numbers = [int(r["id"].rsplit("-", 1)[1]) for r in data["rules"] if re.fullmatch(rf"{prefix}\d+", r["id"])]
        clean["id"] = f"{prefix}{(max(numbers) + 1) if numbers else 1:03d}"
        data["rules"].append(clean)
        _write_store(module.id, data)
    return clean


def delete_rule(module: KnowledgeModule, rule_id: str) -> None:
    with _LOCK:
        data = read_store(module.id)
        remaining = [r for r in data["rules"] if r["id"] != rule_id]
        if len(remaining) == len(data["rules"]):
            raise KeyError(rule_id)
        data["rules"] = remaining
        _write_store(module.id, data)


def set_enabled(module: KnowledgeModule, base_cls: type[RecommendationEngine], rule_id: str, enabled: bool) -> None:
    metas = {m.id: m for m in _builtin_metas(base_cls)}
    if rule_id not in metas:
        raise KeyError(rule_id)
    if metas[rule_id].type not in SWITCHABLE_TYPES:
        raise UserRuleError("Question and validation rules keep the session working and cannot be switched off.")
    with _LOCK:
        data = read_store(module.id)
        disabled = set(data["disabled"])
        (disabled.discard if enabled else disabled.add)(rule_id)
        data["disabled"] = sorted(disabled)
        _write_store(module.id, data)


# ------------------------------------------------------------------ engine construction
@dataclass(frozen=True)
class _Built:
    version: float
    cls: type[RecommendationEngine]


_CACHE: dict[str, _Built] = {}


def _builtin_metas(base_cls: type) -> list[RuleMeta]:
    from app.engine.registry import rules_of

    return rules_of(base_cls)


def _pattern(module: KnowledgeModule, cond: dict[str, Any]) -> Any:
    q, op, value = cond["question"], cond["operator"], cond["value"]
    if op == "is":
        return Answer(q=q, v=value)
    if op == "includes":
        return Answer(q=q, v=P(lambda v, x=value: isinstance(v, (list, tuple)) and x in v))
    if op == "at_least":
        return Answer(q=q, v=P(lambda v, x=value: isinstance(v, (int, float)) and not isinstance(v, bool) and v >= x))
    return Answer(q=q, v=P(lambda v, x=value: isinstance(v, (int, float)) and not isinstance(v, bool) and v <= x))


def describe_conditions(module: KnowledgeModule, conditions: list[dict[str, Any]]) -> str:
    parts = []
    for c in conditions:
        q = module.question(c["question"])
        if c["operator"] in ("is", "includes"):
            label = q.unknown_label if c["value"] == UNKNOWN else next(
                (o.label for o in q.options if o.id == c["value"]), str(c["value"]))
            parts.append(f'"{q.prompt}" {"is" if c["operator"] == "is" else "includes"} "{label}"')
        else:
            word = "at least" if c["operator"] == "at_least" else "at most"
            parts.append(f'"{q.prompt}" is {word} {c["value"]:,}')
    return " AND ".join(parts)


def _user_rule(module: KnowledgeModule, spec: dict[str, Any]) -> Rule:
    patterns = [_pattern(module, c) for c in spec["conditions"]]
    targets = tuple(spec["candidates"])
    names = ", ".join(module.candidate(c).name for c in targets) or "the session"
    action = spec["action"]
    rule_type = {"support": "suitability", "penalise": "suitability", "exclude": "exclusion", "note": "explanation"}[action]
    conclusion = {
        "support": f"Recommend {names} more.",
        "penalise": f"Recommend {names} less.",
        "exclude": f"Rule out {names}.",
        "note": f"Add advice for {names}.",
    }[action]
    weight = None
    if action in ("support", "penalise"):
        weight = spec["strength"] if action == "support" else -spec["strength"]
    if targets:
        patterns.append(Candidate(id=MATCH.c & P(lambda c, t=targets: c in t)))

        def fire(self: RecommendationEngine, c: str) -> None:
            if action == "exclude":
                self.exclude(c)
            elif action == "note":
                self.note(c)
            else:
                self.support(c)
    else:

        def fire(self: RecommendationEngine) -> None:  # type: ignore[misc]
            self.note()

    return rule(
        spec["id"], rule_type, *patterns,
        conditions=describe_conditions(module, spec["conditions"]),
        conclusion=conclusion,
        # Braces would be read as placeholders; user text is shown literally.
        explanation=spec["explanation"].replace("{", "{{").replace("}", "}}"),
        sources=(USER_SOURCE,),
        status="user_defined",
        weight=weight,
        dim=f"user:{spec['id']}" if weight is not None else None,
    )(fire)


def usable_rules(module: KnowledgeModule, specs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Saved rules that still fit the module; outdated ones (unknown question, answer or algorithm) are skipped."""
    usable = []
    for spec in specs:
        rule_id = str(spec.get("id", ""))
        if not re.fullmatch(r"USER-[A-Z]{1,4}-\d{3,}", rule_id):
            logger.warning("Skipping saved rule with an invalid id: %r", rule_id)
            continue
        try:
            usable.append({**validate_rule(module, spec), "id": rule_id})
        except UserRuleError as exc:
            logger.warning("Skipping outdated saved rule %s: %s", rule_id, exc)
    return usable


def configured_engine(module: KnowledgeModule, base_cls: type[RecommendationEngine]) -> type[RecommendationEngine]:
    """The engine class for a module with the user's rules added and switched-off rules hidden."""
    version = store_version(module.id)
    cached = _CACHE.get(module.id)
    if cached and cached.version == version:
        return cached.cls
    data = read_store(module.id)
    attrs: dict[str, Any] = {}
    disabled = set(data["disabled"])
    for name, value in vars(base_cls).items():
        meta = getattr(value, "meta", None)
        if isinstance(value, Rule) and isinstance(meta, RuleMeta) and meta.id in disabled:
            attrs[name] = None
    for spec in usable_rules(module, data["rules"]):
        attrs[f"user_{spec['id'].replace('-', '_').lower()}"] = _user_rule(module, spec)
    cls = type(f"{base_cls.__name__}Configured", (base_cls,), attrs)
    _CACHE[module.id] = _Built(version, cls)
    return cls

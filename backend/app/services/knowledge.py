"""Read-only views of the knowledge base for the knowledge explorer."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from app.engine.registry import RULE_TYPES, SALIENCE, rules_of
from app.knowledge.loader import load_scenarios, load_sources
from app.knowledge.modules import CATEGORY_IDS, get_binding


def categories() -> list[dict[str, Any]]:
    out = []
    for cid in CATEGORY_IDS:
        module = get_binding(cid).module
        out.append({"id": cid, "title": module.title, "description": module.description, "scope_note": module.scope_note})
    return out


def module_knowledge(category: str) -> dict[str, Any]:
    binding = get_binding(category)
    module = binding.module
    rules = [m.as_dict() for m in rules_of(binding.engine_cls)]
    return {
        "id": category,
        "title": module.title,
        "description": module.description,
        "scope_note": module.scope_note,
        "algorithms": [
            {
                "id": c.id,
                "name": c.name,
                "family": c.family,
                "variant": c.variant,
                "summary": c.summary,
                "properties": c.props,
                "complexity": list(c.complexity),
                "memory": c.memory,
                "advantages": list(c.advantages),
                "limitations": list(c.limitations),
                "tradeoff": c.tradeoff,
                "sources": list(c.sources),
            }
            for c in module.candidates
        ],
        "questions": [
            {"id": q.id, "step": q.step, "prompt": q.prompt, "type": q.type, "help": q.help,
             "options": [asdict(o) for o in q.options], "allow_unknown": q.allow_unknown}
            for q in module.questions
        ],
        "heuristics": [{"id": k, **v} for k, v in module.heuristics.items()],
        "rules": rules,
        "rule_counts": {t: sum(1 for r in rules if r["type"] == t) for t in RULE_TYPES},
    }


def knowledge_overview() -> dict[str, Any]:
    return {
        "salience": SALIENCE,
        "rule_types": list(RULE_TYPES),
        "modules": [module_knowledge(cid) for cid in CATEGORY_IDS],
        "sources": list(load_sources().values()),
    }


def scenarios() -> list[dict[str, Any]]:
    return [dict(s) for s in load_scenarios()]

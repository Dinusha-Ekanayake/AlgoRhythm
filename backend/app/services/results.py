"""Turns the final working memory of an engine run into a result.

Eligibility is decided first and only from Excluded / Conditional facts.
Certainty factors are computed afterwards and only rank candidates that are
already eligible, so no preference or CF can rescue an excluded candidate or
promote a conditional one.
"""

from __future__ import annotations

from typing import Any

from app.engine.base import RecommendationEngine
from app.engine.certainty import SupportItem, aggregate, cf_label
from app.engine.facts import (
    Conditional,
    Conflict,
    Derived,
    Excluded,
    Note,
    Pipeline,
    Support,
    Unsupported,
)
from app.knowledge.loader import CandidateInfo, KnowledgeModule

#: Candidates whose CF differs from the leader by less than this are ties.
TIE_EPSILON = 0.05
#: Below this CF the leader is not distinguished enough to be "recommended".
MIN_RECOMMEND_CF = 0.15


def facts_of(engine: RecommendationEngine, cls: type) -> list[Any]:
    return [f for f in engine.facts.values() if isinstance(f, cls)]


def _support_item(f: Any) -> SupportItem:
    return SupportItem(
        rule=f["rule"],
        cf=float(f["cf"]),
        dim=f["dim"],
        evidence=frozenset(f["evidence"]),
        reason=f["reason"],
        context=frozenset(f["context"]),
    )


def _support_json(s: SupportItem) -> dict[str, Any]:
    return {
        "rule": s.rule,
        "cf": s.cf,
        "dimension": s.dim,
        "reason": s.reason,
        "evidence": sorted(s.evidence),
        "context": sorted(s.context),
    }


def _candidate_result(engine: RecommendationEngine, cand: CandidateInfo) -> dict[str, Any]:
    exclusions = sorted(
        (f for f in facts_of(engine, Excluded) if f["cand"] == cand.id), key=lambda f: f["rule"]
    )
    conditions = sorted(
        (f for f in facts_of(engine, Conditional) if f["cand"] == cand.id), key=lambda f: (f["rule"], f["question"])
    )
    supports = [_support_item(f) for f in facts_of(engine, Support) if f["cand"] == cand.id]
    cf, clusters = aggregate(supports)
    hard = [f for f in exclusions if not f["scope"]]
    eligibility = "excluded" if exclusions else ("conditional" if conditions else "compatible")
    kept = [c.positive for c in clusters if c.positive] + [c.negative for c in clusters if c.negative]
    positives = sorted((s for s in kept if s.cf > 0), key=lambda s: -s.cf)
    negatives = sorted((s for s in kept if s.cf < 0), key=lambda s: s.cf)
    pipeline = sorted(
        (f for f in facts_of(engine, Pipeline) if f["cand"] == cand.id), key=lambda f: (f["order"], f["step"])
    )
    notes = sorted({f["text"] for f in facts_of(engine, Note) if f["cand"] == cand.id})
    return {
        "id": cand.id,
        "name": cand.name,
        "family": cand.family,
        "variant": cand.variant,
        "summary": cand.summary,
        "eligibility": eligibility,
        "out_of_scope": any(f["scope"] for f in exclusions),
        "cf": cf if eligibility != "excluded" else None,
        "cf_label": cf_label(cf) if eligibility != "excluded" else None,
        "reasons_for": [_support_json(s) for s in positives],
        "reasons_against": [_support_json(s) for s in negatives],
        "evidence_clusters": [
            {
                "dimensions": list(c.dims),
                "evidence": sorted(c.evidence),
                "cf": round(c.cf, 4),
                "kept": [_support_json(s) for s in (c.positive, c.negative) if s],
                "discarded": [_support_json(s) for s in c.discarded],
            }
            for c in clusters
        ],
        "exclusions": [
            {"rule": f["rule"], "reason": f["reason"], "evidence": sorted(f["evidence"])} for f in hard
        ],
        "conditions": [
            {"rule": f["rule"], "reason": f["reason"], "question": f["question"]} for f in conditions
        ],
        "pipeline": [{"rule": f["rule"], "step": f["step"]} for f in pipeline],
        "notes": notes,
        "complexity": list(cand.complexity),
        "memory": cand.memory,
        "advantages": list(cand.advantages),
        "limitations": list(cand.limitations),
        "tradeoff": cand.tradeoff,
        "comparison": cand.comparison,
        "complexity_summary": cand.complexity_summary,
        "sources": list(cand.sources),
    }


def _rank_key(order: dict[str, int]) -> Any:
    return lambda c: (-(c["cf"] or 0.0), order[c["id"]])


def _best(
    status: str,
    primary: list[str],
    compatible: list[dict[str, Any]],
    conditional: list[dict[str, Any]],
    excluded: list[dict[str, Any]],
) -> str | None:
    """The one option the result leads with, so every session ends in a clear answer.

    Ties and weak evidence still name the top-ranked option; 'it depends' names the best
    conditional option; 'nothing fits' names the option that breaks the fewest requirements.
    The status keeps saying how firm that answer is.
    """
    if status in ("unsupported", "conflict"):
        return None
    if primary:
        return primary[0]
    if compatible:
        return compatible[0]["id"]
    if conditional:
        return conditional[0]["id"]
    if excluded:
        return min(excluded, key=lambda c: (len(c["exclusions"]), -(c["cf"] or 0.0)))["id"]
    return None


def assemble(engine: RecommendationEngine, module: KnowledgeModule) -> dict[str, Any]:
    order = {c.id: i for i, c in enumerate(module.candidates)}
    all_candidates = [_candidate_result(engine, c) for c in module.candidates]
    in_scope = [c for c in all_candidates if not c["out_of_scope"]]
    compatible = sorted((c for c in in_scope if c["eligibility"] == "compatible"), key=_rank_key(order))
    conditional = sorted((c for c in in_scope if c["eligibility"] == "conditional"), key=_rank_key(order))
    excluded = [c for c in in_scope if c["eligibility"] == "excluded"]

    conflicts = [
        {"rule": f["rule"], "reason": f["reason"], "relax": list(f["relax"])}
        for f in sorted(facts_of(engine, Conflict), key=lambda f: f["rule"])
    ]
    unsupported = [
        {
            "rule": f["rule"],
            "reason": f["reason"],
            "next_steps": list(f["steps"]),
            "advice": dict(zip(("name", "why", "also", "confidence"), f["advice"])) if f["advice"][0] else None,
        }
        for f in sorted(facts_of(engine, Unsupported), key=lambda f: f["rule"])
    ]

    primary: list[str] = []
    if unsupported:
        status = "unsupported"
    elif conflicts:
        status = "conflict"
    elif not compatible:
        status = "conditional_only" if conditional else "no_candidate"
    elif len(compatible) == 1:
        # The only candidate meeting every requirement. If the evidence does not
        # support it, say so rather than calling it a recommendation.
        sole_cf = compatible[0]["cf"] or 0.0
        status = "recommendation" if sole_cf >= MIN_RECOMMEND_CF else "only_option"
        primary = [compatible[0]["id"]]
    else:
        top = compatible[0]["cf"] or 0.0
        leaders = [c for c in compatible if top - (c["cf"] or 0.0) < TIE_EPSILON]
        if top < MIN_RECOMMEND_CF:
            status = "insufficient_evidence"
        elif len(leaders) > 1:
            status = "tie"
            primary = [c["id"] for c in leaders]
        else:
            status = "recommendation"
            primary = [compatible[0]["id"]]

    return {
        "status": status,
        "primary": primary,
        "best": _best(status, primary, compatible, conditional, excluded),
        "sole_compatible": len(compatible) == 1,
        "compatible": compatible,
        "conditional": conditional,
        "excluded": excluded,
        "out_of_scope": [{"id": c["id"], "name": c["name"]} for c in all_candidates if c["out_of_scope"]],
        "conflicts": conflicts,
        "unsupported": unsupported,
        "general_notes": sorted({f["text"] for f in facts_of(engine, Note) if not f["cand"]}),
        "derived": sorted(
            (
                {
                    "name": f["name"],
                    "value": _jsonable(f["value"]),
                    "cf": f["cf"],
                    "evidence": sorted(f["evidence"]),
                    "rule": f["rule"],
                }
                for f in facts_of(engine, Derived)
            ),
            key=lambda d: (d["rule"], d["name"]),
        ),
        "comparison_columns": list(module.comparison_columns),
    }


def summary_of(result: dict[str, Any]) -> dict[str, Any]:
    """Compact signature used to detect whether a re-run changed anything."""
    return {
        "status": result["status"],
        "primary": tuple(result["primary"]),
        "compatible": tuple(c["id"] for c in result["compatible"]),
        "conditional": tuple(c["id"] for c in result["conditional"]),
    }


def _jsonable(value: Any) -> Any:
    if isinstance(value, tuple):
        return [_jsonable(v) for v in value]
    return value

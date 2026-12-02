"""HTTP routes. Thin: validation and reasoning live in the services."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException

from app.schemas.consultation import (
    CategoryId,
    CategoryOut,
    EvaluateRequest,
    EvaluateResponse,
    ScenarioOut,
)
from app.services import knowledge
from app.services.consultation import evaluate
from app.services.validation import AnswerValidationError

router = APIRouter(prefix="/api")


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/categories", response_model=list[CategoryOut])
def list_categories() -> list[dict[str, Any]]:
    return knowledge.categories()


@router.post("/consultations/evaluate", response_model=EvaluateResponse)
def evaluate_consultation(request: EvaluateRequest) -> dict[str, Any]:
    try:
        return evaluate(request.category, request.answers, explain_changes=request.explain_changes)
    except AnswerValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail=[{"question": i.question, "message": i.message} for i in exc.issues],
        ) from exc


@router.get("/knowledge")
def knowledge_overview() -> dict[str, Any]:
    return knowledge.knowledge_overview()


@router.get("/knowledge/{category}")
def module_knowledge(category: CategoryId) -> dict[str, Any]:
    return knowledge.module_knowledge(category)


@router.get("/scenarios", response_model=list[ScenarioOut])
def list_scenarios() -> list[dict[str, Any]]:
    return knowledge.scenarios()


@router.get("/scenarios/{scenario_id}", response_model=ScenarioOut)
def get_scenario(scenario_id: str) -> dict[str, Any]:
    for scenario in knowledge.scenarios():
        if scenario["id"] == scenario_id:
            return scenario
    raise HTTPException(status_code=404, detail="scenario not found")

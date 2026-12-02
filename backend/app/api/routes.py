"""HTTP routes. Thin: validation and reasoning live in the services."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.schemas.recommendation import (
    CategoryId,
    CategoryOut,
    EvaluateRequest,
    EvaluateResponse,
    ScenarioOut,
)
from app.knowledge import user_rules
from app.knowledge.modules import base_engine, get_binding
from app.services import knowledge
from app.services.recommendation import evaluate
from app.services.validation import AnswerValidationError

router = APIRouter(prefix="/api")


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/categories", response_model=list[CategoryOut])
def list_categories() -> list[dict[str, Any]]:
    return knowledge.categories()


@router.post("/recommendations/evaluate", response_model=EvaluateResponse)
def evaluate_recommendation(request: EvaluateRequest) -> dict[str, Any]:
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


# ------------------------------------------------------------------ knowledge-base editing
class ConditionIn(BaseModel):
    question: str = Field(max_length=64)
    operator: str = Field(default="is", max_length=16)
    value: str | float | int


class UserRuleIn(BaseModel):
    title: str = Field(default="", max_length=300)
    conditions: list[ConditionIn] = Field(min_length=1, max_length=6)
    action: str = Field(max_length=16)
    candidates: list[str] = Field(default_factory=list, max_length=40)
    strength: float = 0.5
    explanation: str = Field(max_length=300)


class EnabledIn(BaseModel):
    enabled: bool


@router.post("/knowledge/{category}/rules", status_code=201)
def add_user_rule(category: CategoryId, body: UserRuleIn) -> dict[str, Any]:
    try:
        return user_rules.add_rule(get_binding(category).module, body.model_dump())
    except user_rules.UserRuleError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.delete("/knowledge/{category}/rules/{rule_id}", status_code=204)
def delete_user_rule(category: CategoryId, rule_id: str) -> None:
    try:
        user_rules.delete_rule(get_binding(category).module, rule_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Only rules you added can be deleted.") from exc


@router.put("/knowledge/{category}/rules/{rule_id}/enabled")
def switch_rule(category: CategoryId, rule_id: str, body: EnabledIn) -> dict[str, Any]:
    try:
        user_rules.set_enabled(get_binding(category).module, base_engine(category), rule_id, body.enabled)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Unknown rule.") from exc
    except user_rules.UserRuleError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"id": rule_id, "enabled": body.enabled}

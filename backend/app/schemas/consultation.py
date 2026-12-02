"""Request and response schemas for the HTTP API."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

CategoryId = Literal["sorting", "searching", "machine_learning"]


class EvaluateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: CategoryId
    answers: dict[str, Any] = Field(default_factory=dict, max_length=64)
    explain_changes: bool = True


class AnswerIssueOut(BaseModel):
    question: str
    message: str


class QuestionOut(BaseModel):
    id: str
    step: str
    prompt: str
    help: str
    type: str
    options: list[dict[str, Any]]
    allow_unknown: bool
    unknown_label: str
    min: float | None
    max: float | None
    integer: bool
    unit: str
    presets: list[dict[str, Any]]
    why: str
    asked_by: str
    answer: Any = None


class StepOut(BaseModel):
    id: str
    title: str
    description: str


class EvaluateResponse(BaseModel):
    category: CategoryId
    complete: bool
    steps: list[StepOut]
    questions: list[QuestionOut]
    pending: list[str]
    ignored_answers: list[str]
    result: dict[str, Any] | None


class CategoryOut(BaseModel):
    id: CategoryId
    title: str
    description: str
    scope_note: str


class ScenarioOut(BaseModel):
    id: str
    category: CategoryId
    title: str
    context: str
    label: str
    answers: dict[str, Any]
    demonstrates: list[str]

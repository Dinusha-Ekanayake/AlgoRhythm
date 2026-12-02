from __future__ import annotations

from typing import Any, Callable

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.services.consultation import evaluate

SORT_BASE: dict[str, Any] = {
    "sort_size": 5000,
    "sort_fits_memory": "yes",
    "sort_structure": "array",
    "sort_key_type": "records",
    "sort_order": "random",
    "sort_stability": "unimportant",
    "sort_worst_case": "unimportant",
    "sort_memory": "flexible",
    "sort_preserve": "modify",
    "sort_priority": "none",
}

PATH_BASE: dict[str, Any] = {
    "search_objective": "shortest_path",
    "graph_size": 1000,
    "graph_density": "sparse",
    "graph_directed": "directed",
    "graph_memory": "flexible",
    "graph_weighted": "weighted",
    "graph_negative": "none",
    "graph_pairs": "single_source",
    "graph_optimal": "required",
}

COLL_BASE: dict[str, Any] = {
    "search_objective": "collection",
    "coll_size": 50000,
    "coll_sorted": "sorted",
    "coll_access": "random",
    "coll_queries": "repeated",
    "coll_match": "exact",
}

ML_BASE: dict[str, Any] = {
    "ml_task": "classification",
    "ml_modality": "tabular",
    "ml_labels": "available",
    "ml_rows": 20000,
    "ml_features": 30,
    "ml_imbalance": "balanced",
    "ml_feature_types": "numerical",
    "ml_missing": "none",
    "ml_sparse": "dense",
    "ml_preprocessing": ["scale"],
    "ml_interpret": "flexible",
    "ml_budget": "moderate",
    "ml_compute": "cpu",
    "ml_latency": "batch",
}


def run(category: str, answers: dict[str, Any], **overrides: Any) -> dict[str, Any]:
    merged = {**answers, **overrides}
    merged = {k: v for k, v in merged.items() if v is not None}
    response = evaluate(category, merged)
    assert response["complete"], f"consultation incomplete, pending {response['pending']}"
    return response["result"]


def ids(items: list[dict[str, Any]]) -> list[str]:
    return [c["id"] for c in items]


def cand(result: dict[str, Any], cid: str) -> dict[str, Any]:
    for group in ("compatible", "conditional", "excluded"):
        for c in result[group]:
            if c["id"] == cid:
                return c
    raise AssertionError(f"{cid} not in result")


@pytest.fixture
def sort_run() -> Callable[..., dict[str, Any]]:
    return lambda **kw: run("sorting", SORT_BASE, **kw)


@pytest.fixture
def path_run() -> Callable[..., dict[str, Any]]:
    return lambda **kw: run("searching", PATH_BASE, **kw)


@pytest.fixture
def coll_run() -> Callable[..., dict[str, Any]]:
    return lambda **kw: run("searching", COLL_BASE, **kw)


@pytest.fixture
def ml_run() -> Callable[..., dict[str, Any]]:
    return lambda **kw: run("machine_learning", ML_BASE, **kw)


@pytest.fixture(scope="session")
def client() -> TestClient:
    return TestClient(create_app())


@pytest.fixture(autouse=True)
def _isolated_user_rules(tmp_path, monkeypatch):
    """Tests never read or write the real knowledge-base edits."""
    from app.knowledge import user_rules

    monkeypatch.setenv("ALGORHYTHM_USER_RULES_DIR", str(tmp_path / "user_rules"))
    user_rules._CACHE.clear()
    yield
    user_rules._CACHE.clear()

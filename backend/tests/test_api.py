import math

import pytest

from app.knowledge.loader import load_scenarios


def post(client, category, answers):
    return client.post("/api/recommendations/evaluate", json={"category": category, "answers": answers})


def test_health(client) -> None:
    assert client.get("/api/health").json() == {"status": "ok"}


def test_categories(client) -> None:
    assert [c["id"] for c in client.get("/api/categories").json()] == ["sorting", "searching", "machine_learning"]


def test_empty_session_returns_first_questions(client) -> None:
    body = post(client, "searching", {}).json()
    assert body["complete"] is False
    assert body["pending"] == ["search_objective"]


@pytest.mark.parametrize(
    "answers,question",
    [
        ({"sort_order": "sideways"}, "sort_order"),
        ({"sort_size": "many"}, "sort_size"),
        ({"sort_size": -5}, "sort_size"),
        ({"sort_size": 2.5}, "sort_size"),
        ({"sort_size": True}, "sort_size"),
        ({"sort_key_range": {"min": 10, "max": 1}}, "sort_key_range"),
        ({"sort_key_range": {"min": 1}}, "sort_key_range"),
        ({"sort_priority": "unknown"}, "sort_priority"),
        ({"ml_task": "classification"}, "ml_task"),
    ],
)
def test_invalid_answers_are_rejected(client, answers, question) -> None:
    response = post(client, "sorting", answers)
    assert response.status_code == 422
    assert response.json()["detail"][0]["question"] == question


def test_non_finite_numbers_are_rejected(client) -> None:
    from app.services.recommendation import evaluate
    from app.services.validation import AnswerValidationError

    with pytest.raises(AnswerValidationError):
        evaluate("sorting", {"sort_size": math.inf})
    with pytest.raises(AnswerValidationError):
        evaluate("sorting", {"sort_size": math.nan})


def test_contradictory_multiselect_is_rejected(client) -> None:
    response = post(client, "machine_learning", {"ml_preprocessing": ["none", "scale"]})
    assert response.status_code == 422


def test_unknown_category_is_rejected(client) -> None:
    response = client.post("/api/recommendations/evaluate", json={"category": "cooking", "answers": {}})
    assert response.status_code == 422


def test_extra_request_fields_are_rejected(client) -> None:
    response = client.post("/api/recommendations/evaluate", json={"category": "sorting", "answers": {}, "x": 1})
    assert response.status_code == 422


def test_knowledge_endpoint_exposes_rules_with_status(client) -> None:
    body = client.get("/api/knowledge").json()
    assert {m["id"] for m in body["modules"]} == {"sorting", "searching", "machine_learning"}
    for module in body["modules"]:
        for r in module["rules"]:
            assert r["status"] in {"sourced", "provisional", "expert_reviewed"}


def test_scenarios_endpoint(client) -> None:
    scenarios = client.get("/api/scenarios").json()
    assert scenarios and all("Fictional" in s["label"] for s in scenarios)
    assert client.get("/api/scenarios/does-not-exist").status_code == 404


EXPECTED = {
    "sort-exam-results": ("recommendation", ["timsort"]),
    "sort-retail-pos": ("recommendation", ["insertion_sort"]),
    "sort-marks-counting": ("recommendation", ["counting_sort"]),
    "sort-conflict": ("conflict", []),
    "sort-unknowns": ("recommendation", ["timsort"]),
    "search-delivery-route": ("recommendation", ["astar"]),
    "search-branch-table": ("recommendation", ["floyd_warshall"]),
    "search-toll-refunds": ("recommendation", ["bellman_ford"]),
    "search-library-catalogue": ("recommendation", ["binary_search"]),
    "search-course-prerequisites": ("recommendation", ["dfs"]),
    "ml-telco-churn": ("recommendation", ["ml_clf_cat"]),
    "ml-vegetable-demand": ("tie", ["ml_reg_linear", "ml_reg_ridge"]),
    "ml-leaf-images": ("unsupported", []),
}


@pytest.mark.parametrize("scenario", load_scenarios(), ids=lambda s: s["id"])
def test_demo_scenarios_are_deterministic(client, scenario) -> None:
    body = post(client, scenario["category"], scenario["answers"]).json()
    assert body["complete"], body["pending"]
    status, primary = EXPECTED[scenario["id"]]
    assert body["result"]["status"] == status
    assert body["result"]["primary"] == primary


def test_unknown_api_paths_are_404_not_the_spa(client) -> None:
    assert client.get("/api/does-not-exist").status_code == 404


def test_the_page_is_always_revalidated_so_new_builds_show_up(client) -> None:
    from app.main import FRONTEND_DIST

    if not (FRONTEND_DIST / "index.html").is_file():
        pytest.skip("frontend not built")
    for path in ("/", "/index.html", "/some/client/route"):
        response = client.get(path)
        assert response.status_code == 200
        assert response.headers["cache-control"] == "no-cache"

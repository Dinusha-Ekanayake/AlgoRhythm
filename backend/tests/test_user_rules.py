"""Editing the knowledge base: added rules fire, switched-off rules stop firing."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import create_app

from .conftest import SORT_BASE, cand, ids, run

client = TestClient(create_app())


def add(category: str, body: dict) -> dict:
    response = client.post(f"/api/knowledge/{category}/rules", json=body)
    assert response.status_code == 201, response.text
    return response.json()


def test_an_added_support_rule_fires_and_is_explained() -> None:
    before = cand(run("sorting", SORT_BASE), "heapsort")["cf"]
    rule = add("sorting", {
        "conditions": [{"question": "sort_order", "operator": "is", "value": "random"}],
        "action": "support", "candidates": ["heapsort"], "strength": 0.8,
        "explanation": "Our team prefers heapsort for {mixed} data.",
    })
    assert rule["id"] == "USER-SORT-001"
    result = run("sorting", SORT_BASE)
    heap = cand(result, "heapsort")
    assert heap["cf"] > before
    assert any(r["rule"] == "USER-SORT-001" and "{mixed}" in r["reason"] for r in heap["reasons_for"])


def test_an_added_exclusion_rule_rules_an_algorithm_out() -> None:
    add("sorting", {
        "conditions": [{"question": "sort_size", "operator": "at_least", "value": 1000}],
        "action": "exclude", "candidates": ["timsort"], "explanation": "Not allowed on our platform.",
    })
    assert "timsort" in ids(run("sorting", SORT_BASE)["excluded"])
    assert "timsort" not in ids(run("sorting", SORT_BASE, sort_size=30)["excluded"])


def test_added_rules_can_be_deleted() -> None:
    rule = add("sorting", {"conditions": [{"question": "sort_order", "value": "random"}], "action": "note",
                           "explanation": "Remember to test with real data."})
    assert any("Remember to test" in n for n in run("sorting", SORT_BASE)["general_notes"])
    assert client.delete(f"/api/knowledge/sorting/rules/{rule['id']}").status_code == 204
    assert not any("Remember to test" in n for n in run("sorting", SORT_BASE)["general_notes"])
    assert client.delete("/api/knowledge/sorting/rules/SORT-E01").status_code == 404


def test_built_in_rules_can_be_switched_off_and_on() -> None:
    assert "quicksort" in ids(run("sorting", SORT_BASE, sort_stability="required")["excluded"])
    assert client.put("/api/knowledge/sorting/rules/SORT-E01/enabled", json={"enabled": False}).status_code == 200
    assert "quicksort" not in ids(run("sorting", SORT_BASE, sort_stability="required")["excluded"])
    listed = {r["id"]: r for r in client.get("/api/knowledge/sorting").json()["rules"]}
    assert listed["SORT-E01"]["enabled"] is False
    client.put("/api/knowledge/sorting/rules/SORT-E01/enabled", json={"enabled": True})
    assert "quicksort" in ids(run("sorting", SORT_BASE, sort_stability="required")["excluded"])


def test_question_rules_cannot_be_switched_off() -> None:
    response = client.put("/api/knowledge/sorting/rules/SORT-Q01/enabled", json={"enabled": False})
    assert response.status_code == 422


def test_invalid_rules_are_rejected_with_a_clear_message() -> None:
    bad = [
        {"conditions": [{"question": "nope", "value": "x"}], "action": "support", "candidates": ["heapsort"], "explanation": "x"},
        {"conditions": [{"question": "sort_order", "value": "sideways"}], "action": "support", "candidates": ["heapsort"], "explanation": "x"},
        {"conditions": [{"question": "sort_order", "value": "random"}], "action": "support", "candidates": ["bogosort"], "explanation": "x"},
        {"conditions": [{"question": "sort_order", "value": "random"}], "action": "support", "candidates": ["heapsort"], "strength": 3, "explanation": "x"},
        {"conditions": [{"question": "sort_order", "value": "random"}], "action": "launch", "candidates": ["heapsort"], "explanation": "x"},
        {"conditions": [{"question": "sort_order", "value": "random"}], "action": "exclude", "candidates": [], "explanation": "x"},
        {"conditions": [{"question": "sort_size", "operator": "is", "value": "big"}], "action": "note", "explanation": "x"},
    ]
    for body in bad:
        response = client.post("/api/knowledge/sorting/rules", json=body)
        assert response.status_code == 422, body
        assert response.json()["detail"]


def test_the_editor_lists_questions_and_marks_user_rules() -> None:
    add("searching", {"conditions": [{"question": "search_objective", "value": "collection"}], "action": "note",
                      "explanation": "Check the index first."})
    data = client.get("/api/knowledge/searching").json()
    assert any(q["id"] == "search_objective" for q in data["editor"]["questions"])
    user = [r for r in data["rules"] if r["user"]]
    assert user and user[0]["status"] == "user_defined" and user[0]["spec"]["action"] == "note"

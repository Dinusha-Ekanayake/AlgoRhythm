"""Fewer questions (stated assumptions) and a clear answer for every consultation."""

from __future__ import annotations

from app.services.consultation import evaluate

from .conftest import run


def _asked(category: str, answers: dict) -> set[str]:
    return {q["id"] for q in evaluate(category, answers)["questions"]}


class TestFewerQuestions:
    def test_sorting_does_not_ask_rare_details_and_states_the_assumptions(self) -> None:
        asked = _asked("sorting", {"sort_size": 5000})
        assert {"sort_structure", "sort_preserve", "sort_fits_memory"}.isdisjoint(asked)
        result = run("sorting", {"sort_size": 5000, "sort_key_type": "strings", "sort_order": "random",
                                 "sort_stability": "unimportant", "sort_worst_case": "unimportant",
                                 "sort_memory": "flexible", "sort_priority": "none"})
        notes = {a["question"] for a in result["assumed"]}
        assert {"sort_structure", "sort_preserve", "sort_fits_memory"} <= notes

    def test_memory_question_is_asked_only_for_very_large_lists(self) -> None:
        assert "sort_fits_memory" not in _asked("sorting", {"sort_size": 5000})
        assert "sort_fits_memory" in _asked("sorting", {"sort_size": 50_000_000})

    def test_an_explicit_answer_overrides_an_assumption(self) -> None:
        result = run("sorting", {"sort_size": 5000, "sort_structure": "linked_list", "sort_key_type": "strings",
                                 "sort_order": "random", "sort_stability": "unimportant",
                                 "sort_worst_case": "unimportant", "sort_memory": "flexible", "sort_priority": "none"})
        assert "heapsort" in {c["id"] for c in result["excluded"]}
        assert "sort_structure" not in {a["question"] for a in result["assumed"]}

    def test_photo_tasks_skip_table_questions(self) -> None:
        asked = _asked("machine_learning", {"ml_task": "classification", "ml_modality": "images"})
        assert {"ml_features", "ml_feature_types", "ml_missing", "ml_interpret"}.isdisjoint(asked)


class TestClearAnswers:
    def test_all_unsure_preferences_still_give_one_recommendation_with_confidence(self) -> None:
        result = run("sorting", {"sort_size": "unknown", "sort_key_type": "integers", "sort_key_range": "unknown",
                                 "sort_order": "unknown", "sort_stability": "required", "sort_worst_case": "required",
                                 "sort_memory": "unknown", "sort_priority": "none"})
        assert result["best"] == "timsort"
        leader = next(c for c in result["compatible"] + result["conditional"] if c["id"] == "timsort")
        assert leader["cf"] > 0

    def test_nothing_fits_still_names_the_closest_option(self) -> None:
        result = run("sorting", {"sort_size": 5000, "sort_structure": "linked_list", "sort_key_type": "strings",
                                 "sort_order": "random", "sort_stability": "required", "sort_worst_case": "required",
                                 "sort_memory": "minimal", "sort_priority": "none"})
        if result["status"] == "no_candidate":
            assert result["best"] in {c["id"] for c in result["excluded"]}
        else:
            assert result["best"] is not None

    def test_text_data_gets_a_named_method(self) -> None:
        result = run("machine_learning", {"ml_task": "classification", "ml_modality": "text", "ml_labels": "available",
                                          "ml_rows": 5000})
        assert result["status"] == "unsupported"
        advice = next(u["advice"] for u in result["unsupported"] if u["advice"])
        assert "Logistic Regression" in advice["name"]

    def test_unlabelled_data_gets_clustering(self) -> None:
        result = run("machine_learning", {"ml_task": "classification", "ml_modality": "tabular",
                                          "ml_labels": "unavailable"})
        advice = next(u["advice"] for u in result["unsupported"] if u["advice"])
        assert advice["name"] == "K-Means clustering"

    def test_data_too_big_for_memory_gets_external_merge_sort(self) -> None:
        result = run("sorting", {"sort_size": 50_000_000, "sort_fits_memory": "no"})
        advice = next(u["advice"] for u in result["unsupported"] if u["advice"])
        assert advice["name"] == "External merge sort"


def test_unknown_task_type_still_names_a_safe_model() -> None:
    result = run("machine_learning", {"ml_task": "unsure", "ml_target_kind": "unknown"})
    advice = next(u["advice"] for u in result["unsupported"] if u["advice"])
    assert advice["name"] == "Random Forest"

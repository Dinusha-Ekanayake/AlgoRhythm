"""Behaviour shared by every knowledge module."""

from __future__ import annotations

from app.engine.registry import SALIENCE
from app.services.recommendation import evaluate

from .conftest import SORT_BASE, cand, ids, run


class TestUnknownIsNotFalse:
    def test_unknown_stability_leaves_unstable_algorithms_conditional(self, sort_run) -> None:
        result = sort_run(sort_stability="unknown")
        assert "quicksort" in ids(result["conditional"])
        assert "heapsort" in ids(result["conditional"])
        assert cand(result, "quicksort")["conditions"][0]["question"] == "sort_stability"

    def test_unknown_differs_from_both_definite_answers(self, sort_run) -> None:
        unknown = sort_run(sort_stability="unknown")
        required = sort_run(sort_stability="required")
        unimportant = sort_run(sort_stability="unimportant")
        assert cand(unknown, "quicksort")["eligibility"] == "conditional"
        assert cand(required, "quicksort")["eligibility"] == "excluded"
        assert cand(unimportant, "quicksort")["eligibility"] == "compatible"

    def test_unknown_answers_are_reported_as_assumptions(self, sort_run) -> None:
        result = sort_run(sort_stability="unknown")
        assert [a["question"] for a in result["assumptions"]] == ["sort_stability"]


class TestHardConstraints:
    def test_preference_support_cannot_rescue_an_excluded_candidate(self, sort_run) -> None:
        # Typical speed strongly favours quicksort, but stability is required.
        result = sort_run(sort_priority="speed", sort_stability="required", sort_size=1_000_000)
        qs = cand(result, "quicksort")
        assert qs["eligibility"] == "excluded"
        assert qs["cf"] is None
        assert "quicksort" not in result["primary"]

    def test_high_support_does_not_promote_a_conditional_candidate(self, sort_run) -> None:
        result = sort_run(sort_priority="speed", sort_stability="unknown", sort_size=1_000_000)
        assert cand(result, "quicksort")["eligibility"] == "conditional"
        assert "quicksort" not in result["primary"]
        assert "quicksort" not in ids(result["compatible"])


class TestConflictsAndEmptyResults:
    def test_contradiction_is_reported_not_forced(self) -> None:
        result = run("sorting", SORT_BASE, sort_preserve="preserve", sort_memory="minimal")
        assert result["status"] == "conflict"
        assert result["primary"] == []
        assert set(result["conflicts"][0]["relax"]) == {"sort_preserve", "sort_memory"}

    def test_no_candidate_offers_relaxations_from_actual_reruns(self) -> None:
        result = run(
            "sorting", SORT_BASE, sort_stability="required", sort_worst_case="required", sort_memory="minimal"
        )
        assert result["status"] == "no_candidate"
        assert result["compatible"] == []
        changed = {c["question"] for c in result["what_would_change"]}
        # Each hard requirement that caused exclusions is re-run as a possible relaxation.
        assert {"sort_stability", "sort_worst_case", "sort_memory"} <= changed


class TestAlternatives:
    def test_alternatives_are_only_compatible_candidates(self, sort_run) -> None:
        result = sort_run(sort_stability="required")
        for alternative in result["compatible"]:
            assert alternative["eligibility"] == "compatible"
            assert alternative["exclusions"] == []

    def test_no_forced_second_recommendation(self) -> None:
        result = run("searching", {"search_objective": "collection"}, coll_size=100, coll_sorted="unsorted",
                     coll_access="random", coll_queries="one", coll_match="exact")
        assert ids(result["compatible"]) == ["linear_search"]
        assert result["primary"] == ["linear_search"]


class TestProvenance:
    def test_support_records_the_questions_it_rests_on(self, sort_run) -> None:
        result = sort_run(sort_order="nearly_sorted")
        timsort = cand(result, "timsort")
        evidence = {q for r in timsort["reasons_for"] for q in r["evidence"]}
        assert "sort_order" in evidence

    def test_derived_facts_carry_their_source_answers(self, sort_run) -> None:
        result = sort_run(sort_size=20)
        size = next(d for d in result["derived"] if d["name"] == "size")
        assert size["value"] == "small" and size["evidence"] == ["sort_size"]

    def test_borderline_derivation_propagates_reduced_certainty(self, sort_run) -> None:
        clear = cand(sort_run(sort_size=20), "insertion_sort")
        borderline = cand(sort_run(sort_size=150), "insertion_sort")
        assert borderline["cf"] < clear["cf"]
        assert borderline["cf"] > 0


class TestChangedAnswers:
    def test_old_conclusions_do_not_survive_changed_evidence(self) -> None:
        first = run("sorting", SORT_BASE, sort_stability="required")
        assert cand(first, "quicksort")["eligibility"] == "excluded"
        second = run("sorting", SORT_BASE, sort_stability="unimportant")
        assert cand(second, "quicksort")["eligibility"] == "compatible"

    def test_answers_to_questions_no_longer_asked_are_ignored(self) -> None:
        response = evaluate(
            "sorting", {**SORT_BASE, "sort_key_type": "strings", "sort_key_range": {"min": 0, "max": 9}}
        )
        assert response["ignored_answers"] == ["sort_key_range"]
        assert all(d["name"] != "key_range_width" for d in response["result"]["derived"])


class TestCategoryIsolation:
    def test_sorting_never_asks_ml_or_search_questions(self) -> None:
        response = evaluate("sorting", {})
        assert all(q["id"].startswith("sort_") for q in response["questions"])

    def test_machine_learning_never_asks_sorting_questions(self) -> None:
        response = evaluate("machine_learning", {"ml_task": "classification"})
        assert all(q["id"].startswith("ml_") for q in response["questions"])


class TestExplanations:
    def test_every_stated_reason_comes_from_a_rule_that_fired(self, sort_run) -> None:
        result = sort_run(sort_order="nearly_sorted", sort_stability="required")
        fired = {t["rule"] for t in result["trace"]}
        for group in ("compatible", "conditional", "excluded"):
            for c in result[group]:
                for r in c["reasons_for"] + c["reasons_against"] + c["exclusions"] + c["conditions"]:
                    assert r["rule"] in fired

    def test_follow_up_questions_explain_why_they_are_asked(self) -> None:
        response = evaluate("sorting", {**SORT_BASE, "sort_key_type": "integers"})
        follow_up = next(q for q in response["questions"] if q["id"] == "sort_key_range")
        assert follow_up["asked_by"] == "SORT-Q02"
        assert "counting sort" in follow_up["why"].lower()
        assert response["pending"] == ["sort_key_range"]


class TestConflictResolution:
    def test_agenda_is_ordered_by_salience(self, sort_run) -> None:
        result = sort_run(sort_stability="required")
        for snapshot in result["agenda"]:
            saliences = [m["salience"] for m in snapshot["members"]]
            assert saliences == sorted(saliences, reverse=True)
            assert snapshot["selected"] == snapshot["members"][0]["rule"]

    def test_exclusions_fire_before_suitability(self, sort_run) -> None:
        result = sort_run(sort_stability="required", sort_order="nearly_sorted")
        order = [t["type"] for t in result["trace"]]
        last_exclusion = max(i for i, t in enumerate(order) if t == "exclusion")
        first_suitability = min(i for i, t in enumerate(order) if t == "suitability")
        assert last_exclusion < first_suitability
        assert SALIENCE["exclusion"] > SALIENCE["suitability"]


class TestDeterminism:
    def test_identical_answers_give_identical_results(self, sort_run) -> None:
        a = sort_run(sort_order="nearly_sorted")
        b = sort_run(sort_order="nearly_sorted")
        assert a["primary"] == b["primary"]
        assert ids(a["compatible"]) == ids(b["compatible"])
        assert a["trace"] == b["trace"]

    def test_ties_are_reported_and_ordered_deterministically(self) -> None:
        result = run("searching", {"search_objective": "exploration"}, explore_need="reachability",
                     graph_size=100, graph_density="sparse", graph_directed="directed", graph_memory="flexible")
        assert result["status"] == "tie"
        assert result["primary"] == ["bfs", "dfs"]

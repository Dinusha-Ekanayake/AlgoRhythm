"""Selection and bubble sort, uniform-cost search, iterative deepening, boosting libraries and forecasting."""

from __future__ import annotations

from .conftest import ML_BASE, PATH_BASE, SORT_BASE, cand, ids, run


class TestSimpleSorts:
    def test_selection_sort_is_excluded_when_equal_items_must_keep_their_order(self) -> None:
        result = run("sorting", SORT_BASE, sort_stability="required")
        assert "selection_sort" in ids(result["excluded"])
        assert "bubble_sort" not in ids(result["excluded"])

    def test_teaching_sorts_lose_to_insertion_sort_for_a_simple_small_sort(self) -> None:
        result = run("sorting", SORT_BASE, sort_size=30, sort_priority="simplicity")
        assert result["best"] == "insertion_sort"
        assert cand(result, "bubble_sort")["cf"] < cand(result, "insertion_sort")["cf"]

    def test_quadratic_sorts_are_penalised_on_large_input(self) -> None:
        result = run("sorting", SORT_BASE, sort_size=1_000_000)
        for c in ("selection_sort", "bubble_sort"):
            assert cand(result, c)["cf"] < 0


class TestNewSearches:
    def test_uniform_cost_search_for_one_destination_without_an_estimate(self) -> None:
        result = run("searching", PATH_BASE, graph_pairs="single_pair", graph_heuristic="none")
        assert "ucs" in ids(result["compatible"])
        assert cand(result, "ucs")["cf"] > 0

    def test_uniform_cost_search_is_excluded_for_every_destination(self) -> None:
        result = run("searching", PATH_BASE, graph_pairs="single_source")
        assert "ucs" in ids(result["excluded"])

    def test_uniform_cost_search_is_excluded_with_negative_costs(self) -> None:
        result = run("searching", PATH_BASE, graph_pairs="single_pair", graph_negative="some",
                     graph_neg_cycle="none", graph_directed="directed")
        assert "ucs" in ids(result["excluded"])

    def test_iterative_deepening_is_excluded_when_costs_differ(self) -> None:
        result = run("searching", PATH_BASE)
        assert "iddfs" in ids(result["excluded"])

    def test_iterative_deepening_helps_on_large_graphs_for_fewest_steps(self) -> None:
        result = run("searching", PATH_BASE, graph_weighted="unweighted", graph_size=5_000_000)
        assert "iddfs" in ids(result["compatible"])
        reasons = " ".join(r["reason"] for r in cand(result, "iddfs")["reasons_for"])
        assert "memory" in reasons


class TestBoostingLibraries:
    def test_catboost_is_favoured_with_category_columns(self) -> None:
        result = run("machine_learning", ML_BASE, ml_feature_types="mixed", ml_preprocessing=["encode", "scale"])
        assert result["best"] == "ml_clf_cat"

    def test_lightgbm_gets_extra_support_on_very_large_data(self) -> None:
        result = run("machine_learning", ML_BASE, ml_rows=2_000_000)
        assert cand(result, "ml_clf_lgbm")["cf"] > cand(result, "ml_clf_xgb")["cf"]

    def test_regression_has_its_own_boosting_variants(self) -> None:
        result = run("machine_learning", ML_BASE, ml_task="regression", ml_imbalance=None)
        assert {"ml_reg_xgb", "ml_reg_lgbm", "ml_reg_cat"} <= set(ids(result["compatible"]))
        assert "ml_clf_xgb" not in ids(result["compatible"])


FORECAST = {"ml_task": "forecast", "ml_ts_history": 36, "ml_ts_seasonal": "yes", "ml_ts_series": "one", "ml_ts_external": "no"}


class TestForecasting:
    def test_forecasting_asks_only_time_series_questions(self) -> None:
        from app.services.recommendation import evaluate

        asked = {q["id"] for q in evaluate("machine_learning", {"ml_task": "forecast"})["questions"]}
        assert asked == {"ml_task", "ml_ts_history", "ml_ts_seasonal", "ml_ts_series", "ml_ts_external"}

    def test_short_seasonal_single_series_recommends_exponential_smoothing(self) -> None:
        result = run("machine_learning", FORECAST)
        assert result["best"] == "ts_ets"
        assert set(ids(result["compatible"])) == {"ts_ets", "ts_arima", "ts_prophet", "ts_lgbm_lags"}
        assert any("seasonal naive" in n for n in result["general_notes"])

    def test_many_series_with_outside_factors_recommend_lightgbm_with_lags(self) -> None:
        result = run("machine_learning", FORECAST, ml_ts_history=1500, ml_ts_series="many", ml_ts_external="yes")
        assert result["best"] == "ts_lgbm_lags"

    def test_forecasters_are_not_offered_for_classification(self) -> None:
        result = run("machine_learning", ML_BASE)
        assert not any(c.startswith("ts_") for c in ids(result["compatible"]))


class TestGreedyAndMlp:
    def test_greedy_search_when_a_good_route_is_enough(self) -> None:
        result = run("searching", PATH_BASE, graph_pairs="single_pair", graph_heuristic="consistent",
                     graph_optimal="not_required")
        assert "greedy" in ids(result["compatible"])
        assert cand(result, "greedy")["cf"] > 0

    def test_greedy_search_is_excluded_when_the_best_route_is_required(self) -> None:
        result = run("searching", PATH_BASE, graph_pairs="single_pair", graph_heuristic="consistent",
                     graph_optimal="required")
        assert "greedy" in ids(result["excluded"])

    def test_greedy_search_is_excluded_without_an_estimate(self) -> None:
        result = run("searching", PATH_BASE, graph_pairs="single_pair", graph_heuristic="none")
        assert "greedy" in ids(result["excluded"])

    def test_mlp_is_offered_but_weighed_against_on_small_tables(self) -> None:
        result = run("machine_learning", ML_BASE, ml_rows=500)
        assert "ml_clf_mlp" in ids(result["compatible"])
        assert cand(result, "ml_clf_mlp")["cf"] < cand(result, "ml_clf_rf")["cf"]

    def test_negative_loop_names_bellman_ford(self) -> None:
        result = run("searching", PATH_BASE, graph_negative="some", graph_neg_cycle="present")
        advice = next(u["advice"] for u in result["unsupported"] if u["advice"])
        assert advice["name"].startswith("Bellman-Ford")


def test_bubble_sort_is_penalised_on_backwards_data_like_insertion_sort() -> None:
    result = run("sorting", SORT_BASE, sort_order="reversed", sort_size=30, sort_memory="minimal",
                 sort_stability="required", sort_worst_case="unimportant")
    assert result["best"] != "bubble_sort"
    assert any(r["rule"] == "SORT-S04" for r in cand(result, "bubble_sort")["reasons_against"])

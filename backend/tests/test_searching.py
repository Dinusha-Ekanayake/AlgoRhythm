from app.services.recommendation import evaluate

from .conftest import cand, ids


class TestCollections:
    def test_sorted_random_access_repeated_lookups_favour_binary_search(self, coll_run) -> None:
        assert coll_run()["primary"] == ["binary_search"]

    def test_sequential_access_excludes_binary_search(self, coll_run) -> None:
        result = coll_run(coll_access="sequential")
        assert cand(result, "binary_search")["eligibility"] == "excluded"
        assert result["primary"] == ["linear_search"]
        assert result["status"] == "only_option"
        assert result["sole_compatible"] is True
        assert cand(result, "linear_search")["cf"] < 0  # weak fit is shown, not hidden

    def test_unsorted_single_lookup_excludes_binary_search(self, coll_run) -> None:
        result = coll_run(coll_sorted="unsorted", coll_queries="one")
        assert cand(result, "binary_search")["eligibility"] == "excluded"

    def test_sort_first_pipeline_when_preprocessing_allowed(self, coll_run) -> None:
        result = coll_run(coll_sorted="unsorted", coll_preprocess="allowed")
        binary = cand(result, "binary_search")
        assert binary["eligibility"] == "compatible"
        assert [p["step"][:4] for p in binary["pipeline"]] == ["Put ", "Then"]

    def test_unknown_sortedness_is_conditional(self, coll_run) -> None:
        # Not being allowed to sort does not mean the data is unsorted.
        result = coll_run(coll_sorted="unknown", coll_preprocess="not_allowed")
        binary = cand(result, "binary_search")
        assert binary["eligibility"] == "conditional"
        assert binary["conditions"][0]["question"] == "coll_sorted"
        result = coll_run(coll_sorted="unsorted", coll_preprocess="not_allowed")
        assert cand(result, "binary_search")["eligibility"] == "excluded"
        result = coll_run(coll_sorted="unknown", coll_queries="one")
        assert cand(result, "binary_search")["eligibility"] == "conditional"


class TestExploration:
    def _explore(self, need: str) -> dict:
        response = evaluate("searching", {"search_objective": "exploration", "explore_need": need, "graph_size": 100,
                                          "graph_density": "sparse", "graph_directed": "directed", "graph_memory": "flexible"})
        return response["result"]

    def test_structural_analysis_favours_dfs(self) -> None:
        assert self._explore("structure")["primary"] == ["dfs"]

    def test_nearest_first_favours_bfs(self) -> None:
        assert self._explore("nearest_first")["primary"] == ["bfs"]

    def test_exploration_scope_excludes_shortest_path_algorithms(self) -> None:
        result = self._explore("structure")
        scope = {c["id"] for c in result["out_of_scope"]}
        assert {"dijkstra", "floyd_warshall", "linear_search"} <= scope


class TestShortestPaths:
    def test_dfs_is_excluded_for_shortest_paths(self, path_run) -> None:
        assert cand(path_run(), "dfs")["eligibility"] == "excluded"

    def test_bfs_for_unweighted_graphs(self, path_run) -> None:
        result = path_run(graph_weighted="unweighted", graph_negative=None)
        assert result["primary"] == ["bfs"]

    def test_bfs_excluded_for_weighted_graphs(self, path_run) -> None:
        assert cand(path_run(), "bfs")["eligibility"] == "excluded"

    def test_negative_weights_exclude_standard_dijkstra(self, path_run) -> None:
        result = path_run(graph_negative="some", graph_neg_cycle="none")
        assert cand(result, "dijkstra")["eligibility"] == "excluded"
        assert result["primary"] == ["bellman_ford"]

    def test_unknown_negative_weights_make_dijkstra_conditional(self, path_run) -> None:
        result = path_run(graph_negative="unknown")
        assert cand(result, "dijkstra")["eligibility"] == "conditional"

    def test_relevant_negative_cycle_is_unbounded(self, path_run) -> None:
        result = path_run(graph_negative="some", graph_neg_cycle="present")
        assert result["status"] == "unsupported"

    def test_undirected_negative_edge_contradicts_no_negative_cycle(self, path_run) -> None:
        result = path_run(graph_directed="undirected", graph_negative="some", graph_neg_cycle="none")
        assert result["status"] == "conflict"

    def test_unknown_negative_cycle_keeps_detecting_algorithms_with_a_note(self, path_run) -> None:
        result = path_run(graph_negative="some", graph_neg_cycle="unknown")
        bf = cand(result, "bellman_ford")
        assert bf["eligibility"] == "compatible"
        assert any("detects" in n for n in bf["notes"])

    def test_astar_with_consistent_heuristic_for_a_single_target(self, path_run) -> None:
        result = path_run(graph_pairs="single_pair", graph_heuristic="consistent")
        assert result["primary"] == ["astar"]
        assert "dijkstra" in ids(result["compatible"])

    def test_astar_heuristic_uncertainty_is_conditional(self, path_run) -> None:
        result = path_run(graph_pairs="single_pair", graph_heuristic="unknown")
        assert cand(result, "astar")["eligibility"] == "conditional"

    def test_inadmissible_heuristic_with_optimality_required_excludes_astar(self, path_run) -> None:
        result = path_run(graph_pairs="single_pair", graph_heuristic="inadmissible")
        assert cand(result, "astar")["eligibility"] == "excluded"

    def test_astar_excluded_without_a_single_target(self, path_run) -> None:
        assert cand(path_run(graph_pairs="single_source"), "astar")["eligibility"] == "excluded"

    def test_all_pairs_is_not_interchangeable_with_single_source(self, path_run) -> None:
        single = path_run(graph_pairs="single_source")
        assert cand(single, "floyd_warshall")["cf"] < 0
        all_pairs = path_run(graph_pairs="all_pairs", graph_size=40, graph_density="dense")
        assert all_pairs["primary"] == ["floyd_warshall"]
        dijkstra = cand(all_pairs, "dijkstra")
        assert dijkstra["pipeline"], "single-source methods must be offered as a run-per-source pipeline"

    def test_large_graph_weighs_against_floyd_warshall(self, path_run) -> None:
        result = path_run(graph_pairs="all_pairs", graph_size=50000)
        assert cand(result, "floyd_warshall")["cf"] < 0

    def test_no_generic_bfs_fallback(self, path_run) -> None:
        result = path_run(graph_negative="some", graph_neg_cycle="none")
        assert "bfs" not in ids(result["compatible"])

    def test_routing_limits_are_stated(self, path_run) -> None:
        assert any("vehicle routing" in n for n in path_run()["general_notes"])


class TestReviewRegressions:
    def test_unknown_directedness_with_negative_edges_is_conditional(self, path_run) -> None:
        result = path_run(graph_negative="some", graph_neg_cycle="none", graph_directed="unknown")
        for cid in ("bellman_ford", "floyd_warshall"):
            c = cand(result, cid)
            assert c["eligibility"] == "conditional"
            assert any(x["question"] == "graph_directed" for x in c["conditions"])
        assert result["primary"] == []

    def test_weakly_supported_sole_option_is_not_called_a_recommendation(self, coll_run) -> None:
        result = coll_run(coll_access="sequential")
        assert result["status"] == "only_option"
        assert result["primary"] == ["linear_search"]

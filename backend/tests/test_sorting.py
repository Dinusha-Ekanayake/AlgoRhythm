from .conftest import cand, ids


def test_stable_sort_required_excludes_unstable_algorithms(sort_run) -> None:
    result = sort_run(sort_stability="required")
    assert {"quicksort", "heapsort"} <= set(ids(result["excluded"]))
    assert all(c["id"] not in ("quicksort", "heapsort") for c in result["compatible"])


def test_minimal_memory_excludes_linear_memory_sorts_on_arrays(sort_run) -> None:
    result = sort_run(sort_memory="minimal")
    excluded = set(ids(result["excluded"]))
    assert {"merge_sort", "timsort"} <= excluded
    assert "heapsort" in ids(result["compatible"])


def test_merge_sort_meets_minimal_memory_on_linked_lists(sort_run) -> None:
    result = sort_run(sort_memory="minimal", sort_structure="linked_list")
    assert cand(result, "merge_sort")["eligibility"] == "compatible"
    assert cand(result, "heapsort")["eligibility"] == "excluded"  # needs random access


def test_stable_and_memory_tradeoff_leaves_stable_in_place_option(sort_run) -> None:
    result = sort_run(sort_stability="required", sort_memory="minimal", sort_size=40)
    assert result["primary"] == ["insertion_sort"]


def test_compact_integer_range_favours_counting_sort(sort_run) -> None:
    result = sort_run(sort_key_type="integers", sort_key_range={"min": 0, "max": 100}, sort_size=200000)
    assert result["primary"] == ["counting_sort"]
    derived = {d["name"] for d in result["derived"]}
    assert "compact_range" in derived


def test_wide_integer_range_weighs_against_counting_sort(sort_run) -> None:
    result = sort_run(sort_key_type="integers", sort_key_range={"min": 0, "max": 10**6}, sort_size=1000)
    assert cand(result, "counting_sort")["cf"] < 0


def test_unknown_key_range_makes_counting_sort_conditional(sort_run) -> None:
    result = sort_run(sort_key_type="integers", sort_key_range="unknown")
    assert cand(result, "counting_sort")["eligibility"] == "conditional"
    assert cand(result, "radix_sort")["eligibility"] == "compatible"


def test_count_array_larger_than_allowed_memory_is_excluded(sort_run) -> None:
    result = sort_run(sort_key_type="integers", sort_key_range={"min": 0, "max": 99999}, sort_size=100, sort_memory="linear")
    assert cand(result, "counting_sort")["eligibility"] == "excluded"


def test_negative_keys_produce_an_offset_note(sort_run) -> None:
    result = sort_run(sort_key_type="integers", sort_key_range={"min": -50, "max": 50})
    assert any("-50" in n for n in cand(result, "counting_sort")["notes"])


def test_nearly_sorted_large_data_does_not_select_insertion_sort_unconditionally(sort_run) -> None:
    result = sort_run(sort_order="nearly_sorted", sort_size=1_000_000)
    assert result["primary"] != ["insertion_sort"]
    assert result["primary"] == ["timsort"]


def test_nearly_sorted_small_data_supports_insertion_sort(sort_run) -> None:
    result = sort_run(sort_order="nearly_sorted", sort_size=30, sort_priority="simplicity")
    assert result["primary"] == ["insertion_sort"]


def test_data_larger_than_memory_is_unsupported_with_next_steps(sort_run) -> None:
    result = sort_run(sort_fits_memory="no")
    assert result["status"] == "unsupported"
    assert any("external merge sort" in s.lower() for s in result["unsupported"][0]["next_steps"])


def test_unsupported_request_stops_further_questions() -> None:
    from app.services.recommendation import evaluate

    response = evaluate("sorting", {"sort_fits_memory": "no"})
    assert response["complete"] is True
    assert response["result"]["status"] == "unsupported"


def test_preserving_original_notes_copy_cost(sort_run) -> None:
    result = sort_run(sort_preserve="preserve")
    assert any("copy" in n for n in result["general_notes"])


def test_decimal_keys_exclude_integer_sorts(sort_run) -> None:
    result = sort_run(sort_key_type="decimals")
    assert {"counting_sort", "radix_sort"} <= set(ids(result["excluded"]))


def test_impractically_wide_range_excludes_counting_sort(sort_run) -> None:
    result = sort_run(sort_key_type="integers", sort_key_range={"min": 0, "max": 10**9}, sort_size=1000)
    assert cand(result, "counting_sort")["eligibility"] == "excluded"


def test_counting_sort_violating_worst_case_guarantee_is_excluded(sort_run) -> None:
    result = sort_run(
        sort_key_type="integers", sort_key_range={"min": 0, "max": 10**6}, sort_size=1000, sort_worst_case="required"
    )
    assert any(e["rule"] == "SORT-E08" for e in cand(result, "counting_sort")["exclusions"])


def test_unknown_count_with_linear_memory_makes_counting_sort_conditional(sort_run) -> None:
    result = sort_run(sort_key_type="integers", sort_key_range={"min": 0, "max": 10**6}, sort_size="unknown", sort_memory="linear")
    counting = cand(result, "counting_sort")
    assert counting["eligibility"] == "conditional"
    assert any(c["question"] == "sort_size" for c in counting["conditions"])

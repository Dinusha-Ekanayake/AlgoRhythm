import pytest

from app.engine.certainty import SupportItem, aggregate, cf_label, combine


def item(rule: str, cf: float, dim: str, *evidence: str) -> SupportItem:
    return SupportItem(rule=rule, cf=cf, dim=dim, evidence=frozenset(evidence), reason="")


class TestCombine:
    def test_two_positive_values_follow_mycin(self) -> None:
        assert combine(0.6, 0.5) == pytest.approx(0.8)

    def test_two_negative_values_follow_mycin(self) -> None:
        assert combine(-0.6, -0.5) == pytest.approx(-0.8)

    def test_mixed_signs_use_the_normalised_formula(self) -> None:
        assert combine(0.6, -0.3) == pytest.approx(0.3 / 0.7)

    def test_total_contradiction_is_zero_not_a_division_error(self) -> None:
        assert combine(1.0, -1.0) == 0.0

    def test_combination_stays_within_bounds(self) -> None:
        value = 0.0
        for _ in range(50):
            value = combine(value, 0.9)
        assert value <= 1.0


class TestAggregate:
    def test_independent_dimensions_are_combined(self) -> None:
        cf, clusters = aggregate([item("A", 0.6, "size", "q1"), item("B", 0.5, "order", "q2")])
        assert cf == pytest.approx(0.8)
        assert len(clusters) == 2

    def test_same_dimension_keeps_only_the_strongest_support(self) -> None:
        cf, clusters = aggregate([item("A", 0.6, "size", "q1"), item("B", 0.5, "size", "q2")])
        assert cf == pytest.approx(0.6)
        assert [s.rule for s in clusters[0].discarded] == ["B"]

    def test_shared_evidence_is_not_double_counted_across_dimensions(self) -> None:
        # Distinct dimensions but the same underlying answer: correlated.
        cf, _ = aggregate([item("A", 0.6, "size", "q1"), item("B", 0.5, "scale", "q1")])
        assert cf == pytest.approx(0.6)

    def test_reusing_identical_evidence_never_inflates_confidence(self) -> None:
        once, _ = aggregate([item("A", 0.6, "size", "q1")])
        many, _ = aggregate([item(f"R{i}", 0.6, "size", "q1") for i in range(5)])
        assert many == once

    def test_contradictory_support_within_a_cluster_is_netted(self) -> None:
        cf, clusters = aggregate([item("A", 0.6, "order", "q1"), item("B", -0.3, "order", "q1")])
        assert cf == pytest.approx(0.3 / 0.7, abs=1e-4)
        assert clusters[0].positive and clusters[0].negative

    def test_no_support_gives_zero(self) -> None:
        assert aggregate([]) == (0.0, [])

    def test_result_is_independent_of_input_order(self) -> None:
        items = [item("A", 0.6, "size", "q1"), item("B", 0.5, "order", "q2"), item("C", -0.2, "memory", "q3")]
        assert aggregate(items)[0] == aggregate(list(reversed(items)))[0]


@pytest.mark.parametrize(
    "cf,label",
    [(0.9, "strong support"), (0.5, "moderate support"), (0.2, "weak support"), (0.0, "little evidence either way"), (-0.5, "evidence against")],
)
def test_labels(cf: float, label: str) -> None:
    assert cf_label(cf) == label

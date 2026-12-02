"""Static checks on the knowledge base itself."""

import re

import pytest

from app.engine.registry import rules_of
from app.knowledge.loader import load_sources
from app.knowledge.modules import base_engine
from app.knowledge.modules import CATEGORY_IDS, get_binding

HEURISTIC = "ALGORHYTHM-HEURISTIC"


@pytest.fixture(params=CATEGORY_IDS)
def binding(request):
    return get_binding(request.param)


def test_rule_ids_are_unique_and_prefixed(binding) -> None:
    prefix = {"sorting": "SORT-", "searching": "SRCH-", "machine_learning": "ML-"}[binding.module.id]
    ids = [m.id for m in rules_of(binding.engine_cls)]
    assert len(ids) == len(set(ids))
    assert all(i.startswith(prefix) for i in ids)


def test_every_rule_cites_known_sources(binding) -> None:
    sources = load_sources()
    for meta in rules_of(binding.engine_cls):
        assert meta.sources, f"{meta.id} cites no source"
        assert set(meta.sources) <= set(sources), meta.id


def test_heuristic_only_rules_are_marked_provisional(binding) -> None:
    for meta in rules_of(binding.engine_cls):
        if meta.sources == (HEURISTIC,) or meta.weight is not None and HEURISTIC in meta.sources:
            assert meta.status == "provisional", meta.id


def test_no_rule_claims_expert_review(binding) -> None:
    # No local expert has reviewed the rules yet; see docs/knowledge_acquisition.
    assert all(m.status != "expert_reviewed" for m in rules_of(binding.engine_cls))


def test_heuristic_thresholds_are_provisional(binding) -> None:
    for key, value in binding.module.heuristics.items():
        assert value["status"] == "provisional", key


def test_rules_only_ask_questions_that_exist(binding) -> None:
    source = open(__import__("inspect").getsourcefile(base_engine(binding.module.id)), encoding="utf-8").read()
    asked = set(re.findall(r'ask\(\s*"([a-z_]+)"', source))
    defined = {q.id for q in binding.module.questions}
    assert asked <= defined
    # every defined question is either asked by some rule or has a stated assumed answer
    assumed = {q.id for q in binding.module.questions if q.assume is not None}
    assert defined <= asked | assumed


def test_algorithms_cite_sources_and_state_assumptions(binding) -> None:
    for c in binding.module.candidates:
        assert c.sources, c.id
        assert c.variant, c.id
        for entry in c.complexity:
            assert entry["assumptions"], f"{c.id}: complexity without assumptions"


def test_sorting_stability_is_not_a_graph_property() -> None:
    searching = get_binding("searching").module
    for c in searching.candidates:
        assert "stable" not in c.props
    assert all("stable" not in col["key"] for col in searching.comparison_columns)


def test_every_algorithm_has_a_brief_complexity_summary(binding) -> None:
    for c in binding.module.candidates:
        s = c.complexity_summary
        expected = {"best", "average", "worst", "space", "key"} if s.get("kind") == "cases" else {"training", "prediction", "space", "key"}
        assert s.get("kind") in ("cases", "model"), c.id
        assert expected <= set(s), c.id
        assert all(str(s[k]).strip() for k in expected), c.id

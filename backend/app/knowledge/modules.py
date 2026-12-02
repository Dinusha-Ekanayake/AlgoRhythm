"""Registry of knowledge modules and their Experta engines."""

from __future__ import annotations

from dataclasses import dataclass

from app.engine.base import RecommendationEngine

from .loader import KnowledgeModule, load_module
from .user_rules import configured_engine
from .machine_learning.rules import MachineLearningEngine
from .searching.rules import SearchingEngine
from .sorting.rules import SortingEngine


@dataclass(frozen=True)
class ModuleBinding:
    module: KnowledgeModule
    engine_cls: type[RecommendationEngine]


_ENGINES: dict[str, type[RecommendationEngine]] = {
    "sorting": SortingEngine,
    "searching": SearchingEngine,
    "machine_learning": MachineLearningEngine,
}

CATEGORY_IDS: tuple[str, ...] = tuple(_ENGINES)


def get_binding(category: str) -> ModuleBinding:
    if category not in _ENGINES:
        raise KeyError(category)
    module = load_module(category)
    # Built-in rules plus the user's added rules, minus switched-off ones.
    return ModuleBinding(module, configured_engine(module, _ENGINES[category]))


def base_engine(category: str) -> type[RecommendationEngine]:
    """The engine with only the built-in rules (used to list and switch them)."""
    if category not in _ENGINES:
        raise KeyError(category)
    return _ENGINES[category]

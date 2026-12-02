"""Registry of knowledge modules and their Experta engines."""

from __future__ import annotations

from dataclasses import dataclass

from app.engine.base import ConsultationEngine

from .loader import KnowledgeModule, load_module
from .machine_learning.rules import MachineLearningEngine
from .searching.rules import SearchingEngine
from .sorting.rules import SortingEngine


@dataclass(frozen=True)
class ModuleBinding:
    module: KnowledgeModule
    engine_cls: type[ConsultationEngine]


_ENGINES: dict[str, type[ConsultationEngine]] = {
    "sorting": SortingEngine,
    "searching": SearchingEngine,
    "machine_learning": MachineLearningEngine,
}

CATEGORY_IDS: tuple[str, ...] = tuple(_ENGINES)


def get_binding(category: str) -> ModuleBinding:
    if category not in _ENGINES:
        raise KeyError(category)
    return ModuleBinding(load_module(category), _ENGINES[category])

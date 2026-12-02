"""Compatibility adapter for Experta on modern Python.

Experta 1.9.4 (the latest release) pins ``frozendict==1.2``. That frozendict
release subclasses ``collections.Mapping``, an alias removed in Python 3.10.
Importing Experta therefore fails on Python 3.10+ with::

    AttributeError: module 'collections' has no attribute 'Mapping'

This module restores the removed aliases (pointing at ``collections.abc``)
*before* Experta is imported, then re-exports the Experta names the rest of
the application uses. Every other module must import Experta from here, never
directly, so the workaround lives in exactly one place.

The aliases are only added when missing, so the adapter is a no-op on Python
versions that still provide them.
"""

from __future__ import annotations

import collections
import collections.abc

_REMOVED_ALIASES = (
    "Mapping",
    "MutableMapping",
    "Sequence",
    "MutableSequence",
    "Set",
    "MutableSet",
    "Iterable",
    "Hashable",
    "Callable",
)

for _name in _REMOVED_ALIASES:
    if not hasattr(collections, _name):
        setattr(collections, _name, getattr(collections.abc, _name))

from experta import (  # noqa: E402  (import must follow the alias patch)
    AND,
    MATCH,
    NOT,
    OR,
    TEST,
    Fact,
    KnowledgeEngine,
    P,
    Rule,
    W,
)

__all__ = [
    "AND",
    "MATCH",
    "NOT",
    "OR",
    "TEST",
    "Fact",
    "KnowledgeEngine",
    "P",
    "Rule",
    "W",
]

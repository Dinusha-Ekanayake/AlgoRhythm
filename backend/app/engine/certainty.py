"""Certainty-factor aggregation (MYCIN-style, with a correlated-evidence guard).

See ``docs/uncertainty_method.md`` for the full method. Summary:

1. A suitability rule asserts support ``cf = weight x premise_cf``, where
   ``premise_cf`` is the minimum certainty of the derived facts it matched
   (user answers have certainty 1.0).
2. Supports for one candidate are clustered. Two supports share a cluster
   when they belong to the same *evidence dimension* or rest on any common
   question. Supports in one cluster are treated as correlated: only the
   strongest positive and the strongest negative are kept, so reusing the
   same evidence never inflates certainty.
3. The positive and negative values of a cluster are combined with the
   MYCIN mixed-sign formula; clusters are then combined with the MYCIN
   formula under the documented assumption that distinct clusters are
   conditionally independent.

A CF here measures heuristic support for "this compatible candidate suits
the stated requirements". It is not a probability of correctness, a runtime
estimate, or an expected model accuracy. Hard exclusions never pass through
this module: they are decided before any CF is computed.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import reduce
from typing import Iterable, Sequence


@dataclass(frozen=True)
class SupportItem:
    rule: str
    cf: float
    dim: str
    evidence: frozenset[str]
    reason: str
    context: frozenset[str] = frozenset()


@dataclass(frozen=True)
class Cluster:
    dims: tuple[str, ...]
    evidence: frozenset[str]
    positive: SupportItem | None
    negative: SupportItem | None
    discarded: tuple[SupportItem, ...]
    cf: float


def combine(x: float, y: float) -> float:
    """MYCIN parallel combination of two certainty factors in [-1, 1]."""
    if x >= 0 and y >= 0:
        return x + y * (1 - x)
    if x < 0 and y < 0:
        return x + y * (1 + x)
    denominator = 1 - min(abs(x), abs(y))
    if denominator == 0:  # +1 combined with -1: total contradiction
        return 0.0
    return (x + y) / denominator


def _cluster(items: Sequence[SupportItem]) -> list[list[SupportItem]]:
    parent = list(range(len(items)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            a, b = items[i], items[j]
            if a.dim == b.dim or a.evidence & b.evidence:
                parent[find(i)] = find(j)

    groups: dict[int, list[SupportItem]] = {}
    for i, item in enumerate(items):
        groups.setdefault(find(i), []).append(item)
    # Deterministic order: by the first rule id in each group.
    return sorted(groups.values(), key=lambda g: min(s.rule for s in g))


def aggregate(supports: Iterable[SupportItem]) -> tuple[float, list[Cluster]]:
    items = sorted(supports, key=lambda s: (s.rule, s.cf))
    clusters: list[Cluster] = []
    for group in _cluster(items):
        positives = [s for s in group if s.cf > 0]
        negatives = [s for s in group if s.cf < 0]
        pos = max(positives, key=lambda s: (s.cf, s.rule), default=None)
        neg = min(negatives, key=lambda s: (s.cf, s.rule), default=None)
        kept = {id(pos), id(neg)}
        discarded = tuple(s for s in group if id(s) not in kept)
        value = combine(pos.cf if pos else 0.0, neg.cf if neg else 0.0)
        clusters.append(
            Cluster(
                dims=tuple(sorted({s.dim for s in group})),
                evidence=frozenset().union(*(s.evidence for s in group)),
                positive=pos,
                negative=neg,
                discarded=discarded,
                cf=value,
            )
        )
    total = reduce(combine, (c.cf for c in clusters), 0.0)
    return round(total, 4), clusters


#: Readable labels. Boundaries are presentation conventions, not measurements.
CF_LABELS: tuple[tuple[float, str], ...] = (
    (0.7, "strong support"),
    (0.4, "moderate support"),
    (0.15, "weak support"),
    (-0.15, "little evidence either way"),
    (-1.01, "evidence against"),
)


def cf_label(cf: float) -> str:
    for threshold, label in CF_LABELS:
        if cf >= threshold:
            return label
    return CF_LABELS[-1][1]

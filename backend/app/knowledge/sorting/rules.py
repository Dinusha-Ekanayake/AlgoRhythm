"""Sorting knowledge module: Experta rules.

Rule identifiers: SORT-Qxx question, SORT-Dxx derivation, SORT-Vxx validation,
SORT-Exx exclusion, SORT-Cxx condition (unknown essential), SORT-Sxx
suitability, SORT-Xxx explanation.
"""

from __future__ import annotations

import math

from app.engine.base import UNKNOWN, ConsultationEngine
from app.engine.compat import MATCH, NOT, P
from app.engine.facts import Answer, Candidate, Derived, Prop
from app.engine.registry import rule

NUM = P(lambda v: isinstance(v, (int, float)) and not isinstance(v, bool))
RANGE = P(lambda v: isinstance(v, tuple) and len(v) == 2)
HEAVY_AUX = P(lambda v: v in ("linear", "range"))
NON_INTEGER_KEYS = P(lambda v: v in ("decimals", "strings", "records"))
GENERAL_NLOGN = P(lambda c: c in ("quicksort", "merge_sort", "heapsort", "timsort"))
QUADRATIC = P(lambda c: c in ("insertion_sort", "selection_sort", "bubble_sort"))

H = ("ALGORHYTHM-HEURISTIC",)


class SortingEngine(ConsultationEngine):
    category = "sorting"

    # ------------------------------------------------------------ questions
    @rule(
        "SORT-Q01", "question",
        conditions="A sorting consultation has started.",
        conclusion="Ask the core sorting questions.",
        explanation="Core sorting requirements.",
        status="sourced", sources=("CLRS4",),
    )
    def q_core(self) -> None:
        self.ask("sort_size", reason="Some simple methods are fine for a few hundred items but become very slow for large lists.")
        self.ask("sort_key_type", reason="Counting sort and radix sort are very fast, but only for whole numbers.")
        self.ask("sort_order", reason="Insertion sort and Timsort are much faster when the data is already nearly in order.")
        self.ask("sort_stability", reason="Quicksort and heapsort can swap equal items around, so they are ruled out if equal items must keep their order.")
        self.ask("sort_worst_case", reason="Quicksort and insertion sort can become very slow on some unlucky inputs.")
        self.ask("sort_memory", reason="Merge sort, counting sort, radix sort and Timsort need extra memory about the size of the data.")
        self.ask("sort_priority", reason="Used only to choose between methods that already meet everything you need.")

    @rule(
        "SORT-Q03", "question",
        Answer(q="sort_size", v=P(lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 10_000_000)),
        conditions="Very large list (10 million items or more).",
        conclusion="Ask whether the data fits in memory.",
        explanation="Lists this large may not fit in memory, and then none of these in-memory methods apply.",
        status="sourced", sources=("CLRS4",),
    )
    def q_fits_memory(self) -> None:
        self.ask("sort_fits_memory")

    @rule(
        "SORT-Q02", "question",
        Answer(q="sort_key_type", v="integers"),
        conditions="Keys are integers.",
        conclusion="Ask for the key range.",
        explanation="With whole numbers in a small range (such as marks from 0 to 100), counting sort can be the fastest choice.",
        status="sourced", sources=("CLRS4",),
    )
    def q_key_range(self) -> None:
        self.ask("sort_key_range")

    # ---------------------------------------------------------- derivations
    @rule(
        "SORT-D01", "derivation",
        Answer(q="sort_size", v=MATCH.n & NUM),
        conditions="An approximate item count is known.",
        conclusion="Derive size = small or large, with a certainty that falls near the thresholds.",
        explanation="Item count classified with documented, provisional thresholds.",
        sources=H,
    )
    def d_size(self, n: float) -> None:
        h = self.module.h
        if n <= h("size_small_max"):
            self.derive("size", "small", 1.0)
        elif n <= h("size_small_borderline_max"):
            self.derive("size", "small", 0.5)
        if n >= h("size_large_min"):
            self.derive("size", "large", 1.0)
        elif n >= h("size_large_borderline_min"):
            self.derive("size", "large", 0.6)

    @rule(
        "SORT-D02", "derivation",
        Answer(q="sort_key_type", v="integers"),
        Answer(q="sort_key_range", v=MATCH.r & RANGE),
        conditions="Integer keys with a known minimum and maximum.",
        conclusion="Derive the key range width k = max - min + 1.",
        explanation="Key range width computed from the stated bounds.",
        status="sourced", sources=("CLRS4",),
    )
    def d_range_width(self, r: tuple) -> None:
        low, high = r
        self.derive("key_range_width", int(high - low + 1))
        if low < 0:
            self.derive("negative_keys", int(low))

    @rule(
        "SORT-D03", "derivation",
        Derived(name="key_range_width", value=MATCH.k),
        Answer(q="sort_size", v=MATCH.n & NUM),
        conditions="Key range width k and item count n are both known.",
        conclusion="Derive compact_range (k small relative to n) or wide_range (k much larger than n).",
        explanation="Compactness of the key range relative to the item count.",
        sources=H,
    )
    def d_compact(self, k: int, n: float) -> None:
        h = self.module.h
        n = max(float(n), 1.0)
        if k <= h("compact_ratio_strong") * n:
            self.derive("compact_range", True, 1.0)
        elif k <= h("compact_ratio_moderate") * n:
            self.derive("compact_range", True, 0.6)
        elif k > h("wide_ratio") * n:
            self.derive("wide_range", True, 1.0)

    @rule(
        "SORT-D04", "derivation",
        Derived(name="key_range_width", value=MATCH.k),
        Answer(q="sort_size", v=UNKNOWN),
        conditions="Key range width known, item count unknown.",
        conclusion="Derive compact_range with low certainty when the absolute range is small.",
        explanation="Without an item count, only a small absolute range weakly suggests compactness.",
        sources=H,
    )
    def d_compact_no_count(self, k: int) -> None:
        if k <= self.module.h("compact_absolute_max"):
            self.derive("compact_range", True, 0.4)

    @rule(
        "SORT-D05", "derivation",
        Derived(name="key_range_width", value=MATCH.k),
        conditions="Key range width known.",
        conclusion="Derive the number of base-256 radix passes d = ceil(log2(k) / 8).",
        explanation="Number of LSD radix passes needed for the key width.",
        status="sourced", sources=("CLRS4",),
    )
    def d_radix_passes(self, k: int) -> None:
        passes = max(1, math.ceil(math.log2(max(k, 2)) / 8))
        self.derive("radix_passes", passes)

    @rule(
        "SORT-D06", "derivation",
        Answer(q="sort_preserve", v="preserve"),
        conditions="The original data must stay untouched.",
        conclusion="Derive copy_required: sorting needs an O(n) copy first.",
        explanation="Preserving the original means sorting a copy.",
        status="sourced", sources=("CLRS4",),
    )
    def d_copy(self) -> None:
        self.derive("copy_required", True)

    # ----------------------------------------------------------- validation
    @rule(
        "SORT-V01", "validation",
        Derived(name="copy_required", value=True),
        Answer(q="sort_memory", v="minimal"),
        conditions="Original must be preserved AND extra memory must be minimal.",
        conclusion="Report a requirements conflict.",
        explanation=(
            "Keeping the original untouched means sorting a copy of all n items, which needs O(n) "
            "extra memory, but you allow only O(1) or O(log n) extra memory."
        ),
        status="sourced", sources=("CLRS4",),
    )
    def v_copy_vs_memory(self) -> None:
        self.conflict(relax=("sort_preserve", "sort_memory"))

    @rule(
        "SORT-V02", "validation",
        Answer(q="sort_fits_memory", v="no"),
        conditions="Data does not fit in main memory.",
        conclusion="Report the request as outside this module's scope.",
        explanation="The data does not fit in memory, and every candidate in this module is an in-memory sort.",
        status="sourced", sources=("KNUTH3",),
    )
    def v_external(self) -> None:
        self.unsupported(
            advice=(
                "External merge sort",
                "Sort chunks that fit in memory, save each sorted chunk to disk, then merge the chunks. Databases (ORDER BY) and tools such as GNU sort do this for you.",
                "If the data lives in a database, let the database sort it with an index or ORDER BY.",
            ),
            steps=(
                "Use an external merge sort: sort memory-sized chunks, write them out, then k-way merge the runs.",
                "If the data is in a database, let the database sort it (ORDER BY), ideally with a suitable index.",
                "Command-line tools such as GNU sort already implement external sorting.",
            )
        )

    # ----------------------------------------------------------- exclusions
    @rule(
        "SORT-E01", "exclusion",
        Answer(q="sort_stability", v="required"),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="stable", value=False),
        conditions="Stability required AND candidate is unstable.",
        conclusion="Exclude the candidate.",
        explanation="{name} is not stable in its documented variant, but you require a stable sort.",
        status="sourced", sources=("CLRS4", "SEDGEWICK4"),
    )
    def e_stability(self, c: str) -> None:
        self.exclude(c)

    @rule(
        "SORT-E02", "exclusion",
        Answer(q="sort_worst_case", v="required"),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="worst_nlogn", value=False),
        conditions="Worst-case O(n log n) required AND candidate can be quadratic.",
        conclusion="Exclude the candidate.",
        explanation="{name} can take O(n^2) time in the worst case, but you require a worst-case guarantee.",
        status="sourced", sources=("CLRS4",),
    )
    def e_worst_case(self, c: str) -> None:
        self.exclude(c)

    @rule(
        "SORT-E03", "exclusion",
        Answer(q="sort_memory", v="minimal"),
        Answer(q="sort_structure", v="array"),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="aux", value=HEAVY_AUX),
        conditions="Minimal extra memory AND array data AND candidate needs O(n) or more auxiliary memory.",
        conclusion="Exclude the candidate.",
        explanation="{name} needs O(n) or more extra memory on arrays, but you allow only O(1) or O(log n).",
        status="sourced", sources=("CLRS4", "CPY-LISTSORT"),
    )
    def e_memory_array(self, c: str) -> None:
        self.exclude(c)

    @rule(
        "SORT-E04", "exclusion",
        Answer(q="sort_memory", v="minimal"),
        Answer(q="sort_structure", v=P(lambda v: v in ("linked_list", UNKNOWN))),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="aux", value=HEAVY_AUX),
        NOT(Prop(cand=MATCH.c, key="list_low_memory", value=True)),
        conditions="Minimal extra memory AND candidate needs O(n)+ memory in every documented variant.",
        conclusion="Exclude the candidate.",
        explanation="{name} needs O(n) or more extra memory, but you allow only O(1) or O(log n).",
        status="sourced", sources=("CLRS4",),
    )
    def e_memory_any(self, c: str) -> None:
        self.exclude(c)

    @rule(
        "SORT-E05", "exclusion",
        Answer(q="sort_key_type", v=NON_INTEGER_KEYS),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="requires_integer_keys", value=True),
        conditions="Keys are not integers AND candidate requires integer keys.",
        conclusion="Exclude the candidate.",
        explanation="{name} (documented variant) works only on integer keys.",
        status="sourced", sources=("CLRS4",),
    )
    def e_key_type(self, c: str) -> None:
        self.exclude(c)

    @rule(
        "SORT-E06", "exclusion",
        Answer(q="sort_structure", v="linked_list"),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="needs_random_access", value=True),
        conditions="Data is a linked list AND candidate needs random access.",
        conclusion="Exclude the candidate.",
        explanation="{name} needs constant-time random access, which a linked list does not provide.",
        status="sourced", sources=("CLRS4", "SEDGEWICK4"),
    )
    def e_random_access(self, c: str) -> None:
        self.exclude(c)

    @rule(
        "SORT-E07", "exclusion",
        Answer(q="sort_memory", v="linear"),
        Derived(name="key_range_width", value=MATCH.k),
        Answer(q="sort_size", v=MATCH.n & NUM),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="aux", value="range"),
        conditions="Extra memory limited to O(n) AND candidate needs O(n + k) with k > n.",
        conclusion="Exclude the candidate when the key range exceeds the item count.",
        explanation="{name} needs a count array of {k} entries, more than the one-copy (O(n)) memory you allow.",
        status="sourced", sources=("CLRS4",),
    )
    def e_count_array(self, k: int, n: float, c: str) -> None:
        if k > n:
            self.exclude(c, k=f"{k:,}")

    @rule(
        "SORT-E08", "exclusion",
        Answer(q="sort_worst_case", v="required"),
        Derived(name="key_range_width", value=MATCH.k),
        Answer(q="sort_size", v=MATCH.n & NUM),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="aux", value="range"),
        conditions="Worst-case O(n log n) required AND key range k exceeds n log n, for range-dependent sorts.",
        conclusion="Exclude the candidate.",
        explanation="{name} takes O(n + k) time; with k = {k} and n = {n} that is worse than the O(n log n) guarantee you require.",
        status="sourced", sources=("CLRS4",),
    )
    def e_count_worst_case(self, k: int, n: float, c: str) -> None:
        size = max(float(n), 2.0)
        if k > size * math.log2(size):
            self.exclude(c, k=f"{k:,}", n=f"{int(n):,}")

    @rule(
        "SORT-E09", "exclusion",
        Derived(name="key_range_width", value=MATCH.k),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="aux", value="range"),
        conditions="Key range wider than a practical count-array size.",
        conclusion="Exclude the candidate as infeasible.",
        explanation="{name} would need a count array of {k} entries, which is not practical to allocate.",
        sources=("CLRS4",) + H,
    )
    def e_count_infeasible(self, k: int, c: str) -> None:
        if k > self.module.h("count_array_max"):
            self.exclude(c, k=f"{k:,}")

    # ----------------------------------------- conditions (unknown essentials)
    @rule(
        "SORT-C09", "condition",
        Answer(q="sort_memory", v="linear"),
        Derived(name="key_range_width", value=MATCH.k),
        Answer(q="sort_size", v=UNKNOWN),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="aux", value="range"),
        conditions="Memory limited to O(n) AND item count unknown, for range-dependent sorts.",
        conclusion="Candidate is conditional on the key range not exceeding the item count.",
        explanation="{name} needs a count array of {k} entries; it fits your O(n) memory limit only if you have at least that many items.",
        status="sourced", sources=("CLRS4",),
    )
    def c_count_memory(self, k: int, c: str) -> None:
        self.condition(c, "sort_size", k=f"{k:,}")

    @rule(
        "SORT-C10", "condition",
        Answer(q="sort_worst_case", v="required"),
        Derived(name="key_range_width", value=MATCH.k),
        Answer(q="sort_size", v=UNKNOWN),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="aux", value="range"),
        conditions="Worst-case guarantee required AND item count unknown, for range-dependent sorts.",
        conclusion="Candidate is conditional on k not exceeding n log n.",
        explanation="{name} takes O(n + k) time, which meets the O(n log n) guarantee only if the key range is not much larger than n log n.",
        status="sourced", sources=("CLRS4",),
    )
    def c_count_worst(self, k: int, c: str) -> None:
        self.condition(c, "sort_size")

    @rule(
        "SORT-C01", "condition",
        Answer(q="sort_stability", v=UNKNOWN),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="stable", value=False),
        conditions="Stability requirement unknown AND candidate is unstable.",
        conclusion="Candidate is conditional on stability not being required.",
        explanation="{name} is suitable only if equal keys need not keep their original order.",
        status="sourced", sources=("CLRS4",),
    )
    def c_stability(self, c: str) -> None:
        self.condition(c, "sort_stability")

    @rule(
        "SORT-C02", "condition",
        Answer(q="sort_worst_case", v=UNKNOWN),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="worst_nlogn", value=False),
        conditions="Worst-case requirement unknown AND candidate can be quadratic.",
        conclusion="Candidate is conditional on no worst-case guarantee being needed.",
        explanation="{name} is suitable only if an occasional O(n^2) run is acceptable.",
        status="sourced", sources=("CLRS4",),
    )
    def c_worst_case(self, c: str) -> None:
        self.condition(c, "sort_worst_case")

    @rule(
        "SORT-C03", "condition",
        Answer(q="sort_memory", v=UNKNOWN),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="aux", value=HEAVY_AUX),
        conditions="Memory allowance unknown AND candidate needs O(n) or more extra memory.",
        conclusion="Candidate is conditional on O(n) extra memory being available.",
        explanation="{name} is suitable only if O(n) or more extra memory is acceptable.",
        status="sourced", sources=("CLRS4",),
    )
    def c_memory(self, c: str) -> None:
        self.condition(c, "sort_memory")

    @rule(
        "SORT-C04", "condition",
        Answer(q="sort_memory", v="minimal"),
        Answer(q="sort_structure", v=UNKNOWN),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="list_low_memory", value=True),
        conditions="Minimal memory AND storage unknown AND candidate is low-memory only on linked lists.",
        conclusion="Candidate is conditional on the data being a linked list.",
        explanation="{name} meets your memory limit only on a linked list; on an array it needs O(n) extra memory.",
        status="sourced", sources=("CLRS4", "SEDGEWICK4"),
    )
    def c_memory_structure(self, c: str) -> None:
        self.condition(c, "sort_structure")

    @rule(
        "SORT-C05", "condition",
        Answer(q="sort_key_type", v=UNKNOWN),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="requires_integer_keys", value=True),
        conditions="Key type unknown AND candidate requires integer keys.",
        conclusion="Candidate is conditional on the keys being integers.",
        explanation="{name} is usable only if the keys are integers.",
        status="sourced", sources=("CLRS4",),
    )
    def c_key_type(self, c: str) -> None:
        self.condition(c, "sort_key_type")

    @rule(
        "SORT-C06", "condition",
        Answer(q="sort_key_type", v="integers"),
        Answer(q="sort_key_range", v=UNKNOWN),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="requires_known_range", value=True),
        conditions="Integer keys AND key range unknown AND candidate needs a known range.",
        conclusion="Candidate is conditional on a known, bounded key range.",
        explanation="{name} needs the minimum and maximum key values to size its count array.",
        status="sourced", sources=("CLRS4",),
    )
    def c_key_range(self, c: str) -> None:
        self.condition(c, "sort_key_range")

    @rule(
        "SORT-C07", "condition",
        Answer(q="sort_structure", v=UNKNOWN),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="needs_random_access", value=True),
        conditions="Storage unknown AND candidate needs random access.",
        conclusion="Candidate is conditional on array (random-access) storage.",
        explanation="{name} is usable only if the data supports constant-time random access (an array).",
        status="sourced", sources=("CLRS4",),
    )
    def c_structure(self, c: str) -> None:
        self.condition(c, "sort_structure")

    @rule(
        "SORT-C08", "condition",
        Answer(q="sort_fits_memory", v=UNKNOWN),
        Candidate(id=MATCH.c),
        conditions="Unknown whether data fits in memory.",
        conclusion="Every candidate is conditional on the data fitting in memory.",
        explanation="{name} is an in-memory sort, so it applies only if the data fits in RAM.",
        status="sourced", sources=("KNUTH3",),
    )
    def c_fits_memory(self, c: str) -> None:
        self.condition(c, "sort_fits_memory")

    # ---------------------------------------------------------- suitability
    @rule(
        "SORT-S18", "suitability",
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="everyday_default", value=MATCH.s),
        conditions="Always; candidate has an everyday-default rating.",
        conclusion="Give dependable general-purpose choices a small head start.",
        explanation="{name} is a dependable everyday choice.",
        weight=0.35, dim="everyday", sources=H,
    )
    def s_everyday_default(self, c: str, s: float) -> None:
        # Small weight in its own dimension: it only decides when your answers do not.
        self.support(c, factor=s)

    @rule(
        "SORT-S19", "suitability",
        Candidate(id=MATCH.c & P(lambda c: c in ("selection_sort", "bubble_sort"))),
        conditions="Selection or bubble sort.",
        conclusion="Weigh against it: insertion sort is the better simple quadratic sort.",
        explanation="{name} is as simple as insertion sort but slower in practice, so it is mainly useful for teaching.",
        weight=-0.4, dim="simple_quadratic", sources=("KNUTH3", "SEDGEWICK4") + H,
    )
    def s_teaching_sorts(self, c: str) -> None:
        self.support(c)

    @rule(
        "SORT-S01", "suitability",
        Answer(q="sort_order", v="nearly_sorted"),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="adaptive", value=True),
        conditions="Data mostly sorted AND candidate exploits existing order.",
        conclusion="Support the candidate.",
        explanation="Your data is mostly sorted and {name} runs faster on partly ordered input.",
        weight=0.6, dim="order", sources=("CLRS4", "CPY-LISTSORT"),
    )
    def s_nearly_sorted(self, c: str) -> None:
        self.support(c)

    @rule(
        "SORT-S02", "suitability",
        Answer(q="sort_order", v="nearly_sorted"),
        Derived(name="size", value="large"),
        Candidate(id="insertion_sort"),
        conditions="Mostly sorted AND large input, for insertion sort.",
        conclusion="Weigh against insertion sort.",
        explanation="'Mostly sorted' does not bound the number of inversions; on a large input even a small fraction of misplaced items can make insertion sort slow.",
        weight=-0.5, dim="order", sources=("CLRS4",) + H,
    )
    def s_nearly_sorted_large(self) -> None:
        self.support("insertion_sort")

    @rule(
        "SORT-S03", "suitability",
        Answer(q="sort_order", v="reversed"),
        Candidate(id="timsort"),
        conditions="Data mostly reversed, for Timsort.",
        conclusion="Support Timsort.",
        explanation="Timsort detects descending runs and reverses them in place (keeping the sort stable), so reversed input is cheap.",
        weight=0.6, dim="order", status="sourced", sources=("CPY-LISTSORT",),
    )
    def s_reversed_timsort(self) -> None:
        self.support("timsort")

    @rule(
        "SORT-S04", "suitability",
        Answer(q="sort_order", v="reversed"),
        Candidate(id="insertion_sort"),
        conditions="Data mostly reversed, for insertion sort.",
        conclusion="Weigh against insertion sort.",
        explanation="Reverse-ordered input is insertion sort's worst case (every pair is an inversion).",
        weight=-0.7, dim="order", status="sourced", sources=("CLRS4",),
    )
    def s_reversed_insertion(self) -> None:
        self.support("insertion_sort")

    @rule(
        "SORT-S05", "suitability",
        Derived(name="size", value="small"),
        Candidate(id="insertion_sort"),
        conditions="Small input, for insertion sort.",
        conclusion="Support insertion sort.",
        explanation="For a small input, insertion sort's low overhead outweighs its O(n^2) growth.",
        weight=0.6, dim="size", sources=("CPY-LISTSORT",) + H,
    )
    def s_small(self) -> None:
        self.support("insertion_sort")

    @rule(
        "SORT-S06", "suitability",
        Derived(name="size", value="large"),
        Candidate(id=MATCH.c & QUADRATIC),
        conditions="Large input, for insertion sort.",
        conclusion="Weigh strongly against insertion sort.",
        explanation="For a large input, {name}'s O(n^2) growth is likely to dominate.",
        weight=-0.9, dim="size", sources=("CLRS4",) + H,
    )
    def s_large_insertion(self, c: str) -> None:
        self.support(c)

    @rule(
        "SORT-S07", "suitability",
        Derived(name="size", value="large"),
        Candidate(id=MATCH.c & GENERAL_NLOGN),
        conditions="Large input, for O(n log n) comparison sorts.",
        conclusion="Support the candidate.",
        explanation="{name} scales as O(n log n), which suits a large input.",
        weight=0.3, dim="size", sources=("CLRS4",) + H,
    )
    def s_large_nlogn(self, c: str) -> None:
        self.support(c)

    @rule(
        "SORT-S08", "suitability",
        Derived(name="compact_range", value=True),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="requires_integer_keys", value=True),
        conditions="Key range compact relative to the item count, for integer sorts.",
        conclusion="Support counting sort strongly and radix sort moderately.",
        explanation="Your key range is compact, so {name} runs in close to linear time.",
        weight=0.8, dim="key_range", sources=("CLRS4",) + H,
    )
    def s_compact(self, c: str) -> None:
        self.support(c, factor=1.0 if c == "counting_sort" else 0.4)

    @rule(
        "SORT-S09", "suitability",
        Derived(name="wide_range", value=True),
        Candidate(id="counting_sort"),
        conditions="Key range much wider than the item count, for counting sort.",
        conclusion="Weigh against counting sort.",
        explanation="Your key range is much larger than the item count, so counting sort's count array dominates time and memory.",
        weight=-0.7, dim="key_range", sources=("CLRS4",) + H,
    )
    def s_wide(self) -> None:
        self.support("counting_sort")

    @rule(
        "SORT-S10", "suitability",
        Derived(name="radix_passes", value=MATCH.d),
        Derived(name="size", value="large"),
        Candidate(id="radix_sort"),
        conditions="Large input AND key width needs few radix passes.",
        conclusion="Support radix sort when passes <= 4; weigh against it when passes > 8.",
        explanation="Your keys need {d} radix pass(es) over a large input.",
        weight=0.4, dim="key_range", sources=("CLRS4",) + H,
    )
    def s_radix_passes(self, d: int) -> None:
        if d <= 4:
            self.support("radix_sort", d=d)
        elif d > 8:
            self.support("radix_sort", factor=-1.0, d=d)

    @rule(
        "SORT-S11", "suitability",
        Answer(q="sort_priority", v="simplicity"),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="simplicity", value=MATCH.s),
        conditions="Simplicity preferred; candidate has an implementation-simplicity rating.",
        conclusion="Adjust support by the candidate's simplicity rating (from algorithms.json).",
        explanation="You prefer simple implementations; {name} has a simplicity rating of {s:+.1f}.",
        weight=1.0, dim="priority", sources=H,
    )
    def s_simplicity(self, c: str, s: float) -> None:
        self.support(c, factor=s, s=s)

    @rule(
        "SORT-S12", "suitability",
        Answer(q="sort_priority", v="speed"),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="typical_speed", value=MATCH.s),
        conditions="Typical speed preferred; candidate has a typical-speed rating.",
        conclusion="Adjust support by the candidate's typical-speed rating (from algorithms.json).",
        explanation="You prefer fast typical performance; {name} has a typical-speed rating of {s:+.1f} for general in-memory inputs.",
        weight=1.0, dim="priority", sources=("SEDGEWICK4",) + H,
    )
    def s_speed(self, c: str, s: float) -> None:
        self.support(c, factor=s, s=s)

    @rule(
        "SORT-S13", "suitability",
        Answer(q="sort_priority", v="library"),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="library", value=True),
        conditions="A library sort is acceptable AND candidate is a mainstream built-in sort.",
        conclusion="Support the candidate.",
        explanation="{name} is the built-in sort of Python (list.sort, sorted) and the basis of Java's object-array sort, so you can use it without writing it.",
        weight=0.7, dim="priority", sources=("PY-SORTING", "JAVA-ARRAYS") + H,
    )
    def s_library(self, c: str) -> None:
        self.support(c)

    @rule(
        "SORT-S14", "suitability",
        Answer(q="sort_worst_case", v="preferred"),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="worst_nlogn", value=MATCH.w),
        conditions="Worst-case guarantee preferred (not required).",
        conclusion="Support guaranteed candidates; weigh against quadratic ones.",
        explanation="You prefer a worst-case guarantee; {name} {verdict}.",
        weight=0.3, dim="worst_case", sources=("CLRS4",) + H,
    )
    def s_worst_preferred(self, c: str, w: bool) -> None:
        self.support(c, factor=1.0 if w else -1.0, verdict="has one" if w else "can become quadratic")

    @rule(
        "SORT-S15", "suitability",
        Answer(q="sort_stability", v="preferred"),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="stable", value=MATCH.st),
        conditions="Stability preferred (not required).",
        conclusion="Support stable candidates; weigh against unstable ones.",
        explanation="You prefer stability; {name} is {verdict}.",
        weight=0.3, dim="stability", sources=("CLRS4",) + H,
    )
    def s_stability_preferred(self, c: str, st: bool) -> None:
        self.support(c, factor=1.0 if st else -1.0, verdict="stable" if st else "not stable")

    @rule(
        "SORT-S16", "suitability",
        Answer(q="sort_memory", v="minimal"),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="aux", value="constant"),
        conditions="Minimal memory AND candidate uses O(1) auxiliary memory.",
        conclusion="Support the candidate.",
        explanation="{name} sorts with O(1) extra memory, comfortably inside your limit.",
        weight=0.3, dim="memory", sources=("CLRS4",) + H,
    )
    def s_constant_memory(self, c: str) -> None:
        self.support(c)

    @rule(
        "SORT-S17", "suitability",
        Answer(q="sort_structure", v="linked_list"),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="list_low_memory", value=True),
        conditions="Data is a linked list AND candidate relinks nodes efficiently.",
        conclusion="Support the candidate.",
        explanation="{name} works naturally on linked lists by relinking nodes, without an O(n) buffer.",
        weight=0.6, dim="structure", sources=("SEDGEWICK4",) + H,
    )
    def s_linked_list(self, c: str) -> None:
        self.support(c)

    # ---------------------------------------------------------- explanation
    @rule(
        "SORT-X01", "explanation",
        Derived(name="negative_keys", value=MATCH.low),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="requires_integer_keys", value=True),
        conditions="Some keys are negative, for integer sorts.",
        conclusion="Add an implementation note.",
        explanation="Your keys go below zero: subtract the minimum key ({low}) before indexing, and add it back afterwards.",
        status="sourced", sources=("CLRS4",),
    )
    def x_negative_keys(self, low: int, c: str) -> None:
        self.note(c, low=low)

    @rule(
        "SORT-X02", "explanation",
        Derived(name="copy_required", value=True),
        conditions="Original must be preserved.",
        conclusion="Add a note that copying costs O(n) whichever algorithm is chosen.",
        explanation="Because the original must stay untouched, you will sort a copy: that costs O(n) time and memory on top of the algorithm's own auxiliary memory. Being 'in place' does not avoid this.",
        status="sourced", sources=("CLRS4",),
    )
    def x_copy(self) -> None:
        self.note()

    @rule(
        "SORT-X03", "explanation",
        Answer(q="sort_order", v=P(lambda v: v in ("nearly_sorted", "reversed"))),
        Candidate(id="quicksort"),
        conditions="Input already ordered or reversed, for quicksort.",
        conclusion="Add a pivot-choice warning.",
        explanation="Use a random (or median-of-three) pivot or introsort: a fixed first- or last-element pivot makes quicksort quadratic on ordered or reversed input.",
        status="sourced", sources=("CLRS4", "MUSSER1997"),
    )
    def x_pivot(self) -> None:
        self.note("quicksort")

    @rule(
        "SORT-X04", "explanation",
        Answer(q="sort_key_type", v="decimals"),
        conditions="Decimal keys.",
        conclusion="Explain why the integer sorts are out of scope.",
        explanation="Counting and radix sort are modelled here for integer keys only. Radix sorts for floating-point keys exist (using bit transforms) but are not covered by this knowledge base.",
        status="sourced", sources=("KNUTH3",),
    )
    def x_decimals(self) -> None:
        self.note()

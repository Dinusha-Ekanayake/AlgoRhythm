"""Searching knowledge module: Experta rules.

The objective is established first (SRCH-E00 removes algorithms that solve a
different problem), then correctness conditions, then suitability.
"""

from __future__ import annotations

from app.engine.base import UNKNOWN, ConsultationEngine
from app.engine.compat import MATCH, NOT, TEST, P
from app.engine.facts import Answer, Candidate, Derived, Prop
from app.engine.registry import rule

NUM = P(lambda v: isinstance(v, (int, float)) and not isinstance(v, bool))
H = ("ALGORHYTHM-HEURISTIC",)
GRAPH = P(lambda v: v in ("exploration", "shortest_path"))
NOT_SORTED = P(lambda v: v in ("unsorted", UNKNOWN))
WEIGHTED_OR_UNKNOWN = P(lambda v: v in ("weighted", UNKNOWN))
NON_NEGATIVE_METHODS = P(lambda c: c in ("dijkstra", "astar", "ucs"))
SINGLE_SOURCE_METHODS = P(lambda c: c in ("bfs", "dijkstra", "bellman_ford"))


class SearchingEngine(ConsultationEngine):
    category = "searching"

    # ------------------------------------------------------------ questions
    @rule(
        "SRCH-Q01", "question",
        conditions="A searching consultation has started.",
        conclusion="Ask for the objective.",
        explanation="Different goals need completely different methods, so the goal comes first.",
        status="sourced", sources=("NX-SP",),
    )
    def q_objective(self) -> None:
        self.ask("search_objective")

    @rule(
        "SRCH-Q10", "question",
        Answer(q="search_objective", v="shortest_path"),
        Answer(q="graph_pairs", v="all_pairs"),
        conditions="Routes needed between every pair of places.",
        conclusion="Ask about connectedness and memory.",
        explanation="Routes between every pair",
        status="sourced", sources=("FLOYD1962", "CLRS4"),
    )
    def q_all_pairs(self) -> None:
        self.ask("graph_density", reason="When most places connect to each other, one table-based method beats running a route search from every place.")
        self.ask("graph_memory", reason="Floyd-Warshall keeps a table with one entry for every pair of places, which needs a lot of memory.")

    @rule(
        "SRCH-Q11", "question",
        Answer(q="graph_heuristic", v=P(lambda v: v in ("consistent", "admissible", "inadmissible"))),
        conditions="A distance estimate is available.",
        conclusion="Ask whether the very best route is required.",
        explanation="With a distance estimate, fast methods can find a good route quickly if the very best one is not essential.",
        status="sourced", sources=("RN-AIMA4",),
    )
    def q_optimal(self) -> None:
        self.ask("graph_optimal")

    @rule(
        "SRCH-Q02", "question",
        Answer(q="search_objective", v="collection"),
        conditions="Objective: find an item in a collection.",
        conclusion="Ask about the collection.",
        explanation="Collection lookup",
        status="sourced", sources=("CLRS4",),
    )
    def q_collection(self) -> None:
        self.ask("coll_size", reason="Checking every item one by one is fine for small lists but slow for large ones.")
        self.ask("coll_sorted", reason="Binary search is only correct on data sorted by the key.")
        self.ask("coll_queries", reason="One-off lookups and repeated lookups favour different approaches.")

    @rule(
        "SRCH-Q03", "question",
        Answer(q="coll_sorted", v=NOT_SORTED),
        Answer(q="coll_queries", v=P(lambda v: v in ("repeated", UNKNOWN))),
        conditions="Collection not known to be sorted AND lookups may be repeated.",
        conclusion="Ask whether sorting once beforehand is allowed.",
        explanation="Putting the list in order once can make every later search much faster.",
        status="sourced", sources=("CLRS4",),
    )
    def q_preprocess(self) -> None:
        self.ask("coll_preprocess")

    @rule(
        "SRCH-Q04", "question",
        Answer(q="search_objective", v=GRAPH),
        conditions="Objective is a graph task.",
        conclusion="Ask about the graph.",
        explanation="Graph structure",
        status="sourced", sources=("CLRS4",),
    )
    def q_graph(self) -> None:
        self.ask("graph_size", reason="Some methods (Floyd-Warshall) become far too slow when there are many places.")

    @rule(
        "SRCH-Q05", "question",
        Answer(q="search_objective", v="exploration"),
        conditions="Objective: exploration.",
        conclusion="Ask what the exploration must deliver.",
        explanation="Breadth-first and depth-first search both visit everything reachable, but in a different order and with different uses.",
        status="sourced", sources=("CLRS4",),
    )
    def q_explore(self) -> None:
        self.ask("explore_need")

    @rule(
        "SRCH-Q06", "question",
        Answer(q="search_objective", v="shortest_path"),
        conditions="Objective: shortest paths.",
        conclusion="Ask about edge costs, required paths and optimality.",
        explanation="Shortest-path requirements",
        status="sourced", sources=("NX-SP",),
    )
    def q_paths(self) -> None:
        self.ask("graph_weighted", reason="Breadth-first search finds the shortest route only when every step costs the same.")
        self.ask("graph_pairs", reason="Single-pair, single-source and all-pairs problems need different algorithms.")

    @rule(
        "SRCH-Q07", "question",
        Answer(q="search_objective", v="shortest_path"),
        Answer(q="graph_weighted", v=WEIGHTED_OR_UNKNOWN),
        conditions="Shortest paths on a (possibly) weighted graph.",
        conclusion="Ask about negative costs.",
        explanation="Dijkstra's algorithm and A* can give wrong answers if any step gives something back.",
        status="sourced", sources=("CLRS4", "NX-SP"),
    )
    def q_negative(self) -> None:
        self.ask("graph_negative")

    @rule(
        "SRCH-Q08", "question",
        Answer(q="graph_negative", v="some"),
        conditions="Some edge costs are negative.",
        conclusion="Ask about negative cycles.",
        explanation="If a loop keeps gaining, there is no 'cheapest' route through it; the system must know.",
        status="sourced", sources=("CLRS4",),
    )
    def q_neg_cycle(self) -> None:
        self.ask("graph_neg_cycle")
        self.ask("graph_directed", reason="With two-way connections, a step that gives something back can be repeated forever.")

    @rule(
        "SRCH-Q09", "question",
        Answer(q="search_objective", v="shortest_path"),
        Answer(q="graph_pairs", v=P(lambda v: v in ("single_pair", UNKNOWN))),
        NOT(Answer(q="graph_negative", v="some")),
        conditions="A single destination (or unknown) AND no known negative costs.",
        conclusion="Ask about a heuristic.",
        explanation="A* can head straight for one destination if you can estimate how far it still is.",
        status="sourced", sources=("HART1968", "RN-AIMA4"),
    )
    def q_heuristic(self) -> None:
        self.ask("graph_heuristic")

    # ----------------------------------------------------------- objective
    @rule(
        "SRCH-E00", "exclusion",
        Answer(q="search_objective", v=MATCH.o),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="considered_for", value=MATCH.f),
        TEST(lambda o, f: o not in f),
        conditions="Candidate does not address the chosen objective.",
        conclusion="Remove the candidate from the consultation scope.",
        explanation="{name} solves a different problem from the one you described.",
        status="sourced", sources=("NX-SP", "CLRS4"),
    )
    def e_scope(self, c: str) -> None:
        self.exclude(c, scope=True)

    # ---------------------------------------------------------- derivations
    @rule(
        "SRCH-D01", "derivation",
        Answer(q="coll_sorted", v=NOT_SORTED),
        Answer(q="coll_queries", v="repeated"),
        Answer(q="coll_preprocess", v="allowed"),
        conditions="Not known to be sorted AND repeated lookups AND sorting once is allowed.",
        conclusion="Derive sort_first: sort once, then search.",
        explanation="Sorting once is allowed and pays off over repeated lookups.",
        status="sourced", sources=("CLRS4",),
    )
    def d_sort_first(self) -> None:
        self.derive("sort_first", True)

    @rule(
        "SRCH-D02", "derivation",
        Answer(q="coll_size", v=MATCH.n & NUM),
        conditions="Collection size known.",
        conclusion="Derive coll_size = small or large.",
        explanation="Collection size classified with provisional thresholds.",
        sources=H,
    )
    def d_coll_size(self, n: float) -> None:
        if n <= self.module.h("coll_small_max"):
            self.derive("coll_size", "small", 1.0)
        elif n >= self.module.h("coll_large_min"):
            self.derive("coll_size", "large", 1.0)

    @rule(
        "SRCH-D03", "derivation",
        Answer(q="graph_size", v=MATCH.n & NUM),
        conditions="Vertex count known.",
        conclusion="Derive graph_size = large (with certainty) for cubic-cost methods.",
        explanation="Vertex count classified with provisional thresholds.",
        sources=H,
    )
    def d_graph_size(self, n: float) -> None:
        if n >= self.module.h("graph_large"):
            self.derive("graph_size", "large", 1.0)
        elif n >= self.module.h("graph_large_borderline"):
            self.derive("graph_size", "large", 0.6)

    @rule(
        "SRCH-D04", "derivation",
        Answer(q="graph_directed", v="undirected"),
        Answer(q="graph_negative", v="some"),
        conditions="Undirected graph with a negative edge.",
        conclusion="Derive inherent_negative_cycle.",
        explanation="Traversing an undirected negative edge u-v and back v-u is a negative-cost cycle.",
        status="sourced", sources=("CLRS4",),
    )
    def d_inherent_cycle(self) -> None:
        self.derive("inherent_negative_cycle", True)

    # ----------------------------------------------------------- validation
    @rule(
        "SRCH-V01", "validation",
        Derived(name="inherent_negative_cycle", value=True),
        Answer(q="graph_neg_cycle", v="none"),
        conditions="Undirected graph with a negative edge, but 'no negative cycle' stated.",
        conclusion="Report a contradiction.",
        explanation=(
            "In an undirected graph a negative edge u-v forms the negative cycle u -> v -> u, "
            "so the graph cannot be free of negative cycles."
        ),
        status="sourced", sources=("CLRS4",),
    )
    def v_undirected_negative(self) -> None:
        self.conflict(relax=("graph_directed", "graph_negative", "graph_neg_cycle"))

    @rule(
        "SRCH-V02", "validation",
        Answer(q="search_objective", v="shortest_path"),
        Answer(q="graph_neg_cycle", v="present"),
        NOT(Derived(name="inherent_negative_cycle", value=True)),
        conditions="A negative cycle is reachable.",
        conclusion="Report that shortest paths through it are undefined.",
        explanation="A reachable negative cycle makes path costs unbounded below, so no shortest path exists to vertices reachable through it.",
        status="sourced", sources=("CLRS4", "BELLMAN1958"),
    )
    def v_negative_cycle(self) -> None:
        self._unbounded()

    @rule(
        "SRCH-V03", "validation",
        Answer(q="search_objective", v="shortest_path"),
        Derived(name="inherent_negative_cycle", value=True),
        NOT(Answer(q="graph_neg_cycle", v="none")),
        conditions="Undirected graph with a negative edge.",
        conclusion="Report that shortest walks are unbounded.",
        explanation="In an undirected graph a negative edge forms a negative cycle (u -> v -> u), so shortest walks are unbounded below.",
        status="sourced", sources=("CLRS4",),
    )
    def v_inherent(self) -> None:
        self._unbounded()

    def _unbounded(self) -> None:
        self.unsupported(
            advice=(
                "Bellman-Ford (to find the problem loop)",
                "No cheapest route exists while a loop keeps gaining, but Bellman-Ford finds and reports that loop, so you can fix the costs.",
                "Often the loop is a data error, such as a discount counted twice; once it is fixed, ask again for a normal recommendation.",
            ),
            steps=(
                "Run Bellman-Ford from your source: it reports a reachable negative cycle, which lets you show where the model breaks.",
                "Check the model: negative cycles often signal a data error (for example a discount counted twice).",
                "If you really need the cheapest path that does not repeat vertices, that is NP-hard in general and outside this module.",
            )
        )

    # ------------------------------------------------ collection eligibility
    @rule(
        "SRCH-E01", "exclusion",
        Answer(q="coll_sorted", v="unsorted"),
        Answer(q="coll_queries", v="one"),
        Candidate(id="binary_search"),
        conditions="Unsorted data AND a single lookup.",
        conclusion="Exclude binary search.",
        explanation="Binary search needs sorted data; sorting first (O(n log n)) costs more than one linear scan (O(n)).",
        status="sourced", sources=("CLRS4",),
    )
    def e_binary_single(self) -> None:
        self.exclude("binary_search")

    @rule(
        "SRCH-E02", "exclusion",
        Answer(q="coll_sorted", v="unsorted"),
        Answer(q="coll_preprocess", v="not_allowed"),
        Candidate(id="binary_search"),
        conditions="Data is unsorted AND it may not be sorted beforehand.",
        conclusion="Exclude binary search.",
        explanation="Binary search is only correct on sorted data, and you may not sort it first.",
        status="sourced", sources=("CLRS4",),
    )
    def e_binary_no_sort(self) -> None:
        self.exclude("binary_search")

    @rule(
        "SRCH-E03", "exclusion",
        Answer(q="coll_access", v="sequential"),
        Candidate(id="binary_search"),
        conditions="Sequential-only storage.",
        conclusion="Exclude binary search.",
        explanation="Binary search needs constant-time access to the middle item; with sequential access each probe costs O(n), so it loses its advantage.",
        status="sourced", sources=("CLRS4", "KNUTH3"),
    )
    def e_binary_access(self) -> None:
        self.exclude("binary_search")

    @rule(
        "SRCH-C01", "condition",
        Answer(q="coll_sorted", v=UNKNOWN),
        NOT(Derived(name="sort_first", value=True)),
        Candidate(id="binary_search"),
        conditions="Unknown whether the data is sorted (and no sort-first plan).",
        conclusion="Binary search is conditional on sorted data.",
        explanation="Binary search is correct only if the data is sorted by the search key.",
        status="sourced", sources=("CLRS4",),
    )
    def c_binary_sorted(self) -> None:
        self.condition("binary_search", "coll_sorted")

    @rule(
        "SRCH-C02", "condition",
        Answer(q="coll_sorted", v=NOT_SORTED),
        Answer(q="coll_preprocess", v=UNKNOWN),
        Candidate(id="binary_search"),
        conditions="Not known to be sorted AND unknown whether sorting first is allowed.",
        conclusion="Binary search is conditional on being allowed to sort first.",
        explanation="Binary search applies only if you can sort the data once before searching.",
        status="sourced", sources=("CLRS4",),
    )
    def c_binary_preprocess(self) -> None:
        self.condition("binary_search", "coll_preprocess")

    @rule(
        "SRCH-C03", "condition",
        Answer(q="coll_sorted", v="unsorted"),
        Answer(q="coll_queries", v=UNKNOWN),
        Candidate(id="binary_search"),
        conditions="Unsorted data AND unknown lookup frequency.",
        conclusion="Binary search is conditional on repeated lookups.",
        explanation="Sorting first pays off only if you search many times.",
        status="sourced", sources=("CLRS4",),
    )
    def c_binary_queries(self) -> None:
        self.condition("binary_search", "coll_queries")

    @rule(
        "SRCH-C04", "condition",
        Answer(q="coll_access", v=UNKNOWN),
        Candidate(id="binary_search"),
        conditions="Unknown whether storage supports random access.",
        conclusion="Binary search is conditional on random access.",
        explanation="Binary search is efficient only with constant-time random access (an array).",
        status="sourced", sources=("CLRS4",),
    )
    def c_binary_access(self) -> None:
        self.condition("binary_search", "coll_access")

    @rule(
        "SRCH-X01", "explanation",
        Derived(name="sort_first", value=True),
        Candidate(id="binary_search"),
        conditions="Sort-first plan derived.",
        conclusion="Recommend binary search as a two-step pipeline.",
        explanation="Pipeline",
        status="sourced", sources=("CLRS4",),
    )
    def x_sort_first(self) -> None:
        self.pipeline("binary_search", 1, "Sort the collection once by the search key (O(n log n)).")
        self.pipeline("binary_search", 2, "Answer each lookup with binary search (O(log n)).")

    # ----------------------------------------------- collection suitability
    @rule(
        "SRCH-S31", "suitability",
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
        "SRCH-E16", "exclusion",
        Answer(q="graph_pairs", v=P(lambda v: v in ("single_source", "all_pairs"))),
        Candidate(id="ucs"),
        conditions="Routes to every destination are needed.",
        conclusion="Exclude uniform-cost search.",
        explanation="Uniform-cost search stops at one destination; for routes to every destination, Dijkstra's algorithm is the same method run to completion.",
        status="sourced", sources=("RN-AIMA4",),
    )
    def e_ucs_target(self) -> None:
        self.exclude("ucs")

    @rule(
        "SRCH-C16", "condition",
        Answer(q="graph_pairs", v=UNKNOWN),
        Candidate(id="ucs"),
        conditions="Unknown which routes are needed.",
        conclusion="Uniform-cost search is conditional on a single destination.",
        explanation="Uniform-cost search applies when you need the route to one destination.",
        status="sourced", sources=("RN-AIMA4",),
    )
    def c_ucs_target(self) -> None:
        self.condition("ucs", "graph_pairs")

    @rule(
        "SRCH-E17", "exclusion",
        Answer(q="search_objective", v="shortest_path"),
        Answer(q="graph_weighted", v="weighted"),
        Candidate(id="iddfs"),
        conditions="Shortest paths with differing costs.",
        conclusion="Exclude iterative deepening.",
        explanation="Iterative deepening finds the fewest steps, not the lowest total cost, so it gives wrong answers when costs differ.",
        status="sourced", sources=("RN-AIMA4",),
    )
    def e_iddfs_weighted(self) -> None:
        self.exclude("iddfs")

    @rule(
        "SRCH-C17", "condition",
        Answer(q="search_objective", v="shortest_path"),
        Answer(q="graph_weighted", v=UNKNOWN),
        Candidate(id="iddfs"),
        conditions="Unknown whether costs differ.",
        conclusion="Iterative deepening is conditional on equal costs.",
        explanation="Iterative deepening gives shortest routes only if every step costs the same.",
        status="sourced", sources=("RN-AIMA4",),
    )
    def c_iddfs_weighted(self) -> None:
        self.condition("iddfs", "graph_weighted")

    @rule(
        "SRCH-S32", "suitability",
        Answer(q="graph_weighted", v="weighted"),
        Answer(q="graph_negative", v="none"),
        Answer(q="graph_pairs", v="single_pair"),
        Candidate(id="ucs"),
        conditions="One destination, non-negative costs.",
        conclusion="Support uniform-cost search.",
        explanation="You need the cheapest route to one destination: uniform-cost search stops as soon as it gets there.",
        weight=0.5, dim="target", sources=("RN-AIMA4",) + H, gates=("graph_pairs",),
    )
    def s_ucs_single(self) -> None:
        self.support("ucs")

    @rule(
        "SRCH-S33", "suitability",
        Answer(q="search_objective", v="shortest_path"),
        Answer(q="graph_weighted", v="unweighted"),
        Candidate(id=MATCH.c & P(lambda c: c in ("iddfs", "ucs"))),
        conditions="Every step costs the same.",
        conclusion="BFS does this job more directly.",
        explanation="Every step costs the same, so breadth-first search finds the same route with less work than {name}.",
        weight=-0.3, dim="weights", sources=("RN-AIMA4",) + H, gates=("search_objective",),
    )
    def s_unweighted_heavier(self, c: str) -> None:
        self.support(c)

    @rule(
        "SRCH-S34", "suitability",
        Derived(name="graph_size", value="large"),
        Candidate(id="iddfs"),
        conditions="Large graph.",
        conclusion="Support iterative deepening for its small memory use.",
        explanation="Your graph is large: iterative deepening needs memory only for the current path, unlike BFS's whole frontier.",
        weight=0.4, dim="memory", sources=("RN-AIMA4",) + H,
    )
    def s_iddfs_large(self) -> None:
        self.support("iddfs")

    @rule(
        "SRCH-S35", "suitability",
        Answer(q="graph_memory", v="limited"),
        Candidate(id="iddfs"),
        conditions="Memory is tight.",
        conclusion="Support iterative deepening.",
        explanation="Memory is tight: iterative deepening keeps only the current path in memory.",
        weight=0.6, dim="memory", sources=("RN-AIMA4",) + H,
    )
    def s_iddfs_memory(self) -> None:
        self.support("iddfs")

    @rule(
        "SRCH-S36", "suitability",
        Answer(q="explore_need", v="structure"),
        Candidate(id="iddfs"),
        conditions="Structural analysis needed.",
        conclusion="Weigh against iterative deepening.",
        explanation="Loops, dependency order and groups come from a single depth-first search; repeating it with depth limits adds nothing.",
        weight=-0.5, dim="exploration", sources=("CLRS4",) + H,
    )
    def s_iddfs_structure(self) -> None:
        self.support("iddfs")

    @rule(
        "SRCH-E18", "exclusion",
        Answer(q="graph_pairs", v=P(lambda v: v in ("single_source", "all_pairs"))),
        Candidate(id="greedy"),
        conditions="Routes to every destination are needed.",
        conclusion="Exclude greedy best-first search.",
        explanation="Greedy best-first search heads for one destination; it does not produce routes to every destination.",
        status="sourced", sources=("RN-AIMA4",),
    )
    def e_greedy_target(self) -> None:
        self.exclude("greedy")

    @rule(
        "SRCH-C18", "condition",
        Answer(q="graph_pairs", v=UNKNOWN),
        Candidate(id="greedy"),
        conditions="Unknown which routes are needed.",
        conclusion="Greedy best-first search is conditional on one destination.",
        explanation="Greedy best-first search applies when you need a route to one destination.",
        status="sourced", sources=("RN-AIMA4",),
    )
    def c_greedy_target(self) -> None:
        self.condition("greedy", "graph_pairs")

    @rule(
        "SRCH-E19", "exclusion",
        Answer(q="search_objective", v="shortest_path"),
        NOT(Answer(q="graph_heuristic", v=P(lambda v: v in ("consistent", "admissible", "inadmissible", UNKNOWN)))),
        Candidate(id="greedy"),
        conditions="No distance estimate is available.",
        conclusion="Exclude greedy best-first search.",
        explanation="Greedy best-first search is guided only by a distance estimate, and none is available.",
        status="sourced", sources=("RN-AIMA4",),
    )
    def e_greedy_estimate(self) -> None:
        self.exclude("greedy")

    @rule(
        "SRCH-C19", "condition",
        Answer(q="graph_heuristic", v=UNKNOWN),
        Candidate(id="greedy"),
        conditions="Unknown whether a distance estimate exists.",
        conclusion="Greedy best-first search is conditional on an estimate.",
        explanation="Greedy best-first search needs an estimate of the remaining distance.",
        status="sourced", sources=("RN-AIMA4",),
    )
    def c_greedy_estimate(self) -> None:
        self.condition("greedy", "graph_heuristic")

    @rule(
        "SRCH-E20", "exclusion",
        Answer(q="graph_optimal", v="required"),
        Candidate(id="greedy"),
        conditions="The best route is required.",
        conclusion="Exclude greedy best-first search.",
        explanation="Greedy best-first search does not guarantee the best route, and you need the best one.",
        status="sourced", sources=("RN-AIMA4",),
    )
    def e_greedy_optimal(self) -> None:
        self.exclude("greedy")

    @rule(
        "SRCH-C20", "condition",
        Answer(q="graph_optimal", v=UNKNOWN),
        Candidate(id="greedy"),
        conditions="Unknown whether the best route is required.",
        conclusion="Greedy best-first search is conditional on a good route being enough.",
        explanation="Greedy best-first search fits only if a good route, not necessarily the best, is enough.",
        status="sourced", sources=("RN-AIMA4",),
    )
    def c_greedy_optimal(self) -> None:
        self.condition("greedy", "graph_optimal")

    @rule(
        "SRCH-S37", "suitability",
        Answer(q="graph_optimal", v="not_required"),
        Answer(q="graph_heuristic", v=P(lambda v: v in ("consistent", "admissible", "inadmissible"))),
        Candidate(id="greedy"),
        conditions="A good route is enough and an estimate exists.",
        conclusion="Support greedy best-first search.",
        explanation="A good route is enough: greedy best-first search heads straight for the destination and is usually the fastest to find one.",
        weight=0.6, dim="speed_to_goal", sources=("RN-AIMA4",) + H,
    )
    def s_greedy_fast(self) -> None:
        self.support("greedy")

    @rule(
        "SRCH-S38", "suitability",
        Derived(name="graph_size", value="large"),
        Candidate(id="greedy"),
        conditions="Large graph.",
        conclusion="Support greedy best-first search on large graphs.",
        explanation="On a large map, greedy best-first search usually explores far fewer points than methods that guarantee the best route.",
        weight=0.3, dim="size", sources=("RN-AIMA4",) + H,
    )
    def s_greedy_large(self) -> None:
        self.support("greedy")

    @rule(
        "SRCH-S01", "suitability",
        Answer(q="coll_queries", v="one"),
        Candidate(id="linear_search"),
        conditions="A single lookup.",
        conclusion="Support linear search.",
        explanation="For a single lookup, one O(n) scan needs no preparation.",
        weight=0.6, dim="queries", sources=("CLRS4",) + H,
    )
    def s_linear_once(self) -> None:
        self.support("linear_search")

    @rule(
        "SRCH-S02", "suitability",
        Answer(q="coll_queries", v="repeated"),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="considered_for", value=P(lambda f: "collection" in f)),
        conditions="Repeated lookups.",
        conclusion="Support binary search; weigh against linear search.",
        explanation="You search repeatedly: {name} costs {cost} per lookup.",
        weight=0.6, dim="queries", sources=("CLRS4",) + H,
    )
    def s_repeated(self, c: str) -> None:
        if c == "binary_search":
            self.support(c, cost="O(log n)")
        else:
            self.support(c, factor=-0.5, cost="O(n)")

    @rule(
        "SRCH-S03", "suitability",
        Answer(q="coll_queries", v="one"),
        Answer(q="coll_sorted", v="sorted"),
        Candidate(id="binary_search"),
        conditions="A single lookup in already sorted data.",
        conclusion="Support binary search moderately.",
        explanation="The data is already sorted, so even a single lookup is O(log n) with binary search.",
        weight=0.4, dim="queries", sources=("CLRS4",) + H,
    )
    def s_binary_sorted_once(self) -> None:
        self.support("binary_search")

    @rule(
        "SRCH-S04", "suitability",
        Derived(name="coll_size", value="small"),
        Candidate(id="linear_search"),
        conditions="Small collection.",
        conclusion="Support linear search.",
        explanation="With so few items a linear scan is simple and its cost negligible.",
        weight=0.4, dim="size", sources=H,
    )
    def s_small(self) -> None:
        self.support("linear_search")

    @rule(
        "SRCH-S05", "suitability",
        Derived(name="coll_size", value="large"),
        Answer(q="coll_queries", v="repeated"),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="considered_for", value=P(lambda f: "collection" in f)),
        conditions="Large collection AND repeated lookups.",
        conclusion="Support binary search; weigh against linear search.",
        explanation="Large collection searched repeatedly: {verdict}.",
        weight=0.4, dim="size", sources=H, gates=('coll_queries',),
    )
    def s_large(self, c: str) -> None:
        if c == "binary_search":
            self.support(c, verdict="logarithmic lookups pay off")
        else:
            self.support(c, factor=-1.0, verdict="repeated O(n) scans add up")

    @rule(
        "SRCH-S06", "suitability",
        Answer(q="coll_match", v="boundary"),
        Candidate(id="binary_search"),
        conditions="Boundary or range lookups.",
        conclusion="Support binary search.",
        explanation="Binary search (lower-bound form) finds the first item >= x directly, which answers boundary and range queries.",
        weight=0.4, dim="match", sources=("CLRS4", "KNUTH3") + H,
    )
    def s_boundary(self) -> None:
        self.support("binary_search")

    @rule(
        "SRCH-X02", "explanation",
        Answer(q="coll_queries", v="repeated"),
        Answer(q="coll_match", v="exact"),
        conditions="Repeated exact-match lookups.",
        conclusion="Mention hash tables as an out-of-scope option.",
        explanation="For many exact-match lookups, a hash table (a set or dict) gives expected O(1) lookups. It is a data structure rather than a search algorithm, so it is outside this module's candidates.",
        status="sourced", sources=("CLRS4",),
    )
    def x_hash(self) -> None:
        self.note()

    # ------------------------------------------------------ graph: exploration
    @rule(
        "SRCH-S10", "suitability",
        Answer(q="explore_need", v="nearest_first"),
        Candidate(id="bfs"),
        conditions="Nearest-first exploration.",
        conclusion="Support BFS.",
        explanation="BFS visits nodes in order of their distance in edges from the start.",
        weight=0.7, dim="need", status="sourced", sources=("CLRS4",),
    )
    def s_bfs_levels(self) -> None:
        self.support("bfs")

    @rule(
        "SRCH-S11", "suitability",
        Answer(q="explore_need", v="structure"),
        Candidate(id="dfs"),
        conditions="Structural analysis (cycles, dependency order, components).",
        conclusion="Support DFS.",
        explanation="DFS discovery and finish times are the basis of cycle detection, topological sorting and strongly connected components.",
        weight=0.7, dim="need", status="sourced", sources=("CLRS4",),
    )
    def s_dfs_structure(self) -> None:
        self.support("dfs")

    @rule(
        "SRCH-S12", "suitability",
        Answer(q="explore_need", v="reachability"),
        Candidate(id=MATCH.c & P(lambda c: c in ("bfs", "dfs"))),
        conditions="Reachability only.",
        conclusion="Support BFS and DFS equally.",
        explanation="{name} finds every reachable node in O(V + E).",
        weight=0.4, dim="need", status="sourced", sources=("CLRS4",),
    )
    def s_reachability(self, c: str) -> None:
        self.support(c)

    @rule(
        "SRCH-X03", "explanation",
        Answer(q="search_objective", v="exploration"),
        Candidate(id="dfs"),
        conditions="Exploration with DFS.",
        conclusion="Warn about recursion depth.",
        explanation="On deep graphs use an explicit stack: recursive DFS can exceed the language's recursion limit.",
        status="sourced", sources=("SEDGEWICK4",),
    )
    def x_dfs_stack(self) -> None:
        self.note("dfs")

    # --------------------------------------------- graph: shortest-path rules
    @rule(
        "SRCH-E10", "exclusion",
        Answer(q="search_objective", v="shortest_path"),
        Candidate(id="dfs"),
        conditions="Shortest paths required.",
        conclusion="Exclude DFS.",
        explanation="DFS follows whichever branch it meets first; the path it finds carries no guarantee of being shortest.",
        status="sourced", sources=("CLRS4", "RN-AIMA4"),
    )
    def e_dfs(self) -> None:
        self.exclude("dfs")

    @rule(
        "SRCH-E11", "exclusion",
        Answer(q="search_objective", v="shortest_path"),
        Answer(q="graph_weighted", v="weighted"),
        Candidate(id="bfs"),
        conditions="Shortest paths with differing edge costs.",
        conclusion="Exclude BFS.",
        explanation="BFS minimises the number of edges, not the total cost, so it gives wrong answers when edge costs differ.",
        status="sourced", sources=("CLRS4", "NX-SP"),
    )
    def e_bfs_weighted(self) -> None:
        self.exclude("bfs")

    @rule(
        "SRCH-C10", "condition",
        Answer(q="search_objective", v="shortest_path"),
        Answer(q="graph_weighted", v=UNKNOWN),
        Candidate(id="bfs"),
        conditions="Unknown whether edge costs differ.",
        conclusion="BFS is conditional on equal edge costs.",
        explanation="BFS gives shortest paths only if every edge costs the same.",
        status="sourced", sources=("CLRS4",),
    )
    def c_bfs_weighted(self) -> None:
        self.condition("bfs", "graph_weighted")

    @rule(
        "SRCH-E12", "exclusion",
        Answer(q="graph_negative", v="some"),
        Candidate(id=MATCH.c & NON_NEGATIVE_METHODS),
        conditions="Some edge costs are negative.",
        conclusion="Exclude Dijkstra and A*.",
        explanation="Standard {name} assumes no negative edge costs; with them it can settle a vertex too early and return a wrong distance.",
        status="sourced", sources=("CLRS4", "NX-SP", "RN-AIMA4"),
    )
    def e_negative(self, c: str) -> None:
        self.exclude(c)

    @rule(
        "SRCH-C11", "condition",
        Answer(q="graph_negative", v=UNKNOWN),
        Candidate(id=MATCH.c & NON_NEGATIVE_METHODS),
        conditions="Unknown whether any edge cost is negative.",
        conclusion="Dijkstra and A* are conditional on non-negative costs.",
        explanation="{name} is correct only if no edge cost is negative.",
        status="sourced", sources=("CLRS4", "NX-SP"),
    )
    def c_negative(self, c: str) -> None:
        self.condition(c, "graph_negative")

    @rule(
        "SRCH-E13", "exclusion",
        Answer(q="graph_pairs", v=P(lambda v: v in ("single_source", "all_pairs"))),
        Candidate(id="astar"),
        conditions="Paths to every destination are needed.",
        conclusion="Exclude A*.",
        explanation="A* searches toward one destination; it does not produce paths to every destination.",
        status="sourced", sources=("HART1968", "RN-AIMA4"),
    )
    def e_astar_target(self) -> None:
        self.exclude("astar")

    @rule(
        "SRCH-C12", "condition",
        Answer(q="graph_pairs", v=UNKNOWN),
        Candidate(id="astar"),
        conditions="Unknown which paths are needed.",
        conclusion="A* is conditional on a single destination.",
        explanation="A* applies only when you search for one destination.",
        status="sourced", sources=("RN-AIMA4",),
    )
    def c_astar_target(self) -> None:
        self.condition("astar", "graph_pairs")

    @rule(
        "SRCH-E14", "exclusion",
        Answer(q="graph_heuristic", v="none"),
        Candidate(id="astar"),
        conditions="No heuristic available.",
        conclusion="Exclude A*.",
        explanation="A* needs a heuristic estimate; with h = 0 it does exactly what Dijkstra does.",
        status="sourced", sources=("RN-AIMA4",),
    )
    def e_astar_no_heuristic(self) -> None:
        self.exclude("astar")

    @rule(
        "SRCH-C13", "condition",
        Answer(q="graph_heuristic", v=UNKNOWN),
        Candidate(id="astar"),
        conditions="Unknown whether a suitable heuristic exists.",
        conclusion="A* is conditional on an admissible heuristic.",
        explanation="A* needs a heuristic, and it must be admissible (never overestimate) for a guaranteed shortest path.",
        status="sourced", sources=("RN-AIMA4", "HART1968"),
    )
    def c_astar_heuristic(self) -> None:
        self.condition("astar", "graph_heuristic")

    @rule(
        "SRCH-E15", "exclusion",
        Answer(q="graph_optimal", v="required"),
        Answer(q="graph_heuristic", v="inadmissible"),
        Candidate(id="astar"),
        conditions="Optimal path required AND heuristic may overestimate.",
        conclusion="Exclude A*.",
        explanation="With a heuristic that can overestimate, A* may return a path that is not shortest, but you require optimality.",
        status="sourced", sources=("RN-AIMA4", "HART1968"),
    )
    def e_astar_inadmissible(self) -> None:
        self.exclude("astar")

    @rule(
        "SRCH-C14", "condition",
        Answer(q="graph_optimal", v=UNKNOWN),
        Answer(q="graph_heuristic", v="inadmissible"),
        Candidate(id="astar"),
        conditions="Heuristic may overestimate AND unknown whether optimality is required.",
        conclusion="A* is conditional on a near-optimal path being acceptable.",
        explanation="With this heuristic A* is acceptable only if a path that may not be shortest is good enough.",
        status="sourced", sources=("RN-AIMA4",),
    )
    def c_astar_optimal(self) -> None:
        self.condition("astar", "graph_optimal")

    @rule(
        "SRCH-C15", "condition",
        Answer(q="graph_negative", v="some"),
        Answer(q="graph_directed", v=UNKNOWN),
        Candidate(id=MATCH.c & P(lambda c: c in ("bellman_ford", "floyd_warshall"))),
        conditions="Negative edge costs AND unknown whether edges are directed.",
        conclusion="Candidate is conditional on the graph being directed.",
        explanation="{name} applies only if the edges are one-way: in an undirected graph a negative edge is itself a negative cycle, and then no shortest path exists.",
        status="sourced", sources=("CLRS4",),
    )
    def c_directed(self, c: str) -> None:
        self.condition(c, "graph_directed")

    @rule(
        "SRCH-X10", "explanation",
        Answer(q="graph_heuristic", v="admissible"),
        Candidate(id="astar"),
        conditions="Admissible heuristic not known to be consistent.",
        conclusion="Add an implementation note.",
        explanation="With an admissible but inconsistent heuristic, graph-search A* must allow closed nodes to be reopened (or run as tree search) to keep its optimality guarantee.",
        status="sourced", sources=("RN-AIMA4",),
    )
    def x_admissible(self) -> None:
        self.note("astar")

    @rule(
        "SRCH-X11", "explanation",
        Answer(q="graph_pairs", v="all_pairs"),
        Candidate(id=MATCH.c & SINGLE_SOURCE_METHODS),
        conditions="All pairs needed, for single-source methods.",
        conclusion="Express the candidate as a run-once-per-source pipeline.",
        explanation="Pipeline",
        status="sourced", sources=("CLRS4", "NX-SP"),
    )
    def x_all_pairs_pipeline(self, c: str) -> None:
        self.pipeline(c, 1, f"Run {self.module.candidate(c).name} once from every vertex (V runs).")
        self.pipeline(c, 2, "Collect the V single-source results into an all-pairs table.")

    @rule(
        "SRCH-X12", "explanation",
        Answer(q="graph_neg_cycle", v=UNKNOWN),
        Candidate(id=MATCH.c & P(lambda c: c in ("bellman_ford", "floyd_warshall"))),
        conditions="Negative costs, negative-cycle status unknown.",
        conclusion="Explain that the algorithm detects the case rather than assuming it away.",
        explanation="You are unsure about negative cycles. {name} detects them, so if one exists it will report it instead of returning wrong distances.",
        status="sourced", sources=("CLRS4", "BELLMAN1958", "FLOYD1962"),
    )
    def x_detects_cycles(self, c: str) -> None:
        self.note(c)

    # ------------------------------------------- shortest-path suitability
    @rule(
        "SRCH-S20", "suitability",
        Answer(q="search_objective", v="shortest_path"),
        Answer(q="graph_weighted", v="unweighted"),
        Candidate(id=MATCH.c & P(lambda c: c in ("bfs", "dijkstra", "bellman_ford"))),
        conditions="Shortest paths with equal edge costs.",
        conclusion="Support BFS strongly; weigh against heavier weighted methods.",
        explanation="Every edge costs the same: {verdict}.",
        weight=0.8, dim="weights", sources=("CLRS4", "NX-SP") + H, gates=('search_objective',),
    )
    def s_unweighted(self, c: str) -> None:
        if c == "bfs":
            self.support(c, verdict="BFS finds fewest-edge (shortest) paths in O(V + E)")
        else:
            self.support(c, factor=-0.4, verdict=f"{self.module.candidate(c).name} works but adds unnecessary overhead")

    @rule(
        "SRCH-S21", "suitability",
        Answer(q="graph_weighted", v="weighted"),
        Answer(q="graph_negative", v="none"),
        Answer(q="graph_pairs", v=P(lambda v: v in ("single_pair", "single_source", UNKNOWN))),
        Candidate(id=MATCH.c & P(lambda c: c in ("dijkstra", "astar", "bellman_ford"))),
        conditions="Non-negative weighted shortest paths from one source.",
        conclusion="Support Dijkstra and A*; weigh against Bellman-Ford.",
        explanation="Costs are non-negative: {verdict}.",
        weight=0.7, dim="weights", sources=("CLRS4", "NX-SP") + H, gates=('graph_pairs',),
    )
    def s_nonnegative(self, c: str) -> None:
        if c == "bellman_ford":
            self.support(c, factor=-0.6, verdict="Bellman-Ford's O(VE) is only needed for negative costs")
        else:
            self.support(c, verdict=f"{self.module.candidate(c).name} is designed for exactly this case")

    @rule(
        "SRCH-S22", "suitability",
        Answer(q="graph_negative", v="some"),
        Answer(q="graph_pairs", v=P(lambda v: v in ("single_pair", "single_source", UNKNOWN))),
        Candidate(id="bellman_ford"),
        conditions="Negative costs, single source.",
        conclusion="Support Bellman-Ford.",
        explanation="Bellman-Ford handles negative costs from a single source and detects reachable negative cycles.",
        weight=0.7, dim="weights", sources=("BELLMAN1958", "CLRS4") + H, gates=('graph_pairs',),
    )
    def s_bellman_ford(self) -> None:
        self.support("bellman_ford")

    @rule(
        "SRCH-S23", "suitability",
        Answer(q="graph_pairs", v="all_pairs"),
        Candidate(id="floyd_warshall"),
        conditions="All pairs needed.",
        conclusion="Support Floyd-Warshall.",
        explanation="Floyd-Warshall computes all pairs directly in one triple loop, with negative costs allowed.",
        weight=0.6, dim="pairs", sources=("FLOYD1962", "CLRS4") + H,
    )
    def s_fw_all_pairs(self) -> None:
        self.support("floyd_warshall")

    @rule(
        "SRCH-S24", "suitability",
        Answer(q="graph_pairs", v=P(lambda v: v in ("single_pair", "single_source"))),
        Candidate(id="floyd_warshall"),
        conditions="One source only.",
        conclusion="Weigh strongly against Floyd-Warshall.",
        explanation="You need paths from one source, but Floyd-Warshall computes all V^2 pairs in O(V^3): an all-pairs method is not a substitute for a single-source run.",
        weight=-0.7, dim="pairs", status="sourced", sources=("CLRS4", "NX-SP"),
    )
    def s_fw_single(self) -> None:
        self.support("floyd_warshall")

    @rule(
        "SRCH-S25", "suitability",
        Answer(q="graph_pairs", v="all_pairs"),
        Answer(q="graph_density", v=MATCH.d & P(lambda v: v in ("sparse", "dense"))),
        Candidate(id=MATCH.c & P(lambda c: c in ("floyd_warshall", "dijkstra", "bfs"))),
        conditions="All pairs, with known density.",
        conclusion="Dense favours Floyd-Warshall; sparse favours repeated single-source runs.",
        explanation="For a {d} graph, {verdict}.",
        weight=0.6, dim="density", sources=("CLRS4",) + H, gates=('graph_pairs',),
    )
    def s_density(self, d: str, c: str) -> None:
        if c == "floyd_warshall":
            if d == "dense":
                self.support(c, factor=0.7, d=d, verdict="Floyd-Warshall's O(V^3) is competitive with V runs of a single-source method")
            else:
                self.support(c, factor=-0.4, d=d, verdict="V runs of a single-source method touch far fewer edges than Floyd-Warshall's O(V^3)")
        elif d == "sparse":
            self.support(c, d=d, verdict=f"running {self.module.candidate(c).name} from each vertex is efficient")

    @rule(
        "SRCH-S30", "suitability",
        Answer(q="graph_pairs", v="all_pairs"),
        Answer(q="graph_size", v=MATCH.n & NUM),
        Candidate(id="floyd_warshall"),
        conditions="All pairs on a small graph (at most 500 nodes).",
        conclusion="Support Floyd-Warshall.",
        explanation="With so few nodes Floyd-Warshall's V^3 work is small, and its triple loop is the simplest all-pairs method to implement correctly.",
        weight=0.7, dim="size", sources=("FLOYD1962",) + H, gates=('graph_pairs',),
    )
    def s_fw_small(self, n: float) -> None:
        if n <= self.module.h("graph_small_max"):
            self.support("floyd_warshall")

    @rule(
        "SRCH-S26", "suitability",
        Derived(name="graph_size", value="large"),
        Candidate(id="floyd_warshall"),
        conditions="Large graph.",
        conclusion="Weigh strongly against Floyd-Warshall.",
        explanation="Your graph is large: Floyd-Warshall's O(V^3) time and V x V matrix become impractical.",
        weight=-0.8, dim="size", sources=("CLRS4",) + H,
    )
    def s_fw_large(self) -> None:
        self.support("floyd_warshall")

    @rule(
        "SRCH-S27", "suitability",
        Answer(q="graph_memory", v="limited"),
        Candidate(id="floyd_warshall"),
        conditions="Memory is tight.",
        conclusion="Weigh against Floyd-Warshall.",
        explanation="Floyd-Warshall stores a V x V distance matrix.",
        weight=-0.5, dim="memory", sources=("CLRS4",) + H,
    )
    def s_fw_memory(self) -> None:
        self.support("floyd_warshall")

    @rule(
        "SRCH-S28", "suitability",
        Answer(q="graph_pairs", v="single_pair"),
        Answer(q="graph_heuristic", v=P(lambda v: v in ("consistent", "admissible"))),
        Candidate(id="astar"),
        conditions="One destination AND an admissible heuristic.",
        conclusion="Support A*.",
        explanation="With one destination and an admissible heuristic, A* keeps the optimality guarantee and usually explores fewer nodes than Dijkstra.",
        weight=0.5, dim="heuristic", sources=("HART1968", "RN-AIMA4") + H, gates=('graph_pairs',),
    )
    def s_astar(self) -> None:
        self.support("astar")

    @rule(
        "SRCH-S29", "suitability",
        Answer(q="graph_optimal", v="not_required"),
        Answer(q="graph_heuristic", v="inadmissible"),
        Candidate(id="astar"),
        conditions="Optimality not required AND heuristic may overestimate.",
        conclusion="Support A* as a fast approximate search.",
        explanation="Optimality is not required, so A* with an overestimating heuristic can trade path quality for speed.",
        weight=0.3, dim="heuristic", sources=("RN-AIMA4",) + H,
    )
    def s_astar_fast(self) -> None:
        self.support("astar")
        self.note("astar", text="Paths found with an overestimating heuristic may not be shortest.")

    @rule(
        "SRCH-X13", "explanation",
        Answer(q="search_objective", v="shortest_path"),
        conditions="Shortest-path objective.",
        conclusion="State the modelling limits of shortest-path selection.",
        explanation="A shortest-path algorithm finds the cheapest route on a fixed graph. It does not solve vehicle routing, delivery time windows, multi-vehicle fleet allocation or changing traffic.",
        status="sourced", sources=("NX-SP",),
    )
    def x_routing_limits(self) -> None:
        self.note()

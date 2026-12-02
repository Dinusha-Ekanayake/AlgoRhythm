# Knowledge sources and review status

The machine-readable source list is `backend/app/knowledge/common/sources.json`. Every rule and every algorithm entry cites sources by identifier, and `tests/test_knowledge_integrity.py` checks that each cited identifier exists.

## Knowledge categories

| Category | Where it lives | Status label |
|---|---|---|
| Sourced correctness conditions (for example, standard Dijkstra requires non-negative weights; binary search requires sorted data) | Exclusion and condition rules | `sourced` |
| Sourced implementation properties (stability, auxiliary memory, complexity **with assumptions and variant**) | `algorithms.json` (`props`, `complexity`, `variant`) | cited per entry |
| Provisional practical heuristics (size thresholds, rule weights, simplicity and speed ratings) | `module.json` `heuristics`, suitability rule weights, `algorithms.json` ratings | `provisional` |
| Expert-reviewed heuristics | none yet | `expert_reviewed` (unused) |

Current totals: **200 rules** (sorting 53, searching 83, machine learning 64), of which **69 are provisional**, and **46 algorithms** with **39 cited sources**. No rule is marked expert-reviewed, and a test enforces this until real reviews exist.

## Sources

| Id | Source |
|---|---|
| CLRS4 | Cormen, Leiserson, Rivest & Stein, *Introduction to Algorithms*, 4th ed., MIT Press, 2022 |
| KNUTH3 | Knuth, *The Art of Computer Programming, Vol. 3: Sorting and Searching*, 2nd ed., 1998 |
| SEDGEWICK4 | Sedgewick & Wayne, *Algorithms*, 4th ed., 2011 |
| MUSSER1997 | Musser, "Introspective sorting and selection algorithms", *Software: Practice and Experience* 27(8), 1997 |
| AUGER2018 | Auger, Jugé, Nicaud & Pivoteau, "On the worst-case complexity of TimSort", ESA 2018 |
| RN-AIMA4 | Russell & Norvig, *Artificial Intelligence: A Modern Approach*, 4th ed., 2020 |
| HART1968 | Hart, Nilsson & Raphael, "A formal basis for the heuristic determination of minimum cost paths", 1968 |
| DIJKSTRA1959 | Dijkstra, "A note on two problems in connexion with graphs", 1959 |
| BELLMAN1958 | Bellman, "On a routing problem", 1958 |
| FLOYD1962 | Floyd, "Algorithm 97: Shortest path", *CACM*, 1962 |
| GRINSZTAJN2022 | Grinsztajn, Oyallon & Varoquaux, "Why do tree-based models still outperform deep learning on typical tabular data?", NeurIPS 2022 Datasets and Benchmarks |
| ISLR2 | James, Witten, Hastie & Tibshirani, *An Introduction to Statistical Learning*, 2nd ed., 2021 |
| MYCIN-CF | Shortliffe & Buchanan, "A model of inexact reasoning in medicine", 1975 |
| PY-SORTING | <https://docs.python.org/3/howto/sorting.html> |
| CPY-LISTSORT | <https://github.com/python/cpython/blob/main/Objects/listsort.txt> |
| JAVA-ARRAYS | <https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/Arrays.html> |
| NX-SP | <https://networkx.org/documentation/stable/reference/algorithms/shortest_paths.html> |
| SKL-* | scikit-learn User Guide pages: supervised learning, linear models, SVM, trees, ensembles, Naive Bayes, neighbours, preprocessing, imputation, model selection, metrics, computational performance (URLs in `sources.json`) |
| EXPERTA-DOCS | <https://experta.readthedocs.io/en/latest/> |
| XGBOOST2016 | Chen & Guestrin, "XGBoost: A scalable tree boosting system", KDD 2016 |
| LIGHTGBM2017 | Ke et al., "LightGBM: A highly efficient gradient boosting decision tree", NeurIPS 2017 |
| CATBOOST2018 | Prokhorenkova et al., "CatBoost: unbiased boosting with categorical features", NeurIPS 2018 |
| HYNDMAN-FPP3 | Hyndman & Athanasopoulos, *Forecasting: Principles and Practice*, 3rd ed., 2021, <https://otexts.com/fpp3/> |
| TAYLOR2018 | Taylor & Letham, "Forecasting at scale" (Prophet), *The American Statistician*, 2018 |
| M5-2022 | Makridakis, Spiliotis & Assimakopoulos, "M5 accuracy competition", *International Journal of Forecasting*, 2022 |
| SKL-NEURAL | scikit-learn User Guide: neural network models (supervised), <https://scikit-learn.org/stable/modules/neural_networks_supervised.html> |
| USER-RULE | A rule added by a user in the knowledge-base editor |
| ALGORHYTHM-HEURISTIC | The developer's own provisional heuristic, awaiting review |

## Verification log (2 December 2026)

- **Reachability:** all 17 web URLs in `sources.json` returned HTTP 200 when fetched.
- **Claims checked against the live pages:**
  - scikit-learn `DecisionTree*` and `RandomForestClassifier` have native support for missing values, and histogram gradient boosting has built-in missing-value support. The entries therefore say "native (current scikit-learn)" rather than naming a version recalled from memory.
  - Histogram gradient boosting is documented as much faster once data reaches tens of thousands of samples, and categorical support is enabled through `categorical_features`. The earlier wording "recommended for n ≥ 10,000" was **corrected**, and 10,000 is now explicitly marked as AlgoRhythm's provisional cut-off.
  - SVC: "the fit time scales at least quadratically with the number of samples and may be impractical beyond tens of thousands of samples", and SVMs are not scale invariant. The earlier wording "between quadratic and cubic" was **corrected** to match.
  - Java `Arrays` object sort is adapted from Tim Peters's list sort (TimSort).
  - CPython `listsort.txt`: descending runs are reversed in place, with equal sub-runs handled so the sort stays stable, and merges use temporary memory of `min(A, B)`. The wording "strictly descending" was **corrected** to match the current notes.
- **Not re-verified against the original texts in this build:** textbook and paper claims (CLRS, Knuth, Sedgewick, Russell & Norvig, the original papers). These are standard results (stability and memory of the classic sorts; preconditions for Dijkstra, A*, Bellman–Ford and Floyd–Warshall), but page-level citations were not checked.

## Deliberate modelling choices

- Each algorithm entry states the **variant** assumed (for example quicksort with a random pivot and smaller-partition-first recursion; radix sort as LSD base 256 on fixed-width integers; Gaussian Naive Bayes on numerical features only). Properties such as stability and memory refer to that variant.
- Complexity entries always include the case and the assumptions. ML models carry no universal Big-O bounds, only qualified, documented cost statements.
- Sorting stability is stored only for sorting candidates, never for graph or search algorithms (checked by a test).

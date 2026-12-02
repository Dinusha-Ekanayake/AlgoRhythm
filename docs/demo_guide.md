# Demonstration guide

A script of about 10 to 12 minutes that shows each characteristic of an expert system in the running application. Every behaviour below is deterministic and covered by `tests/test_api.py::test_demo_scenarios_are_deterministic`.

Start the app by clicking the **AlgoRhythm** desktop shortcut (see the README).

Alternatively run `./start.ps1` and open <http://127.0.0.1:8765>.

## 1. Architecture (1 min): the **How it works** page

- Show the three ES components: the user interface (React), the inference engine (Experta plus the CF and explanation services) and the knowledge base (JSON plus rule modules).
- Note that the knowledge base is separate from the problem-solving engine, which is the lecture's "philosophy of ES" (domain knowledge versus problem-solving knowledge).

## 2. Knowledge base (1 min): the **Knowledge base** page

- Filter the sorting rules by type. Point out the salience column (validation 100 … explanation 20), the IF/THEN text, the weights and the **provisional** status labels.
- Open the Sources tab to show that knowledge is cited.

## 3. System-led consultation (2 min): **Sorting** from scratch

- The system asks the questions, grouped into short steps, and each has **Why are you asking?** with the rule id that asked it (for example `SORT-Q01`).
- For "What are you sorting by?" choose *Whole numbers*: a follow-up step **Value range** appears (`SORT-Q02`). Only relevant questions are asked.
- Answer *Not sure* for stability, then finish.

## 4. Example cases

Enter these cases by answering the questions in the app (they are no longer offered as one-click presets). The full answer set for each case is in `backend/app/knowledge/common/scenarios.json`, where the API tests use them as regression fixtures. All cases are fictional.

| Case | What to point out | ES characteristic |
|---|---|---|
| **School results portal** | Stability is *required*, so quicksort and heapsort are excluded with reasons (`SORT-E01`); Timsort is recommended because a library sort is acceptable | Hard constraints before preferences; explanation |
| **Exam marks distribution** | Derived fact `compact_range` (from 0–100 and 200,000 items), so counting sort is recommended; Timsort, merge sort and radix sort follow as alternatives | Forward chaining (answers → derived facts → recommendations); alternatives |
| **Small-shop billing device** | 40 items, mostly sorted, minimal memory, simplicity, so insertion sort is recommended; the "What would change" list shows linked-list or memory changes, worked out by re-running the engine | Expert heuristics; what-if analysis |
| **Early-stage project** | Many "Not sure" answers: quicksort and heapsort are **conditional**; the system still gives a clear answer (Timsort, the dependable everyday choice) and lists merge sort as the alternative | Incomplete information; recommendations rather than exact answers |
| **Sensor logger** | "Keep the original" with "O(1) memory": the system reports a **conflict** and names the two answers to reconsider | Contradiction handling |
| **Food-delivery prototype** | Objective first: DFS is excluded (no shortest-path guarantee) and BFS is excluded (weighted edges); a consistent heuristic means **A*** leads Dijkstra; the note states the limits of route modelling | Objective before performance; heuristic conditions |
| **Transport costs with refunds** | Negative edges exclude standard Dijkstra and A*; Bellman–Ford is recommended; the unknown negative-cycle status is handled honestly ("it detects them") | Unknown is not false |
| **Bank branches** | All pairs on 25 dense nodes: Floyd–Warshall; Dijkstra is offered only as a run-once-per-source **pipeline** | All-pairs versus single-source |
| **Library catalogue** | Unsorted but repeated look-ups with sorting allowed: binary search as a **sort-then-search pipeline**; a hash table is mentioned as out of scope | Pipelines; bounded domain |
| **Prepaid mobile churn** | Imputation and encoding make models eligible as pipelines; class imbalance only adds an evaluation note; a note says no accuracy is implied | Recommendations, not promises |
| **Supermarket vegetable demand** | "Essential: readable model" excludes ensembles, SVR and k-NN; OLS and ridge **tie** | Hard interpretability constraint |
| **Paddy leaf photos** | Images are routed to an honest **unsupported** message with next steps | Bounded domain |

## 5. Reasoning trace (2 min)

On any result, expand **Reasoning trace**:
- **Derived facts**, each with its certainty and the answers it came from;
- **Conflict resolution on the agenda**: real Experta agenda snapshots. The highlighted rule (highest salience) fires first. Point out exclusion rules (salience 80) firing before suitability rules (40);
- **Certainty-factor combination**: the clusters, including supports listed as "not double-counted";
- **Fired rules in order**, labelled as a chronological trace, not a conflict set.

## 6. Editing answers (1 min)

From the results page, use the pencil icon to change an answer (for example change "If two items are equal, must they keep the order they had before?" to *It does not matter* in the school results case). The engine re-runs from scratch and a notice names the previous recommendation.

## Lecture characteristics, and where they appear

| Characteristic (lecture slides 64–65, 70–71, 88) | Where |
|---|---|
| Narrow / bounded domain | Three bounded modules, each with a scope note and unsupported handling |
| Dominates in asking questions | Question rules, follow-ups and "Why are you asking?" |
| Processes incomplete information (ask, assume, ignore) | *Ask*: follow-ups. *Assume*: none for correctness-critical facts (unknown candidates become conditional). *Ignore*: answers to irrelevant questions are dropped and reported |
| Alternative solutions | Alternatives recomputed from eligible candidates; ties |
| Level of assurance | CF value and label for each candidate |
| Recommendations over exact answers | Trade-offs, conditions and ML candidate pipelines |
| Heuristics and experience | Provisional suitability rules and thresholds |
| Explanations | Rule-tagged reasons, "Why not the others?", trace |
| Conflict set and conflict resolution | Agenda snapshots ordered by salience |
| Forward chaining | Experta RETE: answers → derived → eligibility → support |

## Question design

Questions are written for people who are not algorithm experts. They ask about the user's situation in everyday terms (for example "Does the sort have to be fast every time, even on unusual data?"), and the rules translate the answers into technical requirements (here, a guaranteed O(n log n) worst case). That translation is the expertise the system provides.

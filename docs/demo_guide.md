# Demonstration guide

A script of about 10 to 12 minutes that shows each expert-system characteristic in the running application. Every outcome below is deterministic and covered by `backend/tests/test_api.py::test_demo_scenarios_are_deterministic`.

Start the app with the **AlgoRhythm** desktop shortcut (see the README), or run `./start.ps1` and open <http://127.0.0.1:8765>.

## 1. Architecture (1 min): **How it works**

- Show the parts of the expert system: user interface, knowledge base, inference engine (Experta), working memory, explanation facility and knowledge acquisition.
- Point out that the knowledge (rules and algorithm facts) is separate from the reasoning, and section 6 on forward versus backward chaining.

## 2. Knowledge base (2 min): **Knowledge base**

- Show the sorting rules as IF ... THEN cards, with their type, weight, sources and **provisional** labels.
- **Add a rule** (knowledge acquisition): for example IF "What matters most to you?" is "Running as fast as possible" THEN recommend more *Quicksort*, strength 0.5. Run a sorting session to show the new rule firing, then delete it.
- Switch a built-in rule off and on (for example `SORT-E01`) to show that rules can be changed without programming.

## 3. System-led questions (2 min): **Find an algorithm → Sorting**

- The system asks the questions in two short steps, each with **Why are you asking?**.
- Choose *Whole numbers* for "What are you sorting by?": a follow-up for the value range appears. Only relevant questions are asked.
- Answer *Not sure* to one requirement, then finish.

## 4. Example cases

Enter these by answering the questions (the full answer sets are in `backend/app/knowledge/common/scenarios.json`). All cases are fictional.

| Case | Result | What to point out | Characteristic |
|---|---|---|---|
| School results portal | **Timsort** (High) | Equal items must keep their order, so quicksort and heapsort are ruled out (`SORT-E01`); the built-in sort is preferred | Hard constraints before preferences |
| Exam marks distribution | **Counting sort** (High) | Marks 0 to 100 for 200,000 items make a small value range; Timsort and merge sort are the alternatives | Forward chaining from facts |
| Shop billing device | **Insertion sort** (High) | 40 items, almost in order, very little memory | Rules of thumb (heuristics) |
| Early-stage project | **Timsort** (Medium) | Many "Not sure" answers; still a clear answer, with merge sort as the alternative | Incomplete information |
| Sensor logger | **Conflict** | "Keep the original" with "very little memory" contradict; the answers to change are named | Contradiction handling |
| Delivery route | **A\*** (High) | A good distance estimate and one destination; Dijkstra and uniform-cost search are alternatives | Alternatives, confidence |
| Branch distance table | **Floyd-Warshall** (High) | Paths between every pair of a small, well-connected network | Expert heuristics |
| Costs with refunds | **Bellman-Ford** (High) | Steps that give something back rule out Dijkstra and A* | Hard constraints |
| Library catalogue | **Binary search** (High) | Many searches; put the list in order once, then search | Recommendation with steps |
| Course prerequisites | **Depth-first search** (High) | Finding the order of courses and loops | Narrow domain |
| Mobile churn | **CatBoost** (High) | Category columns favour CatBoost; XGBoost and LightGBM follow | Alternatives |
| Vegetable demand | **Linear regression** (High, tie) | "Must explain the model" rules out tree ensembles; ridge regression is just as good | Ties stated honestly |
| Leaf photos | **Transfer learning with a pre-trained CNN** (High) | Photos are outside the detailed table rules, so a named method is given | Bounded domain |

## 5. The result page (2 min)

On any result show:

- the **confidence** (word, bar and number), the description and quick facts;
- the **time and space complexity** line;
- **Why this recommendation** with the rules fired;
- **Show alternative solutions**;
- the **Details** sections: *Not suitable* (why other algorithms were ruled out), *What would change* (worked out by re-running the engine), *Conflict resolution* (when several rules were ready at once and which fired first) and *Rules fired* (the full trace).

## 6. Editing answers (1 min)

Open **Details → Your answers**, change one with the pencil icon (for example "If two items are equal, must they keep the order they had before?" to *It does not matter* in the school results case). The engine re-runs from scratch and a notice names the previous recommendation.

## Lecture characteristics, and where they appear

| Characteristic (lecture slides 64–65, 70–71, 77, 87–88) | Where |
|---|---|
| Narrow domain | Three topics; anything outside them gets a named method with a note |
| Dominates in asking questions | The rules choose the questions and follow-ups; "Why are you asking?" |
| Incomplete information: ask, assume, ignore | Follow-up questions; assumed answers listed with the result; answers to questions that no longer apply are ignored |
| Alternative solutions | "Show alternative solutions" |
| Level of assurance | Confidence on every option |
| Recommendations over exact answers | Reasons, "good to know" drawbacks, preparation steps |
| Heuristics and experience | Provisional rules and the everyday-default rating |
| Explanations | "Why this recommendation", rules fired, Not suitable, What would change |
| Conflict set and conflict resolution | Details → Conflict resolution; priority order on How it works |
| Forward chaining | Experta engine; How it works sections 5 and 6 |
| Knowledge acquisition | Knowledge base → Add a rule, switch rules off |
| Shell | Experta (see `shell_comparison.md`) |

## Question design

Questions are written for people who are not algorithm experts. They ask about the situation in everyday terms (for example "Does the sort have to be fast every time, even on unusual data?"), and the rules translate the answers into technical requirements (here, a guaranteed O(n log n) worst case). That translation is the expertise the system provides.

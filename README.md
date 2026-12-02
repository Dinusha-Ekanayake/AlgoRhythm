# AlgoRhythm: Algorithm Selection Expert System

*Find the algorithm that fits.*

AlgoRhythm is a rule-based expert system that recommends an algorithm for a problem, for people who are not algorithm experts. It works like asking an experienced developer for advice: it asks a few plain questions about your situation, rules out algorithms that cannot work, and recommends the best fit with a confidence level, the reasons, its time and space complexity, and the alternatives.

It was built for the CM3610 Expert Systems assignment: investigate expert-system shells, choose one, build an expert system and demonstrate the essential characteristics of an expert system.

| Topic | Algorithms (46) |
|---|---|
| **Sorting** (9) | Bubble, selection, insertion, merge, quick, heap, counting and radix (LSD) sort, Timsort |
| **Searching** (11) | Linear and binary search; breadth-first and depth-first search, iterative deepening, uniform-cost search, greedy best-first search, Dijkstra, A*, Bellman-Ford, Floyd-Warshall |
| **Machine learning** (26) | Classification and regression: logistic, linear and ridge regression, decision tree, random forest, gradient boosting (scikit-learn, XGBoost, LightGBM, CatBoost), SVM/SVR, k-nearest neighbours, Gaussian Naive Bayes, neural network (MLP). Time-series forecasting: exponential smoothing (ETS), ARIMA/SARIMA, Prophet, LightGBM using past values |

The recommendations come from **200 Experta forward-chaining rules** and documented knowledge files, with **39 cited sources**. There is no hard-coded decision tree in the frontend.

## Quick start

Prerequisites: Python 3.10 or newer (tested on 3.12.2) and Node.js 20 or newer (tested on 26.14).

### Run it like a desktop app (Windows)

1. Once: `powershell -ExecutionPolicy Bypass -File install-shortcuts.ps1`. This adds an **AlgoRhythm** shortcut with the app icon to the Desktop and the Start menu.
2. Click **AlgoRhythm**. On first use it installs and builds what is missing; then it starts the server in a minimised console and opens AlgoRhythm in its own light-themed window (Edge or Chrome app mode, otherwise the default browser).
3. To stop it, close the minimised **AlgoRhythm** console window. Clicking the shortcut while it is running just reopens the window.

Double-clicking `AlgoRhythm.cmd` in the project folder does the same without a shortcut.

### Manual start

```bash
# 1. Backend (from the repository root)
cd backend
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.lock   # Windows
# .venv/bin/python -m pip install -r requirements.lock     # macOS / Linux

# 2. Frontend
cd ../frontend
npm ci
npm run build          # produces frontend/dist, which the backend serves

# 3. Run everything from one process
cd ../backend
.venv/Scripts/python -m uvicorn app.main:app --port 8765
# open http://127.0.0.1:8765
```

### Development mode (hot reload)

```bash
cd backend  && .venv/Scripts/python -m uvicorn app.main:app --reload --port 8000
cd frontend && npm run dev        # http://localhost:5173, proxies /api to port 8000
```

`ALGORHYTHM_CORS_ORIGINS` (comma-separated) overrides the allowed development origins, and `ALGORHYTHM_USER_RULES_DIR` moves the folder where knowledge-base edits are saved. No secrets are needed.

## Checks

```bash
cd backend  && .venv/Scripts/python -m pytest -q             # 200 tests: engine, modules, API, knowledge integrity, rule editor (96% line coverage)
cd frontend && npm run typecheck && npm run lint && npm test  # 19 component and flow tests
cd frontend && npx playwright test                            # 14 browser tests, desktop and mobile (needs the server on :8765)
```

> **Windows note:** run `npm test` from a path whose drive letter is upper case (`E:\...`). Vitest loads modules twice when the drive letter's case differs (`e:` vs `E:`) and then reports "failed to find the current suite".

In addition, every answer combination was run through the engine and checked for a proper answer: all 57,345 sorting and 1,132 searching combinations and a 3,440-combination sample for machine learning, with no issues.

## Using it

1. On **Find an algorithm**, choose **Sorting**, **Searching** or **Machine Learning**.
2. Answer the questions: plain words, compact answer tiles, and "Not sure" wherever it makes sense. **Why are you asking?** under each question gives the reason. Rare details are not asked; the common answer is assumed and listed with the result.
3. Read the recommendation:
   - the recommended algorithm with its **confidence** (word, bar and number), a one-line description and three quick facts;
   - its **time and space complexity** (best, average and worst case, or training and prediction cost for models);
   - **Why this recommendation**: the reasons from your answers and a "good to know" drawback, with the rule codes that fired;
   - **Show alternative solutions** for the other valid options and their confidence.
4. Open a **Details** section when needed: comparison, not suitable (and why), what would change the recommendation, assumptions, notes, your answers (editable), conflict resolution and every rule fired.
5. **Back** at the top of every page returns to the previous step or page; **Start again** begins a new session.

The **Knowledge base** page lists every rule with its conditions, sources and review status. The **How it works** page explains the architecture, the Experta shell, forward versus backward chaining, conflict resolution, confidence, incomplete information and explanations.

**Editing the knowledge base.** On the Knowledge base page, **Add a rule** creates an IF ... THEN rule (IF these answers, THEN recommend more, recommend less, rule out, or add advice, FOR these algorithms). Built-in rules that judge algorithms can be switched off and on. Edits are validated, saved as JSON in `backend/data/user_rules/<module>.json`, turned into real Experta rules and used from the next session on. Question and answer-checking rules cannot be switched off. A damaged or outdated edits file is skipped (and backed up) instead of breaking the app.

## Repository layout

```
backend/
  app/engine/          shared inference: Experta adapter, facts, rule registry, instrumented run loop, certainty factors
  app/knowledge/       one folder per topic: module.json, questions.json, algorithms.json, rules.py;
                       common/ holds sources and the example cases used as test fixtures; user_rules.py is the rule editor
  app/services/        recommendation (question settling, counterfactuals), results assembly, validation, knowledge views
  app/api, app/schemas FastAPI routes and Pydantic contracts
  tests/               pytest suite
frontend/
  src/features/        finder (questions), results, knowledge (explorer, rule editor, How it works)
  e2e/                 Playwright browser tests
docs/                  architecture, shell comparison, sources, confidence method, demo guide, limitations, knowledge acquisition
```

## Documentation

- [docs/architecture.md](docs/architecture.md): expert-system components, reasoning pipeline, API
- [docs/shell_comparison.md](docs/shell_comparison.md): CLIPS, Experta, Pyke and Jess, and why Experta was chosen
- [docs/knowledge_sources.md](docs/knowledge_sources.md): sources, verification status, provisional knowledge
- [docs/uncertainty_method.md](docs/uncertainty_method.md): how confidence (certainty factors) is calculated
- [docs/demo_guide.md](docs/demo_guide.md): demonstration script mapped to the lecture's expert-system features
- [docs/limitations.md](docs/limitations.md): known limitations
- [docs/knowledge_acquisition/](docs/knowledge_acquisition/): questionnaire, rule review sheet and case template (all **unfilled**)

## Status and honesty notes

- 69 of the 200 rules, and all numeric weights and thresholds, are **provisional**: the developer wrote them, and no lecturer or developer has reviewed them yet. The knowledge acquisition templates are provided but not completed.
- The example cases used in the tests and the demo guide are **fictional**.
- Confidence values express heuristic support. They are not probabilities of correctness, runtime predictions or model accuracy.

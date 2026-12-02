# AlgoRhythm: Algorithm Selection Expert System

*Find the algorithm that fits.*

AlgoRhythm is a rule-based expert system that recommends algorithms from requirements the user selects. It works like asking an experienced developer for advice. The system asks the questions that matter and rules out algorithms that cannot work. It then recommends one or more candidates with reasons, alternatives, a certainty level, and a list of what it is still unsure about.

It was built for the CM3610 Expert Systems assignment: investigate expert-system shells, choose one, build an expert system with a local application context, and demonstrate the essential characteristics of an expert system.

| Module | Candidates |
|---|---|
| **Sorting** (in memory) | Bubble, selection, insertion, merge, quick, heap, counting, radix (LSD) sort, Timsort |
| **Searching** | Linear and binary search; BFS, DFS, iterative deepening, uniform-cost search, greedy best-first search, Dijkstra, A*, Bellman-Ford, Floyd-Warshall |
| **Machine Learning** | Classification and regression: logistic/linear/ridge regression, decision tree, random forest, gradient boosting (scikit-learn, XGBoost, LightGBM, CatBoost), SVM/SVR, k-NN, Gaussian Naive Bayes, neural network (MLP). Time-series forecasting: exponential smoothing (ETS), ARIMA/SARIMA, Prophet, LightGBM with lag features |

The recommendations come from **Experta** forward-chaining rules (189 rules in total) and from documented knowledge files. There is no hard-coded decision tree in the frontend.

## Quick start

Prerequisites: Python 3.10 or newer (tested on 3.12.2) and Node.js 20 or newer (tested on 26.14).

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

### Run it like a desktop app (Windows)

1. Once: `powershell -ExecutionPolicy Bypass -File install-shortcuts.ps1`. This adds an **AlgoRhythm** shortcut with the app icon to the Desktop and the Start menu (right-click it there to pin it to Start or the taskbar).
2. Click **AlgoRhythm**. It installs or builds only what is missing, starts the server in a minimised console and opens AlgoRhythm in its own window (Edge or Chrome app mode, otherwise the default browser).
3. To stop it, close the minimised **AlgoRhythm** console window. Clicking the shortcut again while it is running just reopens the window.

Double-clicking `AlgoRhythm.cmd` in the project folder does the same thing without a shortcut.

### Development mode (hot reload)

```bash
cd backend  && .venv/Scripts/python -m uvicorn app.main:app --reload --port 8000
cd frontend && npm run dev        # http://localhost:5173, proxies /api to port 8000
```

`ALGORHYTHM_CORS_ORIGINS` (comma-separated) overrides the allowed development origins. No other configuration and no secrets are needed.

## Checks

```bash
cd backend  && .venv/Scripts/python -m pytest -q             # 156 tests: engine, modules, API, knowledge integrity (96% line coverage)
cd frontend && npm run typecheck && npm run lint && npm test  # 14 component and flow tests
cd frontend && npx playwright test                            # 12 browser smoke tests (needs the server on :8765)
```

> **Windows note:** run `npm test` from a path whose drive letter is upper case (`E:\...`). Vitest 5 loads modules twice when the drive letter's case differs (`e:` vs `E:`) and then reports "failed to find the current suite".

## Using it

1. Choose **Sorting**, **Searching** or **Machine Learning**. **Back** returns to the previous step (or, on the first step, to the category choice).
2. Answer each short step. "Not sure" is always available where it makes sense, and **Why are you asking?** shows which rule asked the question.
3. Read the result:
   - the recommended algorithm, or several when they are equally plausible;
   - valid alternatives and conditional candidates;
   - a comparison table and **Why not the others?**;
   - **What would change the recommendation?**, worked out by actually re-running the engine with one answer changed;
   - an expandable reasoning trace showing derived facts, agenda snapshots, certainty-factor clusters and the fired rules.
4. Edit any answer from the results page. The engine re-runs from scratch, so no conclusion survives from an earlier answer.

The **Knowledge base** page lists every rule with its salience, sources and review status. The **How it works** page maps each lecture characteristic to where it can be seen in the application.

**Editing the knowledge base.** On the Knowledge base page, **Add a rule** creates an IF ... THEN rule (IF these answers, THEN recommend more, recommend less, rule out, or add advice, FOR these algorithms). Built-in rules that judge algorithms can be switched off and on. Edits are validated, saved as JSON in `backend/data/user_rules/<module>.json`, turned into real Experta rules, and used from the next session on. Question and answer-checking rules cannot be switched off.

## Repository layout

```
backend/
  app/engine/          shared inference: Experta adapter, facts, rule registry, instrumented run loop, certainty factors
  app/knowledge/       one folder per module: module.json, questions.json, algorithms.json, rules.py; common/ holds sources and the example cases used as test fixtures
  app/services/        recommendation (question settling, counterfactuals), results assembly, validation, knowledge views
  app/api, app/schemas FastAPI routes and Pydantic contracts
  tests/               pytest suite
frontend/
  src/features/        finder (questions), results, knowledge explorer
  e2e/                 Playwright smoke tests
docs/                  architecture, shell comparison, sources, CF method, demo guide, limitations, knowledge acquisition
```

## Documentation

- [docs/architecture.md](docs/architecture.md): layers, reasoning pipeline, API
- [docs/shell_comparison.md](docs/shell_comparison.md): CLIPS, Experta, Pyke and Jess, and why Experta was chosen
- [docs/knowledge_sources.md](docs/knowledge_sources.md): sources, verification status, provisional knowledge
- [docs/uncertainty_method.md](docs/uncertainty_method.md): the certainty-factor method
- [docs/demo_guide.md](docs/demo_guide.md): demonstration script mapped to the lecture's ES features
- [docs/limitations.md](docs/limitations.md): known limitations
- [docs/knowledge_acquisition/](docs/knowledge_acquisition/): questionnaire, rule review sheet and local-case template (all **unfilled**)

## Status and honesty notes

- All practical heuristics and numeric weights are **provisional**: the developer wrote them, and no lecturer or developer has reviewed them yet. The knowledge acquisition templates are provided but have not been completed.
- The example cases in the demo guide and tests are **fictional**, inspired by local projects, not verified cases.
- Whether this application satisfies the assignment's local-context criterion has **not** been confirmed with the lecturer.
- Certainty factors express heuristic support. They are not probabilities of correctness, runtime predictions or model accuracy.

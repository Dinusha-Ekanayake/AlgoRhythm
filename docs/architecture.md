# Architecture

AlgoRhythm is a modular monolith with one React frontend and one Python backend. The backend has one shared inference layer and three independent knowledge modules.

```
React UI  ──HTTP──▶  FastAPI routes  ──▶  Consultation service  ──▶  Experta engine (per module)
(answers,            (validation,        (question settling,         ▲
 presentation)        contracts)          counterfactuals,           │ rules.py + JSON knowledge
                                          result assembly)           │ (sorting / searching / ML)
```

The three classic expert-system components map onto it as follows:

| ES component | Implementation |
|---|---|
| User interface | `frontend/`: collects answers, shows only the questions the engine asks for, and renders results. It contains no recommendation rules. |
| Inference engine | Experta's RETE forward chaining with salience-based conflict resolution (`backend/app/engine/`), plus AlgoRhythm's certainty-factor aggregation, explanation assembly and counterfactual re-runs (`backend/app/services/`). |
| Knowledge base | `backend/app/knowledge/<module>/`: `algorithms.json` (candidates, machine-readable properties, cited complexity with stated assumptions), `questions.json`, `module.json` (steps, thresholds) and `rules.py` (Experta rules with metadata). |

## Module responsibilities

| Path | Responsibility |
|---|---|
| `engine/compat.py` | The **only** place Experta is imported. Restores `collections` aliases that Python 3.10 removed so Experta's pinned `frozendict==1.2` can load. |
| `engine/facts.py` | Fact types: `Answer`, `Candidate`, `Prop`, `Derived`, `Excluded`, `Conditional`, `Support`, `Ask`, `Conflict`, `Unsupported`, `Note`, `Pipeline`. |
| `engine/registry.py` | The `@rule(...)` decorator. It attaches metadata (id, type, salience, conditions, conclusion, explanation, sources, review status, weight, dimension, gates) and wraps the function in an Experta `Rule`. |
| `engine/base.py` | `ConsultationEngine`: loads working memory from the answers and runs an instrumented copy of Experta's `run` loop. The loop snapshots the agenda (conflict set) every cycle and records each firing. Assertion helpers work out evidence provenance and premise certainty from the facts that actually matched. |
| `engine/certainty.py` | MYCIN combination, the correlated-evidence clustering, and CF labels. |
| `services/validation.py` | Rejects unknown questions, invalid options, wrong types, non-finite numbers, reversed or out-of-bounds ranges, and contradictory multi-select answers (an exclusive option combined with others). |
| `services/consultation.py` | Settles relevant questions to a fixed point, decides when a consultation is complete, and re-runs the engine for "what would change". |
| `services/results.py` | Decides eligibility, then aggregates CFs, then ranks and assigns a status. |
| `services/knowledge.py` | Views of the knowledge base for the knowledge explorer and editor. |
| `knowledge/user_rules.py` | Knowledge acquisition: validates and stores rules added in the editor (JSON), switches built-in rules off, and builds a configured engine subclass with the added rules as real Experta rules. |

## Reasoning pipeline

Each evaluation builds a **fresh** engine from the current answers and runs to quiescence:

1. **Validate** the answer types and values (service), then **detect contradictions** (validation rules, salience 100), for example "keep the original" combined with "O(1) extra memory".
2. **Derive** intermediate facts (salience 90), for example `size = large (cf 0.6)`, `compact_range`, `copy_required` or `inherent_negative_cycle`. Derived facts carry their certainty and the questions they rest on.
3. **Exclude** candidates whose essential condition is known to be violated (salience 80).
4. **Condition** candidates whose essential condition is unknown (salience 70).
5. **Ask** follow-up questions (salience 60). Question rules assert `Ask` facts, and the UI shows only asked questions.
6. **Support** candidates with practical heuristics (salience 40): weighted, dimension-tagged certainty factors.
7. **Explain** (salience 20): notes, modelling limits and pipeline steps.

The service then assigns eligibility (`excluded` > `conditional` > `compatible`) **before** looking at any CF. It ranks only compatible candidates and chooses a status:

| Status | Meaning |
|---|---|
| `recommendation` | One clear leader (CF ≥ 0.15), or a single compatible candidate with at least that support. |
| `only_option` | Exactly one candidate meets every essential requirement, but the evidence does not support it (CF < 0.15). It is shown as a fallback, not a recommendation. |
| `tie` | Several compatible candidates have support within 0.05 of the leader. No winner is forced. |
| `insufficient_evidence` | The leader's CF is below 0.15, so the candidates are listed without a recommendation. |
| `conditional_only` | Nothing is confirmed; the advice depends on unknown answers. |
| `no_candidate` | Every candidate is excluded. Possible relaxations come from re-runs. |
| `conflict` | The requirements contradict each other. The questions to reconsider are named. |
| `unsupported` | The request is outside the module's scope. The system explains why and gives next steps. |

### Question selection policy

The **domain rules** select questions (type `question`), and the service applies a documented consultation policy around them. An answer to a question that no rule currently asks is ignored and reported in `ignored_answers`. Because answers switch question rules on and off, evaluation repeats run → keep answers to asked questions → run again until stable. An `Unsupported` conclusion ends the consultation early. AlgoRhythm uses forward chaining with targeted follow-ups. It does **not** claim backward chaining.

### Conflict resolution versus ranking

These are deliberately separate:

- **Conflict resolution** decides which *activated rule* fires next. Experta orders the agenda by salience, then by recency (its depth strategy). The reasoning panel shows snapshots of the real agenda taken inside the instrumented run loop before each firing. It is not a reconstruction.
- **Candidate ranking** orders *eligible algorithms* by aggregated CF. A fired-rule trace is a chronological log and is labelled as such, never as a conflict-set snapshot.

### Changed answers

Working memory is rebuilt from the submitted answers on every request, so retraction is trivially correct: no conclusion can outlive its evidence. This is tested in `tests/test_engine_shared.py::TestChangedAnswers`.

## API

| Method and path | Purpose |
|---|---|
| `GET /api/health` | Liveness check |
| `GET /api/categories` | Module metadata |
| `POST /api/consultations/evaluate` | `{category, answers, explain_changes?}` → the asked questions (with *why*), the pending ids, ignored answers, and the result once complete |
| `GET /api/knowledge`, `GET /api/knowledge/{category}` | Rules, algorithms, thresholds, sources |
| `POST /api/knowledge/{category}/rules`, `DELETE .../rules/{id}`, `PUT .../rules/{id}/enabled` | Add or delete a user rule; switch a built-in rule off or on |
| `GET /api/scenarios`, `GET /api/scenarios/{id}` | Fictional example cases (answer sets) used by the tests and the demo guide; not shown in the UI |

Validation errors return HTTP 422 with `[{question, message}]`. Endpoints are synchronous because inference is CPU-bound, so FastAPI runs them in its thread pool. A complete evaluation, including counterfactual re-runs, takes about 0.02 to 0.3 s locally.

## Frontend state

- `useConsultation` holds the answers, the current step, the step history and the latest response. Every request carries an increasing id, and responses from superseded requests are discarded. Network errors keep the answers and offer a retry. Session storage restores an unfinished consultation.
- Changing category clears all answers. Back navigation keeps them. Answers that the backend reports as ignored are removed.
- When an edit changes the outcome, a notice names the previous recommendation.

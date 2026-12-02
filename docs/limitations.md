# Known limitations

## Knowledge

- **No expert review yet.** All 69 provisional rules, every rule weight, the size thresholds and the per-algorithm ratings were written by the developer. The knowledge acquisition templates in `knowledge_acquisition/` are provided **unfilled**.
- **Fictional example cases.** The example cases used in the tests and the demo guide are invented, not real projects.
- **Fixed candidate sets.** Algorithms outside each module are only mentioned in notes or next steps, never ranked. Examples: hash tables, Johnson's algorithm, introsort as its own entry, CategoricalNB, clustering methods (named as advice only).
- **Variant-specific properties.** Stability, memory and complexity refer to the stated variant (for example quicksort with a random pivot). Other implementations can differ.
- **Textbook claims** were not re-checked page by page in this build; see the verification log in `knowledge_sources.md`.

## Reasoning

- **Assumed answers.** To keep sessions short, rare details are not asked; the common answer is assumed and listed on the result (for example "the items are in a normal list"). Some become follow-up questions only when relevant (for example memory for lists of 10 million items or more).
- **Everyday default.** A small, provisional "dependable everyday choice" rating gives a clear answer when the user's answers do not separate the options.
- **Out-of-scope advice** (text, images, audio, unlabelled data, data too big for memory) names the method an expert would point to, but it is general advice, not a rule-based ranking.

- **Certainty factors are heuristic.** They rank eligible candidates and do not measure performance. The independence assumption between clusters is a simplification, and the clustering is deliberately conservative, so some genuinely distinct evidence may be under-counted.
- **Gates must be declared by hand.** Questions that only establish applicability are declared per rule (`gates=`). A rule author who forgets a gate makes the policy more conservative, never less.
- **No backward chaining.** The engine is forward chaining with targeted follow-up questions; How it works explains the difference.
- **Response time.** A finished session takes up to about one second, mostly for the "what would change" re-runs (each re-run builds a fresh Experta engine).
- **"What would change"** probes only single-choice questions involved in conditions, exclusions or conflicts, up to 40 re-runs. It does not search combinations of changes or numeric thresholds.
- **Performance requirements** such as "finish within 2 seconds" are not accepted as hard constraints, because Big-O bounds cannot guarantee them.

## Scope

- **Sorting:** in memory only; data that does not fit in memory gets external merge sort as a named method.
- **Searching:** a shortest-path algorithm does not solve vehicle routing, time windows, multi-vehicle fleet allocation or dynamic traffic, and the app says so.
- **Machine learning:** tabular supervised learning only. Text, images, audio, mixed data and unlabelled data get a named starting method rather than a ranked list. Partly labelled data is handled by recommending models trained on the labelled rows; semi-supervised methods are only mentioned. The system recommends *candidates to evaluate*, never a best model.

## Engineering

- **Experta is unmaintained** (last release 2019) and runs on Python 3.10+ only through the documented `collections` alias shim (`app/engine/compat.py`).
- **No authentication, persistence or multi-user features.** Unfinished sessions persist only in the browser's session storage.
- **Vitest on Windows** must be run from an upper-case drive path (`E:\...`), because of a module-duplication issue with mixed drive-letter casing.
- The FastAPI test client prints a deprecation warning recommending `httpx2`. It is filtered in `pyproject.toml` and does not affect the tests.

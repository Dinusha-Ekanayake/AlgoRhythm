# Expert-system shells and tools compared

The assignment asks to investigate several expert-system shells and select one. The lecture (slides 132–135) defines a **shell** as a toolkit with a built-in user interface, a built-in inference engine and an empty knowledge base to fill. Several popular "ES tools" are not shells in that strict sense, so this comparison separates the categories.

| Tool | Category | Language / runtime | Inference | Status |
|---|---|---|---|---|
| **CLIPS** | Full shell: its own rule language, an interactive environment (command line and IDE), RETE engine | C; Python bindings via `clipspy` | Forward chaining (RETE), salience, several conflict-resolution strategies, COOL objects | Mature, public domain, originally developed at NASA |
| **Jess** | Rule engine and shell-like environment with CLIPS-like syntax | Java | Forward chaining (RETE), plus backward chaining via `do-backward-chaining` | Proprietary. Licensed free for academic use; a licence must be obtained |
| **Pyke** | Knowledge engine (library) using its own `.krb` rule files compiled to Python | Python | Forward **and** backward chaining | Inactive; designed for old Python versions. AlgoRhythm's seniors reported it was incompatible with modern UI frameworks |
| **Experta** | Rule-engine **library** inspired by CLIPS (a successor of PyKnow) | Python | Forward chaining (RETE), salience, depth/breadth strategies | Last release 1.9.4 (2019); unmaintained. Needs a small adapter on Python 3.10+ (see below) |

Shells named in the lecture (Crystal, Leonardo, Flex) are classic commercial shells. They are not practical to obtain and integrate with a modern web interface for this project, so they were not evaluated hands-on.

## Why Experta

1. **The same language as the rest of the stack.** The rules sit next to the FastAPI service and Python tests, so one `pytest` suite checks rule behaviour directly.
2. **CLIPS-style semantics.** Experta provides RETE matching, salience and an explicit agenda, which are the concepts the lecture uses for conflict sets and conflict resolution. Its agenda can be inspected, so AlgoRhythm snapshots the real conflict set every cycle.
3. **Local precedent.** Previous CM3610 projects (a Quantum Concept Clarifier and a mood-based recommender) used Experta successfully.
4. **The trade-off is acknowledged.** Experta is a library, not a complete shell: it has no built-in user interface, no explanation facility and no certainty factors. AlgoRhythm supplies those parts (React user interface, explanation assembly, CF aggregation, question policy), while all matching and rule firing is done by Experta.

CLIPS through `clipspy` was the main alternative. It is better maintained, but its rules would live in a separate language, and integrating, tracing and testing them from Python would add a second layer. Jess was rejected because of its Java runtime and licensing, and Pyke because it is incompatible with current Python.

## Compatibility adapter (documented workaround)

Experta 1.9.4 pins `frozendict==1.2`, which subclasses `collections.Mapping`. Python 3.10 removed that alias, so a plain `import experta` fails on Python 3.12 with:

```
AttributeError: module 'collections' has no attribute 'Mapping'
```

`backend/app/engine/compat.py` restores the removed aliases (pointing at `collections.abc`) **before** importing Experta, and every other module imports Experta through it. Exact versions are locked in `backend/requirements.lock` (experta 1.9.4, frozendict 1.2, schema 0.6.7). The application never replaces Experta with hand-written if/else scoring: every exclusion, condition, derivation, question and support is asserted by an Experta rule firing.

## Hardware and software requirements (as built)

- **Development:** Python 3.10 or newer (tested on 3.12.2 on Windows 11), Node.js 20 or newer (tested on 26.14), about 300 MB of disk for dependencies.
- **Runtime:** one Python process (FastAPI with uvicorn) serving the API and the built frontend. No database and no network access are needed at runtime.

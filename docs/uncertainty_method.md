# Uncertainty method: certainty factors

AlgoRhythm uses one coherent certainty-factor (CF) method, adapted from the MYCIN model (Shortliffe & Buchanan, 1975), with an added guard against counting correlated evidence twice.

## What a CF means here and what it does not

A candidate's CF in **[-1, 1]** is **heuristic support for the conclusion "this compatible candidate suits the stated requirements"**, given the available evidence.

It is **not**:
- the probability that the algorithm is correct (correctness is decided separately by eligibility rules);
- a runtime prediction ("finishes within 2 s" cannot be derived from Big-O notation);
- an expected model accuracy (ML candidates must be compared by cross-validation);
- a success probability of any kind.

## Three separate judgements

| Judgement | Decided by | Values |
|---|---|---|
| **Eligibility** | Exclusion and condition rules | Compatible, Conditional (an essential condition is unknown), Excluded (an essential condition is violated) |
| **Suitability / preference fit** | Suitability rules, each tied to a stated preference or situation | Individual weighted supports with reasons |
| **CF support** | Aggregating those supports (below) | One number and a readable label |

Eligibility is decided **first**. Excluded candidates get no CF and are never ranked. Conditional candidates are shown separately and never promoted, however high their CF. No preference can turn a hard exclusion into merely a lower score.

## 1. Rule-level CF with premise propagation

A suitability rule has a documented weight `w` in [-1, 1] (shown in the knowledge explorer). When it fires:

```
cf(support) = w × premise_cf × candidate_factor
premise_cf  = min(cf of the Derived facts the rule matched)   (user answers count as 1.0)
```

The `min` is the MYCIN rule for AND-ed premises. `candidate_factor` applies when a rule reads a per-candidate rating from the knowledge file, for example the `simplicity` rating in `algorithms.json`.

Example: 150 items is "small" only with cf 0.5 (`SORT-D01`, a borderline band), so `SORT-S05` (insertion sort for small input, w = 0.6) gives 0.6 × 0.5 = **0.30**, compared with 0.60 for 20 items. This is tested in `test_borderline_derivation_propagates_reduced_certainty`.

## 2. Evidence provenance

Each support records:
- `evidence`: the questions whose answers are the evidence, collected automatically from the matched facts (answers directly, and derived facts through their own evidence sets);
- `context`: **gate** questions, which only establish that a rule applies, such as the objective or which pairs of paths are needed. Rules declare gates explicitly.

## 3. Correlated-evidence policy (no double counting)

Distinct question ids do **not** imply independent evidence. Supports for one candidate are clustered when they:
- belong to the same **dimension** (for example `size`, `order`, `interpretability`), or
- share any **evidence** question.

Clustering is transitive (union-find). Within a cluster only the **strongest positive** and the **strongest negative** support are kept. The others are shown in the reasoning panel as "not double-counted". Reusing the same evidence therefore never raises confidence (`test_reusing_identical_evidence_never_inflates_confidence`).

## 4. Combination

Within a cluster, the kept positive `x` and negative `y` are combined. Across clusters, cluster values are combined pairwise with the MYCIN formula:

```
x, y ≥ 0 :  x + y(1 − x)
x, y < 0 :  x + y(1 + x)
mixed    :  (x + y) / (1 − min(|x|, |y|))      (defined as 0 when |x| = |y| = 1)
```

**Independence assumption:** distinct clusters are treated as conditionally independent. Correlated evidence is already confined to one cluster, so this assumption is no stronger than the clustering. Where independence is doubtful, the policy errs towards *lower* confidence.

**Contradictory support** (positive and negative evidence about the same candidate) is netted with the mixed formula, never ignored.

**Order of combination.** The MYCIN mixed-sign formula is not associative, so the order in which clusters are combined can change the total slightly. AlgoRhythm fixes that order (clusters sorted by their first rule id), which makes results deterministic and independent of rule-firing order.

## 5. Labels

| CF | Label |
|---|---|
| ≥ 0.70 | strong support |
| ≥ 0.40 | moderate support |
| ≥ 0.15 | weak support |
| > −0.15 | little evidence either way |
| ≤ −0.15 | evidence against |

CFs are displayed to two decimals with their label, never as percentages. The label boundaries are presentation conventions, not measurements.

## 6. Ties and weak evidence

- A provisional **everyday-default** rule gives dependable general-purpose choices a small head start (weight 0.35 in its own dimension), so the options are separated even when the user's answers say little.
- If the gap to the leader is below **0.05**, the status is `tie`: the top option is named and the others are shown as equally good.
- If the leader's CF is below **0.15** (`insufficient_evidence`), the top option is still named, with a note that the answers do not separate the options strongly. A single compatible candidate below 0.15 is reported as `only_option`: it is the only valid choice, and the result says plainly that the evidence counts against it.
- Named methods for requests outside the detailed rules carry a fixed, provisional confidence chosen by how well established the advice is (for example 0.85 for external merge sort, 0.5 for clustering unlabelled data).
- The interface shows confidence as a word (High ≥ 0.70, Medium ≥ 0.40, Low ≥ 0.15, Very low below that), a bar and the number.

## Provisional status

All rule weights, thresholds and per-candidate ratings were set by the developer. They are marked **provisional** in the knowledge base until a local lecturer or developer reviews them (see `knowledge_acquisition/`). They encode practical judgement for ranking; they are not measurements.

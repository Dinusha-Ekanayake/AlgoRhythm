# Rule review sheet

Reviewer: ______________________  Role: ______________________  Date: __________

Every rule is listed in the app's **Knowledge base** page (and at `GET /api/knowledge`), with its conditions, conclusion, weight and sources. For each **provisional** rule you review, mark one decision.

| Decision | Meaning |
|---|---|
| A | Agree as written |
| W | Agree with the rule, but change the weight (state the new value) |
| C | Change the conditions or the conclusion (describe) |
| R | Remove the rule (reason) |
| ? | Unsure, or depends on context (explain) |

| Rule id | Current weight | Decision | New weight / change | Reason or example |
|---|---|---|---|---|
| SORT-S05 (small input favours insertion sort) | +0.6 | | | |
| SORT-S06 (large input against insertion sort) | −0.9 | | | |
| SORT-S08 (compact range favours counting sort) | +0.8 | | | |
| SORT-S12 (typical-speed ratings) | ratings | | | |
| SORT-D01 thresholds (50 / 200 / 10,000 / 100,000) | – | | | |
| SRCH-S21 (non-negative weights favour Dijkstra/A*) | +0.7 | | | |
| SRCH-S28 (admissible heuristic favours A*) | +0.5 | | | |
| SRCH-S30 (small all-pairs graph favours Floyd–Warshall) | +0.7 | | | |
| ML-S02 (interpretability ratings) | 0.8 × rating | | | |
| ML-S03 (many rows against kernel SVM) | −0.8 | | | |
| ML-S07 (tree ensembles on tabular data) | +0.5 | | | |
| ML-S10 (limited budget) | +0.4 / −0.5 | | | |
| *(add rows as needed)* | | | | |

Overall comments on missing rules or wrong exclusions:

&nbsp;

Signature (optional): ______________________

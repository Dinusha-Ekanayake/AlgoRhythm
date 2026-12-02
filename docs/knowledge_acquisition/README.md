# Knowledge acquisition kit

These templates support the knowledge engineer's role (lecture slides 117 and 127): acquiring and refining knowledge with domain experts. Suitable experts here are local lecturers who teach algorithms or machine learning, and practising developers.

**Status: none of these templates has been completed.** No interviews have taken place and no rule has been reviewed. Do not present them as completed knowledge acquisition.

| File | Use |
|---|---|
| [questionnaire.md](questionnaire.md) | A semi-structured interview with a lecturer or developer |
| [rule_review_sheet.md](rule_review_sheet.md) | A sheet for reviewing the provisional rules and weights one by one |
| [local_case_template.md](local_case_template.md) | Records a real local project as a test case |

## Suggested process

1. Interview 2 or 3 experts with the questionnaire, recording their names and roles only with their consent.
2. Ask each expert to complete the review sheet for the module they know best.
3. Collect 3 to 5 real local cases (student projects, small organisations) using the case template.
4. Update the rules: change the weights, add or remove rules, and set `status="expert_reviewed"` **only** for rules an expert actually approved. Record the reviewer in a new source entry in `sources.json`.
5. Turn each collected case into a scenario with its expected outcome and add it to the deterministic scenario test.

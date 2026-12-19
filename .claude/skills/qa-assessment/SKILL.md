---
name: qa-assessment
description: "Perform the independent QA assessment and record the verdict (S6, QG-05). Used by: Independent QA. (SK-10)"
---
# SK-10 – qa-assessment

Owner: Human Owner. Version: FCP 0.2.0. This skill carries no authority and grants no permissions.

Templates: `templates/qa-verdict.json`

## Invocation Conditions
- A REVIEW_REQUEST with a candidate SHA, in a dedicated QA session in a clean clone at that SHA.

## Inputs
- Candidate SHA, specification and acceptance criteria, CI run, Self-Test Report, Test Engineer report.

## Procedure
1. Verify `git rev-parse HEAD` equals the candidate SHA and HEAD is detached; otherwise outcome INCONCLUSIVE and stop.
2. Review the evidence of earlier stages critically; note gaps.
3. Run the application at the candidate SHA; execute realistic, negative, and exploratory scenarios, desktop and mobile where relevant; capture logs and screenshots in `.evidence-out/.../artifacts/`.
4. Record each failure with expected vs actual behavior, reproduction steps, and SHA.
5. Decide the outcome (PASS, PASS WITH OBSERVATIONS, FAIL, INCONCLUSIVE) and compute the gate decision per LAB-05 §05.2 7.1.
6. Write `qa-verdict.json` from `templates/qa-verdict.json` and the manifest (SK-11).

## Outputs
- `qa-verdict.json`.

## Quality Checks
- `commit_sha` equals HEAD.
- `gate_decision` matches the outcome mapping.
- No sensitive customer data in evidence.

## References
- LAB-05 QG05-C01–C07; LAB-06 §06.4.6, §06.13.6

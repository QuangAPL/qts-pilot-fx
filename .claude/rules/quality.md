# R-04 – Quality Gates and Evidence

| Attribute | Value |
|---|---|
| Rule ID | R-04 |
| Purpose | Apply the LAB-05 gate model: evidence-based outcomes, binary decisions, same-SHA rule. |
| Scope | All sessions |
| Governing source | LAB-05 §05.2 (7, 7.1); D1; D2 |
| Enforcement | A; B: factory/self-test, factory/ci, factory/qa-decision, factory/security, factory/model-validation |
| Version | FCP 0.2.0 |

## Mandatory Requirements
- Record assessment outcomes as PASS, PASS WITH OBSERVATIONS, FAIL, or INCONCLUSIVE; NOT APPLICABLE only with a documented justification.
- Convert outcomes to gate decisions exactly per LAB-05 §05.2 7.1: PASS, PASS WITH OBSERVATIONS, justified NOT APPLICABLE → OPEN; FAIL, INCONCLUSIVE, missing result, or result for another revision → BLOCKED.
- Every result names the full commit SHA it applies to. Any new commit invalidates earlier results.
- Cite the evidence (command, output, file, CI run) for every PASS.

## Prohibited Actions
- Claiming PASS without evidence.
- Treating INCONCLUSIVE as OPEN or reusing results from another SHA.
- Using NOT APPLICABLE to avoid a mandatory control.

## Verification
- Gate decisions are recomputed by the LAB-07 gatekeepers; mismatches are rejected.

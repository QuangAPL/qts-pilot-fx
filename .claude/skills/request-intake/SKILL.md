---
name: request-intake
description: "Register and classify a new engineering request (S0). Used by: Orchestrator. (SK-01)"
---
# SK-01 – request-intake

Owner: Human Owner. Version: FCP 0.2.0. This skill carries no authority and grants no permissions.

Templates: `templates/intake.md`

## Invocation Conditions
- A new request arrives as a GitHub issue or from the Human Owner.
- An existing request lacks an EP-ID or classification.

## Inputs
- Request text and requester.
- Project Charter (`docs/charter/`).

## Procedure
1. Assign the next EP-ID (`EP-<PROJECT>-NNNN`) and record the request summary.
2. Classify the work type (LAB-04 §04.5: new feature, enhancement, bug fix, refactoring, security remediation, configuration or documentation change, AI model or decision-logic change).
3. Assess risk (low / medium / high) and flag security relevance and model change relevance using `.factory/applicability.yaml`.
4. List applicable gates (QG-01 … QG-10, QG-05M) and approval points (AP-1 … AP-8); justify any NOT APPLICABLE.
5. Identify missing information and raise CLARIFICATION_REQUESTs.
6. Set the state to TRIAGED and hand off to the Spec Analyst (SK-02).

## Outputs
- Intake record from `templates/intake.md`, posted on the issue.

## Quality Checks
- Every applicable gate is listed; NOT APPLICABLE has a reason.
- The request is within the approved project scope, or it is escalated.

## References
- LAB-04 §04.3 1 (S0), §04.5; LAB-05 §05.3

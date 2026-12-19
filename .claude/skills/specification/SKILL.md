---
name: specification
description: "Write a draft specification with measurable acceptance criteria and test scenarios (S1, QG-01). Used by: Spec Analyst. (SK-03)"
---
# SK-03 – specification

Owner: Human Owner. Version: FCP 0.2.0. This skill carries no authority and grants no permissions.

Templates: `templates/specification.md`

## Invocation Conditions
- A TRIAGED request needs a specification, or an approved change request requires a new specification version.

## Inputs
- Intake record, Project Charter, stakeholder input, constraints.

## Procedure
1. Copy `templates/specification.md` to `docs/specs/<EP-ID>/<slug>.md` with `status: draft`.
2. Write numbered functional (FR-n) and non-functional (NFR-n) requirements, including security, privacy, performance, and API contract requirements.
3. Write acceptance criteria (AC-n) that are measurable and linked to requirements.
4. Derive test scenarios (TS-n) including negative and edge cases.
5. For AI or decision logic, state metrics and thresholds proposed for Human Owner approval (QG-05M); for eKYC include FAR, FRR, APCER, BPCER and document-field accuracy.
6. List assumptions, dependencies, out-of-scope items, and open questions.
7. Submit for AP-1 through the Orchestrator.

## Outputs
- Draft specification in `docs/specs/<EP-ID>/`.

## Quality Checks
- Every requirement is testable and traced to an acceptance criterion.
- No open blocking question remains when submitted for AP-1.

## References
- LAB-05 QG-01; LAB-04 §04.3 2 (S1)

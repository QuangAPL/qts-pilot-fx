---
name: change-request
description: "Record a change to approved scope, specifications, or architecture. Used by: Spec Analyst, Orchestrator. (SK-04)"
---
# SK-04 – change-request

Owner: Human Owner. Version: FCP 0.2.0. This skill carries no authority and grants no permissions.

Templates: `templates/change-request.md`

## Invocation Conditions
- A change affects an approved specification, architecture, or scope.

## Inputs
- Approved document and the proposed change.

## Procedure
1. Create `docs/specs/<EP-ID>/CR-NNNN.md` from `templates/change-request.md`.
2. Describe the change, reason, affected requirements, design, tasks, tests, and evidence.
3. Assess impact on schedule, risk, security, and gates that must be re-run.
4. Request approval from the deciding authority (LAB-02 §6); the approved document is updated only after approval, by its owning role.

## Outputs
- Change request record.

## Quality Checks
- Impacted gates and evidence to invalidate are listed.

## References
- LAB-02 §6; LAB-04 §04.6 2

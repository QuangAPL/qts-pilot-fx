---
name: task-handoff
description: "Create, acknowledge, and record LAB-03 handoff envelopes. Used by: Orchestrator and all roles. (SK-02)"
---
# SK-02 – task-handoff

Owner: Human Owner. Version: FCP 0.2.0. This skill carries no authority and grants no permissions.

Templates: `templates/handoff.yaml`

## Invocation Conditions
- Assigning, accepting, submitting, reviewing, blocking, or escalating material work.

## Inputs
- Task context, EP-ID, TASK-ID, deliverables, current LAB-04 state.

## Procedure
1. Choose the message type (TASK_ASSIGNMENT, TASK_ACCEPTANCE, CLARIFICATION_REQUEST, DELIVERABLE_SUBMISSION, REVIEW_REQUEST, REVIEW_FINDING, DEFECT_REPORT, SECURITY_FINDING, BLOCKER_REPORT, APPROVAL_REQUEST, ESCALATION, HANDOFF, COMPLETION_REPORT).
2. Fill `templates/handoff.yaml`: source and receiving role, task and deliverable IDs, status, context, outstanding issues, dependencies, expected next action, acceptance conditions.
3. For REVIEW_REQUEST to Independent QA or Security Reviewer, include the full candidate SHA.
4. Post the envelope as a comment on the task issue (A-09).
5. The receiver replies with TASK_ACCEPTANCE or a CLARIFICATION_REQUEST. A handoff is complete only when acknowledged.

## Outputs
- Handoff record (YAML) on the task issue.

## Quality Checks
- All ten LAB-03 §03.7 9 handoff fields are present.
- No envelope claims approval authority.

## References
- LAB-03 §03.7 4–9; LAB-06 §06.13.9

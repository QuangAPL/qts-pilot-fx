---
name: implementation
description: "Implement one approved task within scope (S4, QG-03). Used by: Developer. (SK-06)"
---
# SK-06 – implementation

Owner: Human Owner. Version: FCP 0.2.0. This skill carries no authority and grants no permissions.

## Invocation Conditions
- A TASK_ASSIGNMENT for an approved task has been accepted.

## Inputs
- Task envelope, approved specification and architecture.

## Procedure
1. Create the task branch `ep-NNNN/task-NNNN-<slug>` from up-to-date `main` (SK-08).
2. Implement only the assigned acceptance criteria; follow R-07.
3. Write unit tests in `tests/unit/`; run format, lint, type check, and tests until clean.
4. Remove unused code, imports, functions, and dependencies.
5. Keep changed lines within ~400 or prepare a size justification.
6. Write the Self-Test Report (SK-07) and commit with trailers (SK-08).

## Outputs
- Code and unit tests on the task branch.

## Quality Checks
- No change outside the task scope.
- No secrets, no disabled checks.

## References
- LAB-05 QG03-C01–C07; LAB-04 §04.3 5 (S4)

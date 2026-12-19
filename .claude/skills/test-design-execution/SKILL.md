---
name: test-design-execution
description: "Design and run integration, regression, negative, and API contract tests (S5, QG-04). Used by: Test Engineer. (SK-09)"
---
# SK-09 – test-design-execution

Owner: Human Owner. Version: FCP 0.2.0. This skill carries no authority and grants no permissions.

## Invocation Conditions
- A pull request has a valid Self-Test Report and needs Test Engineer verification.

## Inputs
- Specification test scenarios, API contracts, head SHA.

## Procedure
1. Write a test plan mapping each acceptance criterion to tests.
2. Implement tests outside `tests/unit/`: integration, regression, negative, and contract tests against the versioned API specification.
3. For containerized services, run tests against the built image (for example with docker compose) where feasible.
4. Run all tests on the head SHA and record commands and results in `docs/test/<EP-ID>/<TASK-ID>.md`.
5. Raise DEFECT_REPORTs with reproduction steps and the SHA.

## Outputs
- Tests and test report.

## Quality Checks
- Results name the head SHA; untested criteria are listed with reasons.

## References
- LAB-05 QG04-C02–C05; LAB-04 §04.3 6 (S5)

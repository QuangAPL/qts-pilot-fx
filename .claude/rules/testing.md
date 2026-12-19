---
paths:
  - "tests/**"
---
# R-08 – Testing

| Attribute | Value |
|---|---|
| Rule ID | R-08 |
| Purpose | Separate developer unit tests from Test Engineer verification and keep tests trustworthy. |
| Scope | Tests under tests/ |
| Governing source | LAB-05 QG-04; LAB-03 §03.3 3.4–3.5 |
| Enforcement | A; B: factory/ci |
| Version | FCP 0.2.0 |

## Mandatory Requirements
- Developers write unit tests under `tests/unit/`. The Test Engineer owns integration, regression, negative, and API contract tests elsewhere under `tests/`.
- Tests are deterministic, independent, and use synthetic data.
- A failing test is reported, not deleted, skipped, or weakened. A changed expectation requires a specification reference.

## Prohibited Actions
- Editing tests to make a failing implementation pass.
- Tests that call real external services or production data.

## Verification
- factory/ci results on the head SHA.
- Test Engineer report in docs/test/.

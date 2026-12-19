---
paths:
  - "src/**"
---
# R-07 – Engineering Standards

| Attribute | Value |
|---|---|
| Rule ID | R-07 |
| Purpose | Keep source code consistent with the approved architecture and factory engineering standards. |
| Scope | Source code under src/ |
| Governing source | LAB-02 Gate 02; LAB-05 QG-03, QG-04, QG-06 |
| Enforcement | A (this rule); A+: HK-04; B: factory/ci (lint, type check, tests), factory/security |
| Version | FCP 0.2.0 |

## Mandatory Requirements
- Implement only what the approved specification and architecture describe. Record deviations as a CLARIFICATION_REQUEST, not as code.
- Python baseline: Ruff (format and lint), Mypy (types), Pytest (tests). Other stacks use equivalents declared in the project CLAUDE.md.
- Services exposing or consuming an API keep a versioned API specification (for example OpenAPI) and pass contract tests (QG04-C05).
- Container images: pinned base images, non-root runtime user, no secrets in layers (QG06-C05).
- Add a dependency only when needed, pinned, and noted in the Self-Test Report; remove unused code, imports, and dependencies (QG03-C05).

## Prohibited Actions
- Hard-coded secrets, credentials, or environment-specific endpoints.
- Silencing lint, type, or test failures instead of fixing them.

## Verification
- factory/ci on the head SHA.
- CLEANUP section of the Self-Test Report.

---
paths:
  - "docs/**"
---
# R-09 – Documentation and Traceability

| Attribute | Value |
|---|---|
| Rule ID | R-09 |
| Purpose | Keep documentation accurate and traceable; protect approved documents. |
| Scope | Documentation under docs/ |
| Governing source | LAB-04 §04.8; LAB-05 QG-10; LAB-02 §6 |
| Enforcement | A; A+: HK-03 (approved documents); B: CODEOWNERS |
| Version | FCP 0.2.0 |

## Mandatory Requirements
- Every specification, design, plan, report, and release record carries its EP-ID, and TASK-ID where applicable.
- A document is approved only when the Human Owner approves it in GitHub; agents write `status: draft` and never mark a document approved.
- Approved specifications and architecture change only through a change request (SK-04).
- Keep the traceability chain: request → specification → design → task → commit → tests → evidence → release.

## Prohibited Actions
- Editing an approved specification or architecture document directly.
- Recording decisions that were not made by the deciding authority.

## Verification
- Traceability records maintained by the Documentation Engineer (SK-15).

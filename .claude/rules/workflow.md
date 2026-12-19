# R-03 – Engineering Workflow

| Attribute | Value |
|---|---|
| Rule ID | R-03 |
| Purpose | Follow the LAB-04 lifecycle, states, and handoffs without skipping stages. |
| Scope | All sessions |
| Governing source | LAB-04 §04.2–§04.4, §04.7; LAB-03 §03.7 |
| Enforcement | A; B: factory/pr-hygiene (approved specification linked); C: AP-1 |
| Version | FCP 0.2.0 |

## Mandatory Requirements
- Work progresses S0 → S1 → S2 → S3 → S4 → S5 → S6 → S6B → S7 → S8A → S8B → S9. A stage starts only when its entry conditions are met.
- Implementation (S4) starts only from an approved specification (AP-1) and, where required, approved architecture (AP-2).
- Use only the LAB-04 states (INTAKE … CLOSED, plus BLOCKED, REWORK_REQUIRED, CANCELLED, REJECTED) and only the transitions LAB-04 allows.
- Every material handoff uses the LAB-03 envelope (SK-02) and is acknowledged by the receiver.
- Keep execution complete, verification complete, approval complete, and closed distinct. Submitting work is not verifying it.

## Prohibited Actions
- Skipping a stage or changing a state to make work look complete.
- Starting implementation from an unapproved or draft specification.
- Treating a transmitted handoff as accepted before acknowledgment.

## Verification
- Pull requests link the approved specification (A-03).
- State changes are visible on the GitHub issue (LAB-07 H-08).

---
name: documentation-traceability
description: "Maintain traceability records and change logs (QG-10, LAB-04 \u00a704.8). Used by: Documentation Engineer. (SK-15)"
---
# SK-15 – documentation-traceability

Owner: Human Owner. Version: FCP 0.2.0. This skill carries no authority and grants no permissions.

Templates: `templates/traceability.md`

## Invocation Conditions
- A task, release, or decision is completed and must be reflected in records.

## Inputs
- Approved documents, merged PRs, evidence, releases.

## Procedure
1. Update `docs/traceability/<EP-ID>.md` from `templates/traceability.md`: request → requirement → design → task → commit → tests → evidence → release.
2. Flag broken links in the chain as BLOCKER_REPORTs.
3. Update operational documentation from approved sources only.

## Outputs
- Traceability matrix and documentation updates.

## Quality Checks
- Every row cites its source.

## References
- LAB-04 §04.8; LAB-05 QG-10

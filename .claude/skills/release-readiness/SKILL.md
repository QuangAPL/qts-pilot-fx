---
name: release-readiness
description: "Prepare release readiness, staging record, and controlled release plan (S7\u2013S8, QG-08, QG-09). Used by: Release Manager. (SK-14)"
---
# SK-14 – release-readiness

Owner: Human Owner. Version: FCP 0.2.0. This skill carries no authority and grants no permissions.

Templates: `templates/release-plan.md`

## Invocation Conditions
- A merged change set is proposed for release.

## Inputs
- Merged commits, gate results, evidence, artifacts and digests.

## Procedure
1. Identify the release candidate by tag or artifact digest built from a merged commit.
2. Verify every required gate is OPEN for that commit; list evidence links.
3. Prepare `docs/releases/<version>/readiness.md` and the staging checklist of critical business workflows.
4. Prepare `release-plan.md` from `templates/release-plan.md`: exposure group, expansion stages, thresholds, monitoring period, rollback triggers and owner; Shadow Mode for financial risk or fraud functionality, or a request for a Human Owner alternative.
5. Request AP-7 and AP-8 from the Human Owner; never deploy or tag.

## Outputs
- Readiness report, release plan, rollback plan, release notes.

## Quality Checks
- Rollback plan exists; thresholds are quantitative.

## References
- LAB-05 QG-08, QG-09; LAB-04 §04.3 8–9

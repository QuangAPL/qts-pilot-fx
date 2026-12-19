---
name: security-review
description: "Review security-relevant changes, scans, container images, and SBOMs (QG-06). Used by: Security Reviewer. (SK-13)"
---
# SK-13 – security-review

Owner: Human Owner. Version: FCP 0.2.0. This skill carries no authority and grants no permissions.

Templates: `templates/security-review.json`

## Invocation Conditions
- The change matches security-relevant paths, or the intake marked QG-06 applicable; dedicated review session at the candidate SHA.

## Inputs
- Candidate SHA, diff against main, scan reports, SBOMs, image digests, architecture.

## Procedure
1. Verify the detached HEAD equals the candidate SHA; otherwise INCONCLUSIVE.
2. Review authentication, authorization, input validation, data protection, logging of sensitive data, secrets handling, and dependency changes.
3. Review secret, dependency, and container-image scan results by image digest against the approved severity threshold (QG06-C02).
4. Confirm an SBOM exists for every built image (QG06-C03) and the image baseline (QG06-C05).
5. Record findings and outcome in `security-review.json` (`templates/security-review.json`); risk acceptance is for the Human Owner (AP-5).

## Outputs
- `security-review.json`.

## Quality Checks
- Each finding has severity, location, and remediation; outcome maps to the gate decision.

## References
- LAB-05 QG06-C01–C05; LAB-07 §07.8.3A

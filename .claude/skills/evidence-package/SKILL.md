---
name: evidence-package
description: "Assemble the evidence package (A-05, A-07) for the tested revision. Used by: Independent QA. (SK-11)"
---
# SK-11 – evidence-package

Owner: Human Owner. Version: FCP 0.2.0. This skill carries no authority and grants no permissions.

Templates: `templates/manifest.yaml`

## Invocation Conditions
- After a QA assessment, before publication.

## Inputs
- QA results, artifacts, environment details.

## Procedure
1. Create `.evidence-out/evidence/<EP-ID>/<SHA>/` with `manifest.yaml`, `qa-verdict.json`, and `artifacts/`.
2. Fill `manifest.yaml` from `templates/manifest.yaml` with every LAB-02 Gate 06 field.
3. Reference every artifact by relative path; remove or mask sensitive data.
4. Do not publish yourself: authoritative publication is the ID-QA CI publish job (`publish-evidence`).

## Outputs
- Evidence directory ready for publication.

## Quality Checks
- All manifest fields present; paths resolve; SHA consistent across files.

## References
- LAB-06 §06.13.5, §06.13.7; LAB-05 QG05-C02, C07

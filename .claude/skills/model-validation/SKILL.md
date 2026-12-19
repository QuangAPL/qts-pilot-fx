---
name: model-validation
description: "Validate an AI model or decision-logic change against approved thresholds (QG-05M). Used by: Independent QA. (SK-12)"
---
# SK-12 – model-validation

Owner: Human Owner. Version: FCP 0.2.0. This skill carries no authority and grants no permissions.

Templates: `templates/model-validation.yaml`

## Invocation Conditions
- The change touches model-change paths in `.factory/applicability.yaml` or the intake marked QG-05M applicable.

## Inputs
- Model version, dataset versions, approved metrics and thresholds.

## Procedure
1. Confirm thresholds were approved by the Human Owner; if not, outcome INCONCLUSIVE.
2. Run the evaluation on the approved, versioned datasets at the candidate SHA.
3. Record metrics with confidence information; for eKYC record FAR, FRR, APCER, BPCER, and document-field accuracy per approved threshold.
4. Compare each metric to its threshold; any miss blocks the gate.
5. Write `model-validation.yaml` from the template into the evidence directory.

## Outputs
- `model-validation.yaml`.

## Quality Checks
- Every approved threshold has a measured value and pass/fail.

## References
- LAB-05 QG05M-C01, C02

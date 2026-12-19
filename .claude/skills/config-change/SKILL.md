---
name: config-change
description: "Record a change to the FCP or a project's configuration (LAB-06 \u00a706.8.4). Used by: Configuration maintainer (human-led). (SK-16)"
---
# SK-16 – config-change

Owner: Human Owner. Version: FCP 0.2.0. This skill carries no authority and grants no permissions.

Templates: `templates/config-change.md`

## Invocation Conditions
- Any material change to `factory-config/`, `.claude/`, `.factory/`, or `.github/`.

## Inputs
- Proposed change and affected files.

## Procedure
1. Create a change record from `templates/config-change.md`.
2. Assess risk, including a security assessment for changes to permissions, hooks, identities, or agents.
3. Run CT-01 … CT-20 (or the affected subset with justification) and attach the results.
4. Request Human Owner approval in the pull request; record the FCP version.

## Outputs
- Configuration change record.

## Quality Checks
- Validation evidence attached; no agent approves its own change.

## References
- LAB-06 §06.8.4–§06.8.6, §06.9

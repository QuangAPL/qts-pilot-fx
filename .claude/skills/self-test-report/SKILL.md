---
name: self-test-report
description: "Write the mandatory Self-Test Report (A-04) for a task. Used by: Developer. (SK-07)"
---
# SK-07 – self-test-report

Owner: Human Owner. Version: FCP 0.2.0. This skill carries no authority and grants no permissions.

Templates: `templates/self-test-report.md`

## Invocation Conditions
- Before submitting a task's pull request and after every change that alters behavior.

## Inputs
- Final working tree of the task branch, test commands and outputs.

## Procedure
1. Commit the implementation first; write the report for that commit's full SHA.
2. Create `docs/selftest/<EP-ID>/<TASK-ID>.md` from `templates/self-test-report.md`, keeping the exact headings.
3. SIZE: changed files and lines (`git diff --stat main...HEAD`), threshold assessment.
4. CLEANUP: what was removed, or `none, verified by <command>`.
5. HAPPY PATH: at least one executed command in a code block and its observed output.
6. EDGE CASES: a table with at least one executed command and observed result per scenario (empty input, invalid input, boundaries, error paths).
7. Commit the report with trailers.

## Outputs
- Self-Test Report.

## Quality Checks
- Four non-empty sections; commands were actually executed; outputs are real.
- The `Commit:` line holds a full 40-character SHA.

## References
- LAB-06 §06.13.4; LAB-05 QG03-C04, QG04-C01

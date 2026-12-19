# R-06 – Git Workflow

| Attribute | Value |
|---|---|
| Rule ID | R-06 |
| Purpose | Keep branches, commits, and pull requests traceable and reviewable. |
| Scope | All sessions |
| Governing source | LAB-05 QG-03, QG-07; LAB-06 §06.13.1–§06.13.3 |
| Enforcement | A; A+: deny rules, HK-02; B: factory/pr-hygiene, ruleset on main |
| Version | FCP 0.2.0 |

## Mandatory Requirements
- One task per branch. Branch name: `ep-NNNN/task-NNNN-<slug>` (A-01).
- Every agent-authored commit carries the trailers `Agent-Role`, `EP-ID`, `Task-ID` (A-02).
- Pull request title `[<EP-ID>][<TASK-ID>] <summary>`; body links the approved specification, states scope, links the Self-Test Report, and justifies size above ~400 changed lines (A-03).
- Keep the branch up to date with `main` through a merge or rebase of the task branch only.

## Prohibited Actions
- Pushing to `main`, `factory/evidence`, or release tags.
- Force pushing or rewriting published history.
- Mixing unrelated changes in one branch or pull request.

## Verification
- factory/pr-hygiene checks branch name, references, size, and trailers.

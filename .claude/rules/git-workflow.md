# R-06 – Git Workflow

| Attribute | Value |
|---|---|
| Rule ID | R-06 |
| Purpose | Keep branches, commits, and pull requests traceable and reviewable. |
| Scope | All sessions |
| Governing source | LAB-05 QG-03, QG-07; LAB-06 §06.13.1–§06.13.3 |
| Enforcement | A; A+: deny rules, HK-02; B: factory/pr-hygiene, ruleset on main |
| Version | FCP 0.2.1 |

## Mandatory Requirements
- One task per branch. Branch name: `ep-NNNN/task-NNNN-<slug>` (A-01).
- Lifecycle documents (ADR-0004): Project Charter on `charter/<slug>`, title `charter: <summary>`; specification (S1) on `ep-NNNN/spec-<slug>`, title `[<EP-ID>] spec: <summary>`; architecture (S2) on `ep-NNNN/arch-<slug>`, title `[<EP-ID>] arch: <summary>`. Such a pull request changes only its own document area and needs no task or Self-Test Report.
- Every pull request is opened by a factory identity; the Human Owner approves by review and never authors pull requests to `main` (ADR-0004 §1).
- Every agent-authored commit carries the trailers `Agent-Role`, `EP-ID`, `Task-ID` (A-02); lifecycle-document commits carry `Agent-Role` and, except for the Charter, `EP-ID`.
- Pull request title `[<EP-ID>][<TASK-ID>] <summary>`; body links the approved specification, states scope, links the Self-Test Report, and justifies size above ~400 changed lines (A-03).
- Keep the branch up to date with `main` through a merge or rebase of the task branch only.

## Prohibited Actions
- Pushing to `main`, `factory/evidence`, or release tags.
- Force pushing or rewriting published history.
- Mixing unrelated changes in one branch or pull request.

## Verification
- factory/pr-hygiene checks branch name, references, size, and trailers.

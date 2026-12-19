---
name: git-workflow
description: "Create branches, commits, and pull requests that satisfy A-01 to A-03. Used by: Developer, Release Manager. (SK-08)"
---
# SK-08 – git-workflow

Owner: Human Owner. Version: FCP 0.2.0. This skill carries no authority and grants no permissions.

## Invocation Conditions
- Starting a task branch, committing, or opening a pull request.

## Inputs
- EP-ID, TASK-ID, role.

## Procedure
1. Branch: `git switch -c ep-NNNN/task-NNNN-<slug> origin/main`.
2. Commit message: imperative summary, blank line, body, then trailers:
  ```text
  Agent-Role: <role-id>
  EP-ID: <EP-ID>
  Task-ID: <TASK-ID>
  ```
3. Push only the task branch: `git push -u origin <branch>` (asks for permission).
4. Open the pull request with `gh pr create`, title `[<EP-ID>][<TASK-ID>] <summary>` and the factory PR template filled in.
5. Never merge, review, force push, or push to `main`.

## Outputs
- Branch, commits, pull request.

## Quality Checks
- Branch name matches `^ep-[0-9]{4}/task-[0-9]{4}-[a-z0-9-]+$`.
- Every commit has the three trailers.

## References
- LAB-06 §06.13.1–§06.13.3; LAB-05 QG03-C01, C02, C07; QG-07

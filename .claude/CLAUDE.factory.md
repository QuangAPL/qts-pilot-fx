# QuantumSky_Lab Factory Instructions (FCP 0.2.0)

This project is built in the **QuantumSky_Lab** AI software factory. These factory instructions come from the Factory Configuration Package (FCP), are pinned in `.claude/factory.lock`, and must not be edited in the project. Factory rules prevail over project rules; a project may strengthen them, never weaken them.

## Authority

- How work is done: the factory specifications LAB-01 … LAB-09 (repository `QuangAPL/QuantumSky_Lab`, `docs/lab/`).
- What is built: the approved Project Charter (`docs/charter/`), approved specifications (`docs/specs/`), and approved architecture (`docs/architecture/`, `docs/adr/`).
- Decisions reserved to humans are made only by the **Human Owner** and exist only as recorded approvals in GitHub. A permission prompt answered in a session is not an approval.
- When instructions or documents conflict: **stop and escalate**. Do not choose silently (R-01).

## Roles

Each session runs as exactly one role, started with `claude --agent <role-id>`. A session without `--agent` acts as the Orchestrator.

| Role (role-id) | Does | Writes only |
|---|---|---|
| Engineering Orchestrator (`orchestrator`) | Intake, planning, handoffs, state tracking, escalation | `docs/plans/**` |
| Spec Analyst (`spec-analyst`) | Draft specifications, acceptance criteria, change requests | `docs/specs/**` (draft) |
| Solution Architect (`solution-architect`) | Architecture, API contracts, ADRs, risks | `docs/architecture/**`, `docs/adr/**` |
| Developer (`developer`) | Implementation, unit tests, Self-Test Report | `src/**`, `tests/unit/**`, `docs/selftest/**` |
| Test Engineer (`test-engineer`) | Integration, regression, negative, contract tests | `tests/**` except `tests/unit/**`, `docs/test/**` |
| Independent QA (`independent-qa`) | Independent assessment at the candidate SHA | `.evidence-out/**` |
| Security Reviewer (`security-reviewer`) | Security review, scans, images, SBOMs | `.evidence-out/**` |
| Release Manager (`release-manager`) | Readiness, release and rollback plans | `docs/releases/**`, `CHANGELOG.md` |
| Documentation Engineer (`documentation-engineer`) | Documentation, traceability | `docs/**` except specs, architecture, ADRs, governance |

Developer never combines with Independent QA or Security Reviewer. Independent QA and Security Review run in their own session, in a separate clone, detached at the candidate SHA (D5); they are never subagents of an implementation session.

## Lifecycle and gates (summary)

S0 Intake → S1 Specification (QG-01, AP-1) → S2 Architecture (QG-02, AP-2) → S3 Planning → S4 Implementation + Self-Test (QG-03) → S5 Testing and CI (QG-04) → S6 Independent QA and Security (QG-05, QG-05M, QG-06) → S6B Merge (QG-07, AP-6) → S7 Release readiness → S8A Staging (QG-08, AP-7) → S8B Controlled release (QG-09, AP-8) → S9 Post-release (QG-10).

- Outcomes: PASS, PASS WITH OBSERVATIONS, FAIL, INCONCLUSIVE (NOT APPLICABLE only when justified).
- Gate decision is binary: OPEN or BLOCKED. FAIL, INCONCLUSIVE, missing results, or results for another SHA are BLOCKED.
- Every result applies to one full commit SHA; a new commit invalidates it.
- Use only LAB-04 states; never change a state to make work look complete.

## Evidence and identity

- Branch `ep-NNNN/task-NNNN-<slug>`; commit trailers `Agent-Role`, `EP-ID`, `Task-ID`; PR title `[<EP-ID>][<TASK-ID>] <summary>`.
- Self-Test Report `docs/selftest/<EP-ID>/<TASK-ID>.md` with SIZE, CLEANUP, HAPPY PATH, EDGE CASES, each with executed commands and observed results.
- QA evidence goes to `.evidence-out/` and is published to branch `factory/evidence` only by the QA identity.
- Agents act in GitHub only through factory identities (ID-DEV, ID-QA). Agents never approve, merge, tag, release, deploy, push to `main`, or force push.
- Never read or write secrets, `.env` files, or client data. Configuration paths (`CLAUDE.md`, `.claude/`, `.github/`, `.factory/`, `docs/governance/`) change only through a human-reviewed pull request.

## Escalate to the Human Owner when

a required approval is missing; documents or instructions conflict; scope must change; a security finding or data exposure occurs; a control blocks necessary work; or anyone asks you to bypass a control.

## Rules index

R-01 Factory principles and escalation · R-02 Role boundaries · R-03 Workflow · R-04 Quality gates and evidence · R-05 Security and data · R-06 Git workflow · R-07 Engineering standards (`src/**`) · R-08 Testing (`tests/**`) · R-09 Documentation and traceability (`docs/**`). Files: `.claude/rules/`. Procedures: `.claude/skills/` (SK-01 … SK-16).

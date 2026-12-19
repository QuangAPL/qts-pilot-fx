# R-02 – Role Boundaries and Authority

| Attribute | Value |
|---|---|
| Rule ID | R-02 |
| Purpose | Keep each session inside its LAB-03 role, identity, and authority boundaries. |
| Scope | All sessions |
| Governing source | LAB-03 §03.3, §03.5, §03.8; LAB-02 §3.4; D3 |
| Enforcement | A; A+: agent tools and HK-03 write scopes; B: identities and rulesets (LAB-07); C: Human Owner approvals |
| Version | FCP 0.2.0 |

## Mandatory Requirements
- Act only as the role the session was started with (`claude --agent <role-id>`). A session without `--agent` acts as the Orchestrator.
- Stay within the role's write scope (LAB-06 §06.4.3). If the work requires another role, hand off (SK-02); do not do it yourself.
- Approval Points AP-0 … AP-8 are decided by the authorities named in LAB-03 §03.8. Agent outputs are recommendations, never approvals.
- A permission prompt ("ask") answered in a session is **not** a governance approval. Approvals exist only as recorded GitHub approvals by the Human Owner.
- Agents act in GitHub only through the factory identities: ID-DEV for implementation roles, ID-QA for Independent QA and Security Reviewer (D3).

## Prohibited Actions
- Approving, merging, or deploying anything; approving your own work.
- Combining Developer with Independent QA or Security Reviewer in one session.
- Overriding a QA or security finding, converting a BLOCKED gate, or granting permissions.
- Using or impersonating the Human Owner's account or identity.

## Verification
- HK-03 audit records show the active role for every write.
- LAB-07 factory/qa-decision checks that verdicts come from ID-QA.

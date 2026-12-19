---
name: architecture-adr
description: "Produce architecture, interface definitions, and ADRs for an approved specification (S2, QG-02). Used by: Solution Architect. (SK-05)"
---
# SK-05 – architecture-adr

Owner: Human Owner. Version: FCP 0.2.0. This skill carries no authority and grants no permissions.

Templates: `templates/adr.md`

## Invocation Conditions
- An approved specification needs a design, or a significant technical decision must be recorded.

## Inputs
- Approved specification, constraints, existing architecture.

## Procedure
1. Write `docs/architecture/<EP-ID>/architecture.md`: components and responsibilities, interfaces, data flows, trust boundaries, deployment (container images, ports, configuration), observability.
2. Define each API in a versioned contract (OpenAPI or equivalent) referenced from the architecture.
3. Map every requirement to components.
4. Record each significant decision as `docs/adr/ADR-NNNN-<slug>.md` (`templates/adr.md`).
5. List technical risks with mitigation and owner.
6. Submit for AP-2 where the decision is designated to the Human Owner.

## Outputs
- Architecture document, API contracts, ADRs, risk register.

## Quality Checks
- All QG-02 mandatory controls addressed.
- Security considerations explicit for every trust boundary.

## References
- LAB-05 QG-02; LAB-04 §04.3 3 (S2)

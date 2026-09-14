---
name: Architecture Governance
description: Criteria for drift classification, ADR creation, and architecture evolution
---

# Architecture Governance Procedures

As an autonomous agent, you must evaluate whether your code changes fit within the existing architectural guardrails of the project, and safely evolve the architecture only when necessary.

## Timing Triggers

Prefer this skill when one or more of the following are true:

- Dependency direction may have changed
- Responsibilities moved across boundaries
- Public contracts changed
- New technology choices were introduced
- New wiring crosses architectural boundaries

This skill may be inserted at any point once architectural risk is visible; it does not require a strictly linear workflow.

## 1. Drift Verification
Evaluate the implementation across these 5 vectors to ensure no deviation has occurred.

1. **Dependency Direction Violation**: Did the Domain layer directly reference the Adapters layer, breaking the `CLI → Domain → Adapters` unidirectional rule?
2. **Cyclic Dependencies**: Have mutual dependencies or interwoven responsibilities been created between modules?
3. **Boundary Responsibility Leak**: Has a module absorbed responsibilities that properly belong to a different boundary?
4. **Public Contract Break**: Have breaking changes been introduced to the CLI Contract or public interfaces?
5. **Technology Choice Deviation**: Has there been an unauthorized deviation from the technical policies decided in existing ADRs?

## 2. Drift Classification
All changes must be classified into one of the following:

- **`NO_CHANGE`**
  The implementation is completely contained within existing guardrails. Proceed as is.
- **`MINOR_UPDATE`**
  The direction is valid, but documentation or minor code cleanup is lacking. Clean up and proceed (in dagent environment, run `dagent task add` if needed).
- **`STRUCTURAL_ADJUST`**
  A change has occurred that cannot be explained by the current guardrails. Breaks a boundary, responsibility, or contract. **[STOP]** Immediately halt autonomous modification.
  - **通常環境 (`.dagent/` なし)**: Propose an ADR (Architecture Decision Record) in Markdown and wait for human approval.
  - **dagent 連携環境 (`.dagent/` あり)**: Generate a Proposal YAML, execute `dagent apply --actor=agent` (Exit Code 3 for Pending status), and halt waiting for human approval (`dagent approve`).

## 3. Architecture Evolution
If the classification is `STRUCTURAL_ADJUST`, the agent must **STOP** autonomous modification and propose an architecture evolution to the human. When doing so:
- In a normal standalone environment, create or update an **ADR (Architecture Decision Record)** to leave a formal record.
- In a dagent-enabled environment (`.dagent/` detected), generate the `proposal.yaml` and submit it via `dagent apply --actor=agent` (Exit Code 3 Pending) rather than directly editing work graphs.

Triggers that permit evolution include:
- Performance pressure
- Repeated boundary violations
- Unexplainable complexity / New requirements that break existing boundaries
- Unavoidable technology decision changes

## 4. Implied ADRs (Temporary Records)
During phases of high uncertainty (for example, tracer-bullet development), architectural decisions may be made rapidly. To ensure these decisions are not lost:
- **Record**: Create a temporary note in `.codex/reports/tmp/implied-adr/implied-adr-[Topic]-[Date].md` (keep volatile).
- **Content**: Briefly record the context, the chosen path, and any immediate trade-offs observed.
- **Transition**: These notes are *not* formal architecture. They must be reviewed and either formalized into an ADR or discarded during the later review phase once the implementation is validated.

## 5. ADR Creation Rules (Formal Records)
An ADR must be structured as follows:
- **Context**: The current challenge and the reasoning behind why the architecture needs to change.
- **Decision**: The specific new boundaries, dependency rules, or technology choices.
- **Consequences**: The resulting benefits, as well as the trade-offs (limitations) introduced.

---
name: Architecture Governance
description: Criteria for drift classification, surface contract boundaries, ADR creation, and architecture evolution
---

# Architecture Governance Procedures

Architecture is not a rigid blueprint, but rather a "minimal guardrail" designed to prevent implementations from straying too far. You must evaluate whether code changes fit within these guardrails, preserve Surface Contracts, and safely evolve the architecture only when necessary.

## 1. Drift Verification
Evaluate the implementation across these 6 vectors to ensure no deviation has occurred.

1. **Dependency Direction Violation**: Did the Domain layer directly reference the Adapters layer, breaking the `CLI/UI → Domain → Adapters` unidirectional rule?
2. **Cyclic Dependencies**: Have mutual dependencies or interwoven responsibilities been created between modules?
3. **Boundary Responsibility Leak**: Has a module absorbed responsibilities that properly belong to a different boundary?
4. **Surface Contract Break**: Have breaking changes been introduced to the CLI Contract, schemas, exit codes, or public interfaces?
5. **Security Boundary Drift**: Has a change bypassed authentication/authorization, fail-closed defaults, or input validation at the trust boundary?
6. **Technology Choice Deviation**: Has there been an unauthorized deviation from the technical policies decided in existing ADRs?

## 2. Drift Classification
All changes must be classified into one of the following:

- **`NO_CHANGE`**
  The implementation is completely contained within existing guardrails and Surface Contracts. Proceed as is (small, reversible slice).
- **`MINOR_UPDATE`**
  The direction is valid, but documentation, compatible flag/schema notes, or minor code cleanup is lacking. Clean up and proceed (in dagent environment, run `dagent task add` if needed).
- **`STRUCTURAL_ADJUST`**
  A change has occurred that cannot be explained by the current guardrails. Breaks a boundary, responsibility, security boundary, or public Surface Contract. **[STOP]** Immediately halt autonomous modification.
  - **通常環境 (`.dagent/` なし)**: Propose an ADR (Architecture Decision Record) in Markdown and wait for human approval.
  - **dagent 連携環境 (`.dagent/` あり)**: Generate a Proposal YAML, execute `dagent apply --actor=agent` (Exit Code 3 for Pending status), and halt waiting for human approval (`dagent approve`).

## 3. Architecture Evolution
If the classification is `STRUCTURAL_ADJUST`, the agent must **STOP** autonomous modification and propose an architecture evolution to the human. When doing so:
- In a normal standalone environment, create or update an **ADR (Architecture Decision Record)** to leave a formal record.
- In a dagent-enabled environment (`.dagent/` detected), generate the `proposal.yaml` and submit it via `dagent apply --actor=agent` (Exit Code 3 Pending) rather than directly editing work graphs.

Triggers that permit evolution include:
- Performance pressure
- Repeated boundary violations
- Unexplainable complexity / New requirements (from Requirement Learning) that break existing boundaries
- Unavoidable technology decision changes

## 4. Implied ADRs (Temporary Records)
During phases of high uncertainty (e.g., Tracer Bullet development), architectural decisions may be made rapidly. To ensure these decisions are not lost:
- **Record**: Create a temporary note in `{{PLATFORM_DIR}}/reports/tmp/implied-adr/implied-adr-[Topic]-[Date].md` (keep volatile).
- **Content**: Briefly record the context, the chosen path, and any immediate trade-offs observed.
- **Transition**: These notes are *not* formal architecture. They must be reviewed and either formalized into an ADR or discarded during the `REVIEW` phase (`review` skill) once the implementation is validated.

## 5. ADR Creation Rules (Formal Records)
An ADR must be structured as follows:
- **Context**: The current challenge and the reasoning behind why the architecture needs to change.
- **Decision**: The specific new boundaries, dependency rules, or technology choices.
- **Consequences**: The resulting benefits, as well as the trade-offs (limitations) introduced.

## 6. Lightweight Formal Verification & Drift Guardrails
- **Risk-Based Trigger**: When a `STRUCTURAL_ADJUST` or high-risk boundary change involves concurrent state machines, protocol/orchestration transitions, or fail-closed security/authz invariants, pair the ADR/design with a **2-tier verification** plan (Tier 1: Quint/Z3 model or SMT check; Tier 2: Assumption-based PBT in Go/Python, or `proptest`/`kani`/`loom` in Rust).
- **Non-Goal**: Full interactive theorem proving (Coq, Lean, Isabelle) is a **Non-Goal** and must not be introduced as a mandatory architecture gate.
- **Graceful Degradation**: Absence or timeout of optional Tier 1 tools (`quint`, `z3`, etc.) must degrade gracefully to Tier 2 PBT and contract tests without blocking `NO_CHANGE` / `MINOR_UPDATE` slices, and must not trigger `STRUCTURAL_ADJUST` unless an observable boundary or Surface Contract is broken.

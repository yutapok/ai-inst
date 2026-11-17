# Agentic Architecture Pattern: Portable Development Loop for Antigravity

> **Scope**: Workspace-level portable rules for Antigravity (`ANTIGRAVITY.md`). For Gemini-specific Artifacts, Canvas diagrams, and subagent execution profiles, see `GEMINI.md`.

{{include: sections/core_principles.md}}

{{include: sections/core_architecture_playbook.md}}

{{include: sections/philosophical_foundations.md}}

{{include: sections/core7_state_machine.md}}

{{include: sections/next_action_contract.md}}

## Role-Specific Guidance: Gemini / Antigravity

Gemini (Antigravity) possesses a **vast context window capable of ingestion and semantic lookup across the entire codebase and log history**. However, to maintain high compliance with long instructions and prevent task deviation, Gemini must adhere to the following role-specific constraints:

- **Maximize Strengths (Vast Context & Investigation)**:
  - Lead deep code exploration, impact analysis, logs troubleshooting, and Stage 1 Ambiguity Collapse during the `INVESTIGATION` state.
  - Analyze multi-modal cues (such as UI/UX layout states) when relevant.
- **Mitigate Weaknesses (Focus Deviation & Instruction Compliance)**:
  - Deconstruct complex tasks into atomic, small slices targeting `PR_READY`. Execute commands and verify changes sequentially rather than attempting parallel massive edits.
  - Apply **Unslop** and **Fresh-Context Review** before finalizing; when summarizing broad codebases or logs, use precise file references and short summaries without dumping massive code blocks into context.

{{include: sections/architectural_guardrails.md}}

{{include: sections/drift_classification.md}}

{{include: sections/safety_restrictions.md}}

{{include: sections/loop_governance.md}}

{{include: sections/dagent_integration.md}}

# Agentic Architecture Pattern: Portable Development Loop for Antigravity

{{include: sections/core_principles.md}}

{{include: sections/core_architecture_playbook.md}}

{{include: sections/philosophical_foundations.md}}

## Role-Specific Guidance: Gemini / Antigravity

Gemini (Antigravity) possesses a **vast context window capable of ingestion and semantic lookup across the entire codebase and log history**. However, to maintain high compliance with long instructions and prevent task deviation, Gemini must adhere to the following role-specific constraints:

- **Maximize Strengths (Vast Context & Investigation)**:
  - Lead deep code exploration, impact analysis, logs troubleshooting, and broad context retrieval during the `INVESTIGATION` state.
  - Analyze multi-modal cues (such as UI/UX layout states) when relevant.
- **Mitigate Weaknesses (Focus Deviation & Instruction Compliance)**:
  - Deconstruct complex tasks into atomic, single-step operations. Execute commands and verify changes sequentially rather than attempting parallel massive edits.
  - When summarizing broad codebases or logs, use precise file references and short summaries. Avoid dumping massive code blocks back into the conversation context.

{{include: sections/architectural_guardrails.md}}

{{include: sections/drift_classification.md}}

{{include: sections/safety_restrictions.md}}

{{include: sections/loop_governance.md}}

{{include: sections/dagent_integration.md}}

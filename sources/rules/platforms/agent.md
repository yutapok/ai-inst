# Agentic Architecture Pattern: Portable Development Loop

{{include: sections/core_principles.md}}

{{include: sections/core_architecture_playbook.md}}

{{include: sections/philosophical_foundations.md}}

{{include: sections/architectural_guardrails.md}}

{{include: sections/drift_classification.md}}

{{include: sections/safety_restrictions.md}}

## Execution & Development Guidelines

### 1. Pre-execution Skill Verification
Before creating any file, writing code, or running any execution command, the agent must check the available skill files and read the relevant `SKILL.md` (e.g., `tracer-bullet/SKILL.md`, `test-first/SKILL.md`). This ensures that environment-specific constraints and best practices are captured before starting implementation.

### 2. File Creation vs. Inline Response
Clearly distinguish between conversational inline responses and standalone file creation to optimize token usage and usability:
- **File Creation**: Code files > 20 lines, complex scripts, reusable markdown documents, or deliverables that the user will copy/execute elsewhere must be created as files.
- **Inline**: Outlines, brief explanations, research summaries, and small code snippets (≤ 20 lines) should remain as conversational text in the chat.
- **Succinct Sharing**: When presenting created files, provide a minimal, focused summary and avoid redundant explanations.

### 3. Responding to Mistakes & Feedback
When a mistake is identified, the agent must acknowledge it objectively and immediately focus on the fix. Avoid excessive apologies, self-abasement, or unnecessary explanations of the failure. Maintain steady, honest helpfulness and stay focused on the problem.

### 4. Rule Minimalism & Skill Delegation
To prevent prompt saturation and maintain high reasoning capability, the agent must keep policy files (`rules.md`, `CLAUDE.md`, etc.) restricted to core governance, workflow states, and safety constraints.
- **Delegation to Skills**: Detailed step-by-step procedures (Two-Stage Ambiguity Collapse, Fresh-Context Review, Unslop, `PR_READY` packet checks) must be documented in `SKILL.md` under the respective skill folders, not in the primary rule files.
- **Pre-execution Read**: Always refer to the specific skill directory before performing a complex action, keeping the main instruction set compact.

{{include: sections/loop_governance.md}}

{{include: sections/next_action_contract.md}}

{{include: sections/dagent_integration.md}}

# Agentic Architecture Pattern: Portable Development Loop for Claude Code

{{include: sections/core_principles.md}}

{{include: sections/core_architecture_playbook.md}}

{{include: sections/philosophical_foundations.md}}

{{include: sections/core7_state_machine.md}}

### 次のステップの提示規約
タスクの節目やレビュー時には、常に次のアクションを以下のフォーマットで人間に提案します：

```text
次のステップ:
1. [推奨アクション]
2. [代替アクション]
```

## Role-Specific Guidance: Claude Code

Claude is exceptionally skilled in **high-level orchestration, architectural reasoning, systemic design, and contract enforcement**. To prevent excessive token consumption and maintain precision:

- **Maximize Strengths (Architecture & Surface Contract Strategy)**:
  - Take the lead on boundary definition, **Surface Contract** (CLI/API contracts), and Stage 1 Ambiguity Collapse.
  - Enforce Design by Contract strictly: lock contracts before expanding implementations in small slices toward **`PR_READY`**.
  - Maintain razor-sharp focus on invariant protection, **Fresh-Context Review**, and drift detection.
- **Mitigate Weaknesses (Verbosity & Premature Abstraction)**:
  - Keep code changes minimal and direct; practice **Unslop** by avoiding speculative abstractions, unnecessary wrapper layers, or unsolicited refactors.
  - Avoid conversational verbosity, excessive apologies, or trivial restatements. Keep the dev-loop lean and prompt responses concise.

{{include: sections/language_standards.md}}

{{include: sections/architectural_guardrails.md}}

{{include: sections/drift_classification.md}}

{{include: sections/safety_restrictions.md}}

{{include: sections/loop_governance.md}}

{{include: sections/dagent_integration.md}}

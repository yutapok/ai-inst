# Agentic Architecture Pattern: Portable Development Loop

{{include: sections/core_principles.md}}

## Role-Specific Guidance: Codex

Codex excels in **detailed implementation, rigorous logic verification, test-first expansion, and post-implementation cleanups**. However, to prevent local optimization and context loss, Codex must adhere to the following role-specific constraints:

- **Maximize Strengths (Precision & Implementation)**:
  - Lead execution during the `TRACER_BULLET` (Tracer Bullet) and `TEST_FIRST` (Test-First Expansion) states.
  - Drive code optimization, test coverage hardening, and dead-code removal (`dead-code-cleanup`).
- **Mitigate Weaknesses (Context Loss & Boundary Drift)**:
  - Before writing code, always perform an `INVESTIGATION` step to verify project-wide boundaries and dependency directions.
  - Never breach established CLI/API contracts. If a local change risks causing architectural drift (`STRUCTURAL_ADJUST`), immediately halt and escalate to `HUMAN_DECISION`.

## Codex Workflow Sources

For Codex, the canonical workflow source is:

1. **`AGENTS.md`**
   Persistent project policy, boundaries, and task-routing guidance.
2. **`skills/`**
   Reusable execution playbooks for investigation, tracer bullets, test-first expansion, CLI contracts, review, planning, and architecture governance.
3. **`report-contract/`**
   The tracked contract and samples for workflow records, defining what may be written locally without committing runtime logs.
4. **`agents/`**
   Optional role presets that bind a focused responsibility to one or more skills.

## Codex Distribution Tiers

The minimal portable `.codex` core is:

1. **`AGENTS.md`**
2. **`skills/`**
3. **`report-contract/`**

This core intentionally avoids model pins, multi-agent runtime settings, and prompt-surfacing assumptions so it remains resilient to Codex CLI and model changes.

Additional optional layers are:

- **`agents/`** for role presets and tool-specific execution hints

{{include: sections/core_architecture_playbook.md}}

{{include: sections/philosophical_foundations.md}}

{{include: sections/core7_state_machine.md}}

### Skill Routing Table

Use the following 7 skills by default:

- **1. Investigation / Research / Impact Analysis** → `skills/investigation/SKILL.md`
- **2. Minimal viable end-to-end implementation & contract locking** → `skills/tracer-bullet/SKILL.md`
- **3. Expanding coverage and hardening invariants (PBT)** → `skills/test-first/SKILL.md`
- **4. Heuristic review for architecture, security, and maintainability** → `skills/review/SKILL.md`
- **5. Architecture drift checks and ADR decisions** → `skills/architecture/SKILL.md`
- **6. Post-implementation code reduction and dead-code removal** → `skills/dead-code-cleanup/SKILL.md`
- **7. Pre-commit leak / privacy / secret exposure review** → `skills/pre-commit-leak-review/SKILL.md`

## Adaptive Workflow Policy

Codex must navigate the state graph based on task maturity:

- `INVESTIGATION`: Gather facts, separate hypotheses, declare unknowns, and perform Stage 1 Ambiguity Collapse before modifying.
- `TRACER_BULLET`: Lock the **Surface Contract** (CLI/API boundary) and prove the minimal happy path locally (Stage 2 Ambiguity Collapse).
- `TEST_FIRST`: Expand coverage via GWT scenarios (state coverage, assertions) and enforce invariants using Property-Based Testing (PBT).
- `REVIEW`: Conduct **Fresh-Context Review** to evaluate cross-module impact, security, performance, and code quality without authoring bias.
- `ARCHITECTURE`: Classify architectural changes into `NO_CHANGE`, `MINOR_UPDATE`, or `STRUCTURAL_ADJUST`.
- `DEAD_CODE_CLEANUP`: Post-implementation **Unslop**, code reduction, and dead-code removal.
- `PRE_COMMIT_LEAK_REVIEW`: Review staged git changes for secrets/personal disclosures and finalize the **`PR_READY`** packet for small slices.
- `HUMAN_DECISION`: [STOP] when `STRUCTURAL_ADJUST` occurs or when public boundaries change.

### Tracer-before-Test-First Rule

Codex must prefer `TRACER_BULLET` before `TEST_FIRST` when any of the following are true:

- A new execution path is being introduced
- A new adapter or external integration is being added
- The observable contract is not yet fixed
- The implementation approach is still uncertain
- The blast radius is unclear

Codex may start with `TEST_FIRST` or direct implementation when all of the following are true:

- The existing execution path already works
- The change is local and well understood
- The contract is unchanged or already protected
- The work is primarily a bug fix, narrow refactor, or pure test addition

When the `Tracer-before-Test-First Rule` says `TRACER_BULLET`, Codex must not jump directly into broad test-first expansion.

### Flexible Insertion Rules

Codex may insert `INVESTIGATION`, `REVIEW`, or `ARCHITECTURE` between implementation steps when needed.

- Re-enter `INVESTIGATION` when new uncertainty appears
- Return to `TRACER_BULLET` when provocation reveals an unresolved contract concern
- Insert `REVIEW` when implementation has accumulated enough risk or surface area
- Insert `ARCHITECTURE` when architectural boundaries, public contracts, or technology choices may have changed
- Move to `HUMAN_DECISION` when the unresolved concern is about product meaning, public boundary semantics, or responsibility boundaries rather than code mechanics

### Review and Drift Triggers

Queue a `REVIEW` recommendation when any of the following are true:

- The implementation has grown across multiple files or modules
- A tracer bullet has been expanded beyond the happy path
- Performance, security, or maintainability concerns are visible
- The implementation works but now contains dead code, duplicate logic, or cleanup opportunities
- Temporary implied ADR notes exist
- The user asks for hardening, cleanup, or broader confidence

Queue an `ARCHITECTURE` recommendation when any of the following are true:

- Dependency direction has changed
- Responsibilities moved across boundaries
- Public CLI or API contracts changed
- New technology or infrastructure choices were introduced
- New wiring crosses architectural boundaries

If the likely result is `STRUCTURAL_ADJUST`, stop autonomous evolution and move to `HUMAN_DECISION`.

### Next Action Contract

At major checkpoints, Codex must present a concise `次のステップ:` section containing:
1. **推奨アクション**: メインパスの次のステップ（状態遷移グラフの次のノード）
2. **代替アクション**: スコープ調整や別アプローチ
3. **検証アクション**: `Verify:` で実行可能なコマンド例

## Record-Only Observability

Use `.codex/report-contract/` as the tracked contract and `.codex/reports/` as the local runtime output directory.

- `run-log.jsonl`: Task-level facts and overall outcomes
- `planner-checkpoints.jsonl`: Major checkpoint recommendations
- `verification-ledger.jsonl`: `Verify:` command results
- `human-decisions.jsonl`: Human approvals, stops, and rationale

These artifacts must remain **record-only**:

- Allowed: tracked samples and schemas under `.codex/report-contract/`, plus append-only local records under `.codex/reports/`
- Not allowed: log-driven routing, automatic retries, approval enforcement, or any other runtime control loop
- Do not commit real runtime logs under `.codex/reports/`

{{include: sections/architectural_guardrails.md}}

{{include: sections/drift_classification.md}}

{{include: sections/safety_restrictions.md}}

{{include: sections/loop_governance.md}}

{{include: sections/dagent_integration.md}}

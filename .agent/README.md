# Portable Development Loop for Antigravity

This repository implements the **Agentic Architecture Pattern (Portable Development Loop)** for Google Antigravity and other agentic development environments.

## What is this?
When working with AI coding agents, the goal is not to exhaust human context by reviewing massive amounts of generated code. Instead, we aim to stabilize the generation and review tempo—balancing speed and quality without overwhelming the developer.

To achieve this, we do not start with heavy, upfront speculation. We rely on an iterative loop:
`Build a small working piece` → `Verify behavior locally` → `Expand with higher resolution`.

## Core Philosophy
1. **Test is Specification**: The truth lies in observable behavior, not in lengthy documentation. By anchoring our regression suite to the CLI contract (inputs, outputs, and exit codes), we define exactly "what must not break."
2. **Start Small, Expand Later**: Do not aim for perfect architecture initially. Pass the minimal end-to-end path first, and abstract or decouple only when complexity demands it.
3. **Tracer Bullet First**: When uncertain, build a "tracer bullet"—the smallest viable technical path. Having something that actually runs uncovers hidden design flaws, integration gaps, and UX issues faster than any diagram.
4. **Investigate Before Modifying**: Never write code based on assumptions. Gather facts, separate them from hypotheses, and decide your next move.

## Workflow Structure
The commands in this repository are explicitly designed around **Human Inspection** breakpoints. Agents should never complete an entire feature in one massive run; they must pause and present verifiable artifacts at specific milestones.

### The 3 Core Commands

#### 1. `/mission` (Phase 1: Prove Viability)
**Purpose**: Determine the direction and build the smallest working implementation (Tracer Bullet).
- Investigates the current state.
- Defines the observable CLI Contract.
- Builds a minimum viable end-to-end path.
- **[STOP]** Waits for human inspection of the tracer bullet.

#### 2. `/expand` (Phase 2: Flesh Out Implementation)
**Purpose**: Expand the tracer bullet into robust, production-ready code using Test-Driven Development (TDD).
- Expands coverage via Examples → Contracts → Invariants.
- Iterates through a self-review and fix loop.
- **[STOP]** Waits for human inspection of tests and quality.

#### 3. `/drift-check` (Phase 3: Architectural Governance)
**Purpose**: Ensure the new code has not violated the architectural guardrails.
- Verifies 6 key constraints: dependency direction, cyclic dependencies, boundary responsibility, surface contract, security boundary, and technology choices.
- Classifies the drift as `NO_CHANGE`, `MINOR_UPDATE`, or `STRUCTURAL_ADJUST`.
- If a structural adjust is needed, it drafts an Architecture Decision Record (ADR).
- **[STOP]** Waits for human inspection and approval of the drift classification or evolution proposal.

### Checkpoint Recommendation Format

When you distribute these workflows or summarize the next move for downstream users, keep the recommendation format aligned with the Claude/Codex variants:

- Use a numbered `次のステップ:` section.
- Mark only `1.` as recommended with `（推奨）`.
- If a follow-up can be handled independently in parallel, prefix that action with `（Async）`.
- Keep the workflow state token explicit so the reader can tell whether the next move is `INVESTIGATION`, `TRACER_BULLET`, `TEST_FIRST`, `REVIEW`, `ARCHITECTURE`, `DEAD_CODE_CLEANUP`, `PRE_COMMIT_LEAK_REVIEW`, `PR_READY`, or `HUMAN_DECISION`.

Canonical example:

```markdown
Current Read: [short status if needed]

次のステップ:
1. （推奨）TRACER_BULLET: build the smallest runnable path
   Verify: make test (exit 0, contract scenarios pass)
2. REVIEW: （Async）inspect maintainability and risk
3. ARCHITECTURE: confirm the architecture still fits current guardrails
```

---

## Technical Stack & Compatibility
This framework optimizes for:
- **Modifiability & Observability**
- **Cognitive Scalability** (Keeping context demands low)
- **Governability** (Preventing AI-driven architectural decay)

While optimized for Antigravity's native primitives (Rules, Workflows, Skills), the concepts can be ported to other agentic tools.

---

## Installation (How to Add to Any Project)

This repository serves as the central manager for your Antigravity instructions. You can install the `.agent` configuration into any target project using the provided `Makefile`.

### Step 1: Install via Make
Run the following command from the root of this repository, specifying your target project's path as `DEST`:
```bash
make install DEST=/path/to/your/target/project
```

### Step 2: Ensure Directory Structure
Your target project should now have the following structure at its root:
```text
your-project/
├── .agent/
│   ├── rules.md
│   └── skills/
│       ├── investigation/SKILL.md
│       ├── tracer-bullet/SKILL.md
│       ├── test-first/SKILL.md
│       ├── review/SKILL.md
│       ├── architecture/SKILL.md
│       ├── dead-code-cleanup/SKILL.md
│       └── pre-commit-leak-review/SKILL.md
└── (your project files...)
```

### Step 3: Start Antigravity
Open the target project in Google Antigravity. The agent will automatically detect the `.agent/rules.md` file as its core system prompt.

The agent operates under **常時作動コア（CLI契約・Drift判定）** and autonomously routes tasks through **4つの作戦モード（Playbook）**:
- `Mode: InvestigationOnly`（調査・仕様確認: 事実確定のみで即座に完了）
- `Mode: TracerSpike`（新技術検証: 最小E2E開通・契約固定）
- `Mode: TDD_Expand`（機能実装・バグ修正: テスト先行・不変条件保護）
- `Mode: PreCommitCleanup`（仕上げ・コミット準備: 不要コード刈り取り & 漏洩検査）

When `.dagent/` is present, it seamlessly integrates with `dagent` for task lifecycle tracking and Pending proposals on `STRUCTURAL_ADJUST`. When absent, it runs 100% standalone.

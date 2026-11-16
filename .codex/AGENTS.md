# Agentic Architecture Pattern: Portable Development Loop

## Core Principles (v3: Safe Velocity)

Our overarching goal is **Safe Velocity**: delivering verified, review-ready changes quickly *because* safety, clarity, and small slices eliminate rework.

1. **Test is Specification & Surface Contract First**
   The source of truth lies in observable behavior. Lock the **Surface Contract** (CLI/API inputs, outputs, exit codes, error classifications, data boundaries) before expanding implementation.
2. **Two-Stage Ambiguity Collapse**
   Collapse ambiguity in two explicit stages:
   - *Stage 1 (Spec & Scope)*: Clarify goal, non-goals, surface contract, and acceptance criteria before coding.
   - *Stage 2 (Execution)*: Resolve technical unknowns with a minimal local tracer spike rather than speculative up-front design.
3. **Start Small, Expand Later (Small Slices → `PR_READY`)**
   Keep every change as a small, cohesive, reviewable slice targeting `PR_READY`. Do not aim for a complete architecture from the start.
4. **Tracer Bullet First**
   When facing uncertainty, build a "tracer bullet"—the minimal technical path that works—first, and run it locally.
5. **Investigate Before Modifying**
   Do not write code based on assumptions. Gather facts, separate hypotheses, and decide the next action first.
6. **Fresh-Context Review & Unslop**
   Review diffs from an independent, fresh context (free of authoring bias), and actively strip AI slop (unused helpers, redundant comments, speculative abstractions, duplicate logic).
7. **Requirement Learning Loop**
   Feed discoveries from tests, reviews, and PR feedback back into contracts, specs, and subsequent slices so requirements sharpen continuously.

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

## Core Architecture: Invariant Core & 4 Playbook Modes

Rather than forcing all 7 skills sequentially for every trivial change, the agent operates on **two always-active core invariants** while dynamically selecting one of **4 Playbook Modes** based on user prompt and intent, driving small slices toward **`PR_READY`**:

1. **Always-Active Core Invariants**:
   - **Surface Contract Lock (CLI/API Contract)**: Observable boundaries (CLI/API inputs/outputs, exit codes, error classifications) must be locked before implementation and never broken. If broken, immediately fix.
   - **Drift Classification**: Every structural change must be strictly evaluated (`NO_CHANGE`, `MINOR_UPDATE`, `STRUCTURAL_ADJUST`).

2. **4 Playbook Modes**:
   - **`Mode: InvestigationOnly`** (調査・仕様確認 / Stage 1 Ambiguity Collapse): Fact gathering, hypothesis separation, and requirement clarification only. No code changes, skips unnecessary tests and reviews for zero-overhead completion.
   - **`Mode: TracerSpike`** (新アーキテクチャ・技術検証 / Stage 2 Ambiguity Collapse): Minimal viable end-to-end implementation and Surface Contract locking (with parallel spike arbitration when needed).
   - **`Mode: TDD_Expand`** (機能実装・バグ修正 / Small Slice): Test-first expansion (Examples → Contracts → Invariants) and property-based invariant protection, followed by Fresh-Context Review.
   - **`Mode: PreCommitCleanup`** (仕上げ・PR準備): Post-implementation **Unslop** (dead code / bloat removal), secret/leak inspection, and **`PR_READY`** packet preparation.

```mermaid
flowchart TD
    TaskStart["タスク着手<br/>(Two-Stage Ambiguity Collapse)"] --> InvariantCheck["【常時作動コア】<br/>① Surface / CLI契約の維持 (壊したら修正)<br/>② Drift判定 (STRUCTURALなら即停止)"]
    
    InvariantCheck --> ModeSelect{"プロンプト / 意図から<br/>作戦モードを自律選択"}
    
    ModeSelect -- "調査・仕様確認" --> M1["Mode: InvestigationOnly<br/>(コード変更なし・事実確定)"]
    ModeSelect -- "新アーキテクチャ・技術検証" --> M2["Mode: TracerSpike<br/>(最小E2E開通 / 契約固定)"]
    ModeSelect -- "機能実装・バグ修正" --> M3["Mode: TDD_Expand<br/>(テスト先行・小粒スライス・不変条件保護)"]
    ModeSelect -- "仕上げ・PR準備" --> M4["Mode: PreCommitCleanup<br/>(Unslop & 漏洩検査 & Fresh-Context Review)"]
    
    M1 --> TaskDone["事実確定 / 次スライスへ"]
    M2 --> M4
    M3 --> M4
    M4 --> PRReady["PR_READY<br/>(要求学習ループへ還流)"]
```

## Philosophical Foundations: The Pragmatic Programmer & Unix Philosophy

本ハーネスの設計思想は、名著『達人プログラマー（The Pragmatic Programmer）』および「Unix哲学」に深く根ざしています：

1. **曳光弾開発（Tracer Bullets / Topic 12）**:
   - 推測による巨大な設計を排し、端から端まで実際に貫通する最小の動作パス（Tracer Bullet）を最初に通す。
2. **変換プログラミングとUnix哲学（Transforming Programming / Topic 29, Shell Games / Topic 15）**:
   - 「1つのことをうまく行い、標準ストリーム（stdin/stdout/stderr）で協調させる」。
   - **stdout**: マシン可読ストリームデータ（NDJSON/整形テキスト）専用。後続コマンドへパイプ結合（`cmdA | cmdB => C`）。
   - **stderr**: 人間向けログ、トレース、警告、エラー診断専用。
   - **stdin**: パイプ入力データの受け入れ。
3. **契約による設計と決定論的アンカー（Design by Contract / Topic 23）**:
   - 振る舞いの正解をCLI契約（入出力・終了コード・不変条件）として決定論的にロックする。
   - 非決定論的に探索・コード生成を行うLLMに対し、決定論的な回帰テストの防壁を提供することで、安全かつ大胆な自律実装・リファクタリングを可能にする。
4. **平文と手元再現性（The Power of Plain Text / Topic 14, Ruthless Testing / Topic 41）**:
   - テストコードの中だけに閉じるのではなく、開発者自身がローカルターミナルでそのまま叩いてパイプ検証できる再現性（Human Reproducibility）を第一級市民とする。
   - `TRACER_BULLET` 開通時には、人間が手元で実行できるワンライナー（`Verify: ...`）の提示と実動確認を義務付ける。
5. **ソフトウェアのエントロピー制御（Don't Live with Broken Windows / Topic 4, Orthogonality / Topic 10）**:
   - 境界の逸脱や契約破壊を `DriftCheck` で即座に検知し、制御不能なアーキテクチャの劣化を未然に防ぐ。仕様拡張は `NO_CHANGE` / `MINOR_UPDATE` / `STRUCTURAL_ADJUST` として規律を持って行う。

## Core 7 Skills & State Machine

Codex operates on **7 Core Skills** connected as an explicit execution state graph:

```mermaid
stateDiagram-v2
    [*] --> INVESTIGATION: 開始
    
    %% Forward Core Loop
    INVESTIGATION --> TRACER_BULLET: 事実確定 (FACTS_ESTABLISHED)
    TRACER_BULLET --> TEST_FIRST: 最小E2E開通 & 契約固定 (CONTRACT_LOCKED)
    TEST_FIRST --> REVIEW: 敵対的セルフレビュー (TESTS_EXPANDED)
    REVIEW --> ARCHITECTURE: 品質クリア (QUALITY_CLEARED)
    
    %% Back Edge & Shortcuts
    REVIEW --> TRACER_BULLET: 欠陥発見・契約差し戻し (DEFECT_FOUND)
    REVIEW --> DEAD_CODE_CLEANUP: YAGNI刈り取り (CLEANUP_TRIGGERED)
    INVESTIGATION --> TEST_FIRST: 既知パス修正 (KNOWN_PATH_BUGFIX)
    INVESTIGATION --> ARCHITECTURE: 大規模境界事前調査 (LARGE_BOUNDARY_STUDY)
    INVESTIGATION --> REVIEW: 監査のみ (AUDIT_ONLY)
    ARCHITECTURE --> TRACER_BULLET: 設計スパイク検証 (SPIKE_PROTOTYPE)
    
    %% Drift Governance & Cleanups
    ARCHITECTURE --> HUMAN_DECISION: 【STOP】 構造的変更 (STRUCTURAL_ADJUST)
    ARCHITECTURE --> DEAD_CODE_CLEANUP: 境界維持・ドキュメント更新 (NO_CHANGE_OR_MINOR)
    
    DEAD_CODE_CLEANUP --> PRE_COMMIT_LEAK_REVIEW: 不要コード刈り取り完了 (CLEANUP_DONE)
    PRE_COMMIT_LEAK_REVIEW --> INVESTIGATION: 次のサイクルへ (CYCLE_COMPLETE)
    PRE_COMMIT_LEAK_REVIEW --> [*]: コミット準備完了
    HUMAN_DECISION --> [*]: 人間判断待ち
```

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

## Architectural Guardrails

Architecture is not a "perfect blueprint" but a "minimal set of constraints to prevent excessive drift."

- **Preserve Observable Boundaries**: Define and lock the contract (CLI inputs/outputs, exit codes, error classifications) before implementation, and do not break it.
- **Dependency Direction**: Strictly adhere to unidirectional dependencies: `CLI/UI → Domain → Adapters`.
- **No Cyclic Dependencies**: Do not create circular references between modules.
- **Minimal Boundaries**: Keep the structure simple; do not prematurely split into components until the scope demands it.

## Drift Classification

Every change must be evaluated and classified into one of three categories:

| Classification | State | Action (通常環境) | Action (dagent 連携環境) |
|---|---|---|---|
| **NO_CHANGE** | 既存契約・境界・依存ルールの範囲内 | そのまま実装を続行 | そのまま実装を続行 |
| **MINOR_UPDATE** | 軽微なドキュメント修正、同一フェーズ内の作業タスク追加 | クリーンアップして続行 | 必要に応じて `dagent task add` を行い続行 |
| **STRUCTURAL_ADJUST** | 新規コンポーネント/フェーズ、依存関係の変更、公開契約破壊 | **[STOP]** 人間に ADR（設計決定記録）を提示して承認待ち | **[STOP]** `proposal.yaml` を生成し `dagent apply --actor=agent` を実行（Pending化）。人間に承認を促して停止 |

## 7 Safety Principles & Restrictions

### The 7 Safety Principles (7つの安全原則)
To achieve **Safe Velocity** without compromising reliability or security:
1. **Investigate Before Modifying**: Gather facts and separate hypotheses before touching code; never edit on unverified assumptions.
2. **Surface Contract First**: Lock observable boundaries (CLI/API I/O, exit codes, error classes) before expanding implementation.
3. **Two-Stage Ambiguity Collapse**: Collapse spec ambiguity before coding (Stage 1) and technical ambiguity via minimal tracer spikes (Stage 2).
4. **Small Slices & `PR_READY` Goal**: Deliver cohesive, reviewable small slices; treat `PR_READY` (verified, clean, leak-free) as the coding terminal goal.
5. **Test as Invariant & Evidence**: Protect state coverage, assertions, and invariants (PBT), and cite only observed command/test outputs.
6. **Fresh-Context Review & Unslop**: Review diffs in a fresh, independent context and strip AI slop (unused code, bloat, speculative wrappers).
7. **Drift Gate & Least Privilege**: Halt immediately on `STRUCTURAL_ADJUST` for human decision (ADR / dagent Proposal), and strictly enforce least-privilege boundaries.

### Prohibited Destructive Actions
The following destructive actions are strictly prohibited without explicit human confirmation:
- Mass file deletion
- Widespread filesystem rewrites
- External side effects (e.g., executing structural changes on live infrastructure)
- Committing or exposing secrets, credentials, PII, or internal-only host details

## Loop Governance, Requirement Learning & PR Goal

To practice robust Loop Engineering and ensure reliable autonomous execution, the agent must adhere to the following execution loop rules:

### 1. Autonomous Retry Loop
When a command, test, or build fails, the agent must not immediately halt or prompt the user for help. Instead, it must autonomously initiate a self-correction loop:
1. **Analyze**: Inspect the error logs, trace output, and recent code changes.
2. **Hypothesize**: Formulate a clear hypothesis about the root cause of the failure.
3. **Execute & Verify**: Implement the corrected logic and re-run the verification command.

### 2. Infinite Loop & Stalling Prevention
To prevent resource waste and infinite looping:
- If the self-correction loop fails to resolve the issue after **3 attempts** (or if the implementation results in the same recurring error), the agent must halt autonomous execution.
- Route the task to `HUMAN_DECISION` and present a structured summary using the following **Escalation Summary Format** (ensure all API keys, credentials, and private paths are sanitized/masked before presenting):
  ```markdown
  ### Loop Halt: [Short reason for stall]
  - **Goal**: [What the loop was trying to achieve]
  - **Failed Attempts**: [Brief list of what was tried and failed (e.g., Command X failed with Error Y)]
  - **Tested Hypotheses**: [What hypotheses were disproven]
  - **Proposed Options**:
    1. [Option A - recommended adjustment]
    2. [Option B - alternative]
  ```

### 3. Requirement Learning Loop (要求学習ループ)
Requirements evolve as code meets reality. Whenever `TRACER_BULLET`, `TEST_FIRST`, `REVIEW`, or PR feedback uncovers an implicit assumption, edge case, or boundary ambiguity:
- **Capture**: Record the clarified invariant or edge case as an executable test/contract first, and update the relevant spec/ADR/dagent task if scope shifted.
- **Feedback**: Route requirement-level ambiguities back to `INVESTIGATION` (or `HUMAN_DECISION` if `STRUCTURAL_ADJUST`) instead of silently guessing.

### 4. PR-Ready Goal & Small Slices (`PR_READY`)
The terminal goal of a coding cycle is **`PR_READY`**, not merely "edits complete":
- **Small Slices**: Keep each slice focused on one cohesive responsibility so diffs stay small and easy to review.
- **Fresh-Context Review & Unslop**: Before declaring `PR_READY`, run a fresh-context review of the diff and remove AI slop (dead code, redundant comments, speculative abstractions).
- **PR Packet**: Ensure tests pass, `Pre-Commit Leak Review` is clean, and a concise summary + `Verify:` command is ready for `dagent review` / human PR review.

## Optional Control Plane Integration (dagent)

プロジェクトルートに `.dagent/` ディレクトリが存在する場合、本ハーネスは自動的に `dagent`（Living Work Graph）と連動します：
- **タスクライフサイクル**:
  - タスク着手時: `dagent start <task_id> --actor=agent`
  - タスク完了時: `dagent done <task_id> --actor=agent`
  - 課題スタック時 (3回リトライ失敗後): `dagent block <task_id> --reason="..." --actor=agent`
- **PRゴール化・レビュー連携 (`PR_READY` & `dagent review`)**:
  - 小粒スライスが `PR_READY` に到達したら、Fresh-Context Review と Unslop・漏洩検査の結果を添えて `dagent review`（または `dagent done`）へ連携し、PR レビューの指摘事項を要求学習ループとして次タスク・契約テストへ還流させます。
- **構造変更のガバナンス**:
  - `STRUCTURAL_ADJUST` 判定時は、Markdown の ADR を直接書く代わりに `dagent` の Proposal YAML を作成して `dagent apply --actor=agent` を実行します（Exit Code 3 で自動的に Pending となり、人間の `dagent approve` を待ちます）。
※ `.dagent/` が存在しない通常環境では、これらのコマンドは一切実行されず、完全なスタンドアロンとして動作します。

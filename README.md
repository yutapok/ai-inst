# Principles & Workflows for Autonomous Coding Agents

This repository provides the core **principles, architectural guardrails, workflows, and skills** necessary to safely and effectively introduce autonomous coding agents into a software project.

Rather than letting AI agents guess implementation details or make speculative architectural decisions, these configurations enforce a strict, test-driven development loop. They ensure that agents investigate before modifying, establish automated CLI test contracts, and seek human approval before enacting structural changes.

## Supported Agents

We provide tailored instructions and skill definitions for the leading agent platforms, generated from a single source (`sources/rules/` and `sources/skills/`):

- **`.agent`**: Generic / platform-independent rules and Core 7 skills. Compatible with CLI-based agent frameworks.
- **`.antigravity`**: Optimized for **Google Antigravity**. Restructures rules (`ANTIGRAVITY.md`, `GEMINI.md`), lifecycle hooks (`hooks.json`), and the Core 7 skills to serve as first-class primitives with Canvas-native Mermaid.js rendering.
- **`.claude`**: Optimized for **Claude Code**. Deploys `CLAUDE.md` and Core 7 skills for contract-driven architecture and lean small-slice execution.
- **`.codex`**: Optimized for **OpenAI Codex** (and similar IDE-based agents). Uses `AGENTS.md` as the canonical policy layer containing the formal state transition graph, `skills/` as reusable playbooks, `report-contract/` as the tracked runtime-record contract, and optional `agents/` presets.

## Core Design Principles (v3: Safe Velocity)

1. **Standalone First（完全な疎結合）**:
   - `ai-inst` は単体で完全に動作する汎用ハーネスです。外部ツールへのハード依存は一切なく、`.dagent/` が存在しない通常のプロジェクトでも 100% 単体で動作します。
2. **Safe Velocity & Surface Contract（安全と速度の両立・表面契約の先行固定）**:
   - 速さのために安全を削るのではなく、**Surface Contract**（CLI/API/境界の入出力・終了コード・エラー分類）を先に固定し、小粒スライスと決定論的テストで手戻りをなくすことで結果として速く安全に届けます。
3. **Two-Stage Ambiguity Collapse（2段階の曖昧さ解消）**:
   - 着手前の `TaskStart`（Stage 1 問題定義ゲート）で解決策（`How`）より先に **Who（対象者・利用文脈）と Why（Pain / JTBD / Desired Outcome / Non-Goals）** を構造化し（既知バグ修正・内部リファクタ・純テスト追加は **Lightweight Bypass** として1行確認で通過可）、Stage 2（`TRACER_BULLET`）で技術的未知を最小スパイクの局所E2E開通で解消します。推測で巨大な設計を書きません。
4. **Core Invariants（絶対コアの純化）**:
   - どんなタスク・モデルでも破ってはならない不変条件を **「Surface / CLI契約（Contract Lock）」** と **「Drift判定（Drift Classification）」** の2点に純化し、常時作動のコアガードレールとします。
5. **Playbook-Driven Modes（直列ステップから作戦モードへ）**:
   - 7つのスキルを硬直した直列 DAG で強制するのではなく、プロンプトやタスクの性質に応じて **4つの作戦モード（Playbook）** を自律選択し、コーディングタスクの終端ゴールを **`PR_READY`** へ導きます：
     - `Mode: InvestigationOnly`（課題構造化・調査 / Read-Only: 事実確定・仮説分離・コード変更なしのみで即座に完了）
     - `Mode: TracerSpike`（新アーキテクチャ・技術検証 / Stage 2: 最小E2E開通・Surface Contract固定・必要ならコンペ）
     - `Mode: TDD_Expand`（機能実装・バグ修正 / Small Slice: テスト先行・状態カバレッジ/PBT不変条件保護）
     - `Mode: PreCommitCleanup`（仕上げ・PR準備: **Unslop** / 不要コード刈り取り & 漏洩検査 & **Fresh-Context Review** → **`PR_READY`**）
6. **Fresh-Context Review, Unslop & 要求学習ループ（Requirement Learning Loop）**:
   - 実装時の思い込みを切り離した **Fresh-Context Review** と、AI特有の冗長コード・過剰抽象を削ぐ **Unslop** を徹底します。
   - テスト・レビュー・PRフィードバックで判明した暗黙の前提やエッジケースは、契約テストや次スライスへ還流させる **要求学習ループ** として継続的に取り込みます。
7. **PRゴール化 & Optional dagent Handshake（`PR_READY` / 小粒スライス / `dagent review` 連携）**:
   - コーディングの完了基準を「変更完了」ではなく **小粒スライス単位の `PR_READY`**（検証済み・Unslop済み・漏洩検査済み・PRパケット整備完了）とします。
   - `.dagent/` が検知された場合のみ、ライフサイクル管理、`dagent review` 連携、および `STRUCTURAL_ADJUST` 時の Proposal YAML 連携（Pending化）をオプショナルに実行します。

### 7つの安全原則（7 Safety Principles）

1. **Investigate Before Modifying**: 事実と仮説を分離し、調査なしに推測でコードを書かない。
2. **Surface Contract First**: 公開境界（CLI/API入出力・終了コード・エラー分類）を先に固定する。
3. **Two-Stage Ambiguity Collapse**: 仕様の曖昧さは着手前に、技術的曖昧さは最小スパイクで解消する。
4. **Small Slices & `PR_READY` Goal**: レビュー可能な小粒スライスに分割し、`PR_READY` を終端ゴールとする。
5. **Test as Invariant & Evidence**: 状態カバレッジ・表明・PBT で不変条件を守り、実測出力のみを根拠とする。
6. **Fresh-Context Review & Unslop**: 独立コンテキストでのレビューと不要コード・過剰抽象の刈り取りを必須とする。
7. **Drift Gate & Least Privilege**: `STRUCTURAL_ADJUST` で即停止し人間判断へ委ね、破壊的操作と機密漏洩を禁止する。

```mermaid
flowchart TD
    TaskStart["TaskStart: Stage 1 問題定義ゲート<br/>(Who / Why / Outcome / Non-Goals before How)<br/>※既知バグ・内部リファクタ・純テスト追加は1行確認"] --> InvariantCheck["常時作動コア不変条件<br/>① Surface / CLI契約の維持 (壊したら修正)<br/>② Drift判定 (STRUCTURALなら即停止)"]
    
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

## Core Concepts (The 7 Core Skills)

各作戦モードを構成する構成要素として、7つのコアスキルが定義されています：

1. **`investigation` (Investigation Methodology)**: Gather facts, separate hypotheses, and declare unknowns before modifying any code.
2. **`tracer-bullet` (Tracer Bullet & Contract Lock)**: Lock observable boundaries (CLI/API integration tests) first, then implement the minimal viable end-to-end path locally.
3. **`test-first` (Test-First Expansion)**: Expand coverage using Given/When/Then scenarios and harden invariants using Property-Based Testing (PBT).
4. **`review` (Code and Architecture Review)**: Multi-perspective heuristic review covering architectural boundaries, security, concurrency, and blast radius.
5. **`architecture` (Architecture Governance)**: Classify file and structural drift (`NO_CHANGE`, `MINOR_UPDATE`, `STRUCTURAL_ADJUST`). A `STRUCTURAL_ADJUST` immediately halts execution to propose an Architecture Decision Record (ADR) or dagent Proposal.
6. **`dead-code-cleanup` (Dead Code Cleanup)**: Post-implementation cleanup to safely remove unused, duplicate, or overly verbose code once behavior is protected.
7. **`pre-commit-leak-review` (Pre-Commit Leak Review)**: Inspect staged files and diffs for secrets, API tokens, sensitive PII, and unintended data leaks before committing.

## Drift Classification

変更の影響度は以下の3分類で厳格に判定されます：

| Classification | State | Action (通常環境) | Action (dagent 連携環境) |
|---|---|---|---|
| **NO_CHANGE** | 既存契約・境界・依存ルールの範囲内 | そのまま実装を続行 | そのまま実装を続行 |
| **MINOR_UPDATE** | 軽微なドキュメント修正、同一フェーズ内の作業タスク追加 | クリーンアップして続行 | 必要に応じて `dagent task add` を行い続行 |
| **STRUCTURAL_ADJUST** | 新規コンポーネント/フェーズ、依存関係の変更、公開契約破壊 | **[STOP]** 人間に ADR（設計決定記録）を提示して承認待ち | **[STOP]** `proposal.yaml` を生成し `dagent apply --actor=agent` を実行（Pending化）。人間に承認を促して停止 |

## Graph Engineering & Underlying State Machine

作戦モード内の各スキルの詳細な状態遷移とBack Edge（差し戻しパス）は、下位のステートマシンとして定義されています：

```mermaid
stateDiagram-v2
    [*] --> INVESTIGATION: 1. 課題・コードベース調査 (事実と仮説)
    INVESTIGATION --> TRACER_BULLET: 事実確定 (FACTS_ESTABLISHED)
    TRACER_BULLET --> TEST_FIRST: 2. 最小E2E開通 & 契約固定 (CONTRACT_LOCKED)
    TEST_FIRST --> REVIEW: 3. PBT/不変条件保護 & テスト拡張 (TESTS_EXPANDED)
    REVIEW --> ARCHITECTURE: 4. 品質・設計クリア (QUALITY_CLEARED)

    %% Back Edges & Requirements Learning Feedback
    REVIEW --> TRACER_BULLET: 欠陥発見・差し戻し (DEFECT_FOUND)
    REVIEW --> DEAD_CODE_CLEANUP: YAGNI刈り取り (CLEANUP_TRIGGERED)
    TRACER_BULLET --> INVESTIGATION: 要求曖昧・前提不足 (REQUIREMENTS_AMBIGUOUS)
    TEST_FIRST --> INVESTIGATION: 仕様ギャップ発見 (SPEC_GAP_DISCOVERED)
    REVIEW --> INVESTIGATION: 要求ドリフト発見 (REQUIREMENTS_DRIFT)

    %% Drift Governance, Cleanups & PR_READY
    ARCHITECTURE --> HUMAN_DECISION: 【STOP】 人間へのADR提案 (STRUCTURAL_ADJUST)
    ARCHITECTURE --> DEAD_CODE_CLEANUP: 5. 境界維持・ドキュメント更新 (NO_CHANGE_OR_MINOR)
    DEAD_CODE_CLEANUP --> PRE_COMMIT_LEAK_REVIEW: 6. 不要コード刈り取り完了 (CLEANUP_DONE)
    PRE_COMMIT_LEAK_REVIEW --> PR_READY: 7. PRパケット準備完了 (PR_PACKET_READY)
    PR_READY --> INVESTIGATION: PRレビュー修正要求 (PR_REVIEW_CHANGES_REQUESTED)
    PR_READY --> TRACER_BULLET: PRレビュー実装手直し (PR_REVIEW_REWORK)
    PR_READY --> [*]: コーディング完了
    HUMAN_DECISION --> [*]: 人間判断待ち
```

### Key Graph Properties
- **Back Edges**: When `review` uncovers functional flaws or performance regressions, execution explicitly routes back to `tracer_bullet` or `test_first` rather than applying ad-hoc patches.
- **Guardrail Halt (Terminal Stop)**: If `architecture` identifies a `STRUCTURAL_ADJUST`, the agent must immediately halt and escalate to `HUMAN_DECISION` with an ADR proposal (or `dagent apply` Pending when `.dagent/` exists).
- **Canvas-Native Visuals**: In Google Antigravity, diagrams are rendered natively via Gemini Canvas in Markdown artifacts without fragile browser/HTML dependencies.

## Installation

Use the included `Makefile` to install the configurations into your target project or global environment:

```bash
# Install generic .agent configs (Core 7 skills)
make install DEST=/path/to/your/project

# Install Antigravity (.antigravity) configs to a project
make install-antigravity DEST=/path/to/your/project

# Install Antigravity configs globally to Home (~/.gemini/config and ~/.gemini/antigravity-cli)
make install-home-antigravity

# Install Codex (.codex) configs to a project
make install-codex DEST=/path/to/your/project

# Install Codex core config to ~/.codex (AGENTS.md + Core 7 skills + report-contract)
make install-home-codex-core

# Install Codex config to ~/.codex with agent presets
make install-home-codex

# Install Codex minimal config to ~/.codex
make install-home-codex-minimal
```

## Structure

- **`AGENTS.md` / `ANTIGRAVITY.md` / `GEMINI.md`**: Canonical entrypoints and guardrail policies.
- **`skills/`**: The Core 7 execution playbooks across `.codex`, `.antigravity`, and `.agent`.
- **`report-contract/`**: Tracked schemas, samples, and guardrails for runtime records (`.codex/report-contract/`).
- **`agents/`**: Focused Codex agent presets (`architect.toml`, `investigator.toml`, `tester.toml`, `tracer.toml`).
- **`tools/`**: In-process contract verification utilities (e.g. `cli_linter/lint_cli.py`).

## Codex Usage Model

For Codex, prefer the following order of authority:

1. **`AGENTS.md`** for persistent repo policy, state machine transitions, and task-routing guidance
2. **`skills/`** for reusable execution playbooks (Core 7)
3. **`report-contract/`** for tracked schemas, samples, and guardrails for runtime records
4. **`agents/`** for focused presets (investigator, tracer, tester, architect)

Recommended Codex distribution tiers:

- `core`: `AGENTS.md + skills + report-contract`
- `minimal`: `AGENTS.md + skills + report-contract + agents`
- `full`: `AGENTS.md + skills + report-contract + agents`

Recommended skill routing for Codex:

- **Investigation, debugging, impact analysis, and research** -> `investigation`
- **Minimal viable end-to-end path & Contract Lock** -> `tracer-bullet`
- **Coverage expansion and invariant protection (PBT)** -> `test-first`
- **Broad review, blast radius, and triage** -> `review`
- **Architecture drift checks and ADR decisions** -> `architecture`
- **Post-implementation code reduction and dead-code removal** -> `dead-code-cleanup`
- **Pre-commit leak / privacy / secret exposure review** -> `pre-commit-leak-review`

`dead-code-cleanup` is intentionally narrower than `review`: use `review` to surface broad quality and architectural risks, and use `dead-code-cleanup` when the main question is what can now be deleted, merged, inlined, or simplified without changing intended behavior.

`make install-home-codex-core` installs the long-lived portable core: `AGENTS.md + skills + report-contract`.

`make install-home-codex-minimal` and `make install-home-codex` install `AGENTS.md + skills + report-contract + agents`.

`make install-claude DEST=/path/to/project` installs Claude Code (`CLAUDE.md` + Core 7 skills) to both project root and `.claude/`.

`make install-home-claude` installs Claude Code configs to Home (`~/.claude/`).

Use `.codex/report-contract/` for tracked samples and `.codex/reports/` for untracked runtime output. The files in `.codex/reports/` are **record-only**. They may store facts, verifications, recommendations, and human decisions, but they must not become inputs for automatic routing, retries, or approval enforcement.

## Post-Install Operator Notes

After distribution, next-step recommendations are standardized at major checkpoints using a numbered `次のステップ:` block:

- Mark only `1.` as recommended with `（推奨）`.
- When `1.` assumes code changes, add a short `Verify:` line with a local build, test, or command for the user.
- Keep `Verify:` to one command and one observation point so the user can run it without choosing among alternatives.
- When a follow-up can run independently in parallel, prefix that action with `（Async）`.
- Keep workflow state tokens explicit: `INVESTIGATION`, `TRACER_BULLET`, `TEST_FIRST`, `REVIEW`, `ARCHITECTURE`, `DEAD_CODE_CLEANUP`, `PRE_COMMIT_LEAK_REVIEW`, `HUMAN_DECISION`.
- Add `Current Read:` only when the current status is not already obvious.

Canonical format:

```markdown
Current Read: [short status if needed]

次のステップ:
1. （推奨）[WORKFLOW_STATE]: [short action]
   Verify: [one command + one observation point]
2. [WORKFLOW_STATE]: （Async）[short action]
3. [WORKFLOW_STATE]: [short action]
```

## Verification

Run the repository integration checks, bounded model checker, and optional Quint check with:

```bash
make check-sync
make test
make eval
make check-quint   # optional; skips gracefully when quint CLI is not installed
```

These checks verify that:

- Core 7 skills and rules are synchronized (`33/33` files) across `.agent`, `.antigravity`, `.claude`, and `.codex`
- Obsolete skills (`cli-contract`, `planner`, `report-observability`) are completely removed
- The state transition graph in `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, and `graph/canonical_graph.qnt` stays in sync with `graph/canonical_graph.json`
- CLI contracts, installation targets, and linter guardrails are fully enforced

### Model-Checking Findings & Verified Preconditions

The Python stdlib stateful bounded model checker ([`tools/model_checker/model_checker.py`](tools/model_checker/model_checker.py)) exhaustively explores `graph/canonical_graph.json` (`66` reachable states, `222` transitions at `max_depth=12` across `balanced`, `deep_parallel`, and `economy` profiles) and verifies 6 Safety and Liveness invariants with `0` violations:

- `STRUCTURAL_ADJUST_HALT`, `TERMINAL_HALT`, `LEAK_REVIEW_PASS_THROUGH`, `PARALLEL_ISOLATION`, `FRESH_CONTEXT_ISOLATION`, and `DEADLOCK_FREEDOM`.

Relaxed-guard and mutant self-verification tests ([`tests/integration/test_model_checker.py`](tests/integration/test_model_checker.py)) surfaced the following **critical preconditions and potential loophole candidates** (documented here without breaking changes to `graph/canonical_graph.json`):

1. **`REVIEW --(CLEANUP_TRIGGERED)--> DEAD_CODE_CLEANUP` Shortcut Loophole**:
   - **Finding**: `REVIEW` has a `SHORTCUT` edge directly to `DEAD_CODE_CLEANUP` that bypasses `ARCHITECTURE`. When the cleanup drift guard (`drift != "STRUCTURAL_ADJUST"`) is relaxed (`enforce_cleanup_drift_guard=False`), BFS produces a 3-step minimal counterexample violating `STRUCTURAL_ADJUST_HALT`:
     `INIT -> INVESTIGATION --(SHORTCUT [AUDIT_ONLY])--> REVIEW --(SHORTCUT [CLEANUP_TRIGGERED])--> DEAD_CODE_CLEANUP (drift=STRUCTURAL_ADJUST)`
   - **Required Precondition**: Agents and orchestrators MUST enforce `drift != "STRUCTURAL_ADJUST"` before taking `REVIEW -> DEAD_CODE_CLEANUP`; any `STRUCTURAL_ADJUST` drift must route through `ARCHITECTURE -> HUMAN_DECISION`.
2. **Terminal Halt & Leak-Review Gate Preconditions**:
   - `HUMAN_DECISION` must remain an absorbing terminal state (`halted=True`, no outgoing transitions).
   - `PR_READY` must only be entered from `PRE_COMMIT_LEAK_REVIEW`, and `PR_READY` rework back-edges (`INVESTIGATION` / `TRACER_BULLET`) must reset `leak_review_passed=False` and clear prior drift.
3. **Isolation Preconditions**:
   - `SINGLE_AGENT`, `WORKSPACE_MUTATE`, and `arena_policy.require_isolated_branches=True` nodes must reject shared (`inherit`) workspace parallel dispatch (`PARALLEL_ISOLATION`).
   - `REVIEW` (`fresh_context=True`, `exclude_author_reasoning=True`) must reject inherited author reasoning (`FRESH_CONTEXT_ISOLATION`).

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

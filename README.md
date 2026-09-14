# Principles & Workflows for Autonomous Coding Agents

This repository provides the core **principles, architectural guardrails, workflows, and skills** necessary to safely and effectively introduce autonomous coding agents into a software project.

Rather than letting AI agents guess implementation details or make speculative architectural decisions, these configurations enforce a strict, test-driven development loop. They ensure that agents investigate before modifying, establish automated CLI test contracts, and seek human approval before enacting structural changes.

## Supported Agents

We provide tailored instructions and skill definitions for the leading agent platforms:

- **`.agent`**: Generic / platform-independent rules and Core 7 skills. Compatible with CLI-based agent frameworks.
- **`.antigravity`**: Optimized for **Google Antigravity**. Restructures rules (`ANTIGRAVITY.md`, `GEMINI.md`), lifecycle hooks (`hooks.json`), and the Core 7 skills to serve as first-class primitives with Canvas-native Mermaid.js rendering.
- **`.codex`**: Optimized for **OpenAI Codex** (and similar IDE-based agents). Uses `AGENTS.md` as the canonical policy layer containing the formal state transition graph, `skills/` as reusable playbooks, `report-contract/` as the tracked runtime-record contract, and optional `agents/` presets.

## Core Design Principles

1. **Standalone First（完全な疎結合）**:
   - `ai-inst` は単体で完全に動作する汎用ハーネスです。外部ツールへのハード依存は一切なく、`.dagent/` が存在しない通常のプロジェクトでも 100% 単体で動作します。
2. **Core Invariants（絶対コアの純化）**:
   - どんなタスク・モデルでも破ってはならない不変条件を **「CLI契約（Contract Lock）」** と **「Drift判定（Drift Classification）」** の2点に純化し、常時作動のコアガードレールとします。
3. **Playbook-Driven Modes（直列ステップから作戦モードへ）**:
   - 7つのスキルを硬直した直列 DAG で強制するのではなく、プロンプトやタスクの性質に応じて **4つの作戦モード（Playbook）** を自律選択します：
     - `Mode: InvestigationOnly`（調査・仕様確認: コード変更なし・事実確定のみで即座に完了）
     - `Mode: TracerSpike`（新アーキテクチャ・技術検証: 最小E2E開通・契約固定・必要ならコンペ）
     - `Mode: TDD_Expand`（機能実装・バグ修正: テスト先行・実装・不変条件保護）
     - `Mode: PreCommitCleanup`（仕上げ・コミット準備: 不要コード刈り取り & 漏洩検査）
4. **Optional dagent Handshake（環境に応じた分岐）**:
   - `.dagent/` が検知された場合のみ、ライフサイクル管理および `STRUCTURAL_ADJUST` 時の Proposal YAML 連携（Pending化）をオプショナルに実行します。

```mermaid
flowchart TD
    TaskStart["タスク着手"] --> InvariantCheck["【常時作動コア】<br/>① CLI契約の維持 (壊したら修正)<br/>② Drift判定 (STRUCTURALなら即停止)"]
    
    InvariantCheck --> ModeSelect{"プロンプト / 意図から<br/>作戦モードを自律選択"}
    
    ModeSelect -- "調査・仕様確認" --> M1["Mode: InvestigationOnly<br/>(コード変更なし・事実確定)"]
    ModeSelect -- "新アーキテクチャ・技術検証" --> M2["Mode: TracerSpike<br/>(最小E2E開通 / 必要ならコンペ)"]
    ModeSelect -- "機能実装・バグ修正" --> M3["Mode: TDD_Expand<br/>(テスト先行・実装・不変条件保護)"]
    ModeSelect -- "仕上げ・コミット準備" --> M4["Mode: PreCommitCleanup<br/>(不要コード刈り取り & 漏洩検査)"]
    
    M1 --> TaskDone["タスク完了"]
    M2 --> TaskDone
    M3 --> M4
    M4 --> TaskDone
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
    [*] --> investigation: 1. 課題・コードベース調査 (事実と仮説)
    investigation --> tracer_bullet: 事実確定
    tracer_bullet --> test_first: 2. 最小E2E開通 & 契約固定
    test_first --> review: 3. PBT/不変条件保護 & テスト拡張
    
    review --> architecture: 4. 品質・設計クリア
    review --> tracer_bullet: 欠陥発見・差し戻し (Back Edge)
    
    state architecture {
        [*] --> Drift判定
        Drift判定 --> NO_CHANGE
        Drift判定 --> MINOR_UPDATE
        Drift判定 --> STRUCTURAL_ADJUST
    }
    
    STRUCTURAL_ADJUST --> [*]: 【STOP】 人間へのADR提案 / dagent Proposal (Pending)
    NO_CHANGE --> dead_code_cleanup: 5. 境界維持確認
    MINOR_UPDATE --> dead_code_cleanup: ドキュメント修正
    
    dead_code_cleanup --> pre_commit_leak_review: 6. 不要コード刈り取り
    pre_commit_leak_review --> [*]: 7. 漏洩検査完了・コミット準備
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

Run the repository integration checks with:

```bash
make test
```

These checks verify that:

- Core 7 skills are synchronized and present across `.agent`, `.antigravity`, `.claude`, and `.codex`
- Obsolete skills (`cli-contract`, `planner`, `report-observability`) are completely removed
- The state transition graph in `AGENTS.md`, `CLAUDE.md`, and `GEMINI.md` remains intact
- CLI contracts, installation targets, and linter guardrails are fully enforced

## Optional Control Plane Integration (dagent)

プロジェクトルートに `.dagent/` ディレクトリが存在する場合、本ハーネスは自動的に `dagent`（Living Work Graph）と連動します：
- **タスクライフサイクル**:
  - タスク着手時: `dagent start <task_id> --actor=agent`
  - タスク完了時: `dagent done <task_id> --actor=agent`
  - 課題スタック時 (3回リトライ失敗後): `dagent block <task_id> --reason="..." --actor=agent`
- **構造変更のガバナンス**:
  - `STRUCTURAL_ADJUST` 判定時は、Markdown の ADR を直接書く代わりに `dagent` の Proposal YAML を作成して `dagent apply --actor=agent` を実行します（Exit Code 3 で自動的に Pending となり、人間の `dagent approve` を待ちます）。
※ `.dagent/` が存在しない通常環境では、これらのコマンドは一切実行されず、完全なスタンドアロンとして動作します。

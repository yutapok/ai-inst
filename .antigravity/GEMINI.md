# Agentic Architecture Pattern: Portable Development Loop for Antigravity

## Core Principles

1. **Test is Specification**
   The source of truth lies in observable behavior, not in lengthy documentation.
2. **Start Small, Expand Later**
   Do not aim for a complete architecture from the start. Pass the minimal end-to-end path first, and only abstract or split when necessary.
3. **Tracer Bullet First**
   When facing uncertainty, build a "tracer bullet"—the minimal technical path that works—first, and run it locally.
4. **Investigate Before Modifying**
   Do not write code based on assumptions. Gather facts, separate hypotheses, and decide the next action first.

## Core Architecture: Invariant Core & 4 Playbook Modes

Rather than forcing all 7 skills sequentially for every trivial change, the agent operates on **two always-active core invariants** while dynamically selecting one of **4 Playbook Modes** based on user prompt and intent:

1. **Always-Active Core Invariants**:
   - **CLI Contract Lock**: Observable boundaries (CLI inputs/outputs, exit codes, error classifications) must never be broken. If broken, immediately fix.
   - **Drift Classification**: Every structural change must be strictly evaluated (`NO_CHANGE`, `MINOR_UPDATE`, `STRUCTURAL_ADJUST`).

2. **4 Playbook Modes**:
   - **`Mode: InvestigationOnly`** (調査・仕様確認): Fact gathering and hypothesis separation only. No code changes, skips unnecessary tests and reviews for zero-overhead completion.
   - **`Mode: TracerSpike`** (新アーキテクチャ・技術検証): Minimal viable end-to-end implementation and contract locking (with parallel spike arbitration when needed).
   - **`Mode: TDD_Expand`** (機能実装・バグ修正): Test-first expansion (Examples → Contracts → Invariants) and property-based invariant protection.
   - **`Mode: PreCommitCleanup`** (仕上げ・コミット準備): Post-implementation dead code removal and secret/leak inspection before commit.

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

## Core 7 Skills & State Machine

Antigravity operates on **7 Core Skills** connected as an explicit execution state graph:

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

## Role-Specific Guidance: Antigravity 2.0 & Gemini 3.8+

Antigravity 2.0 equips the agent with first-class primitives: **Artifacts**, **Subagents**, **Lifecycle Hooks**, and **Terminal Sandboxing**. Gemini provides a vast context window, fast reasoning, and multimodal understanding. To maximize quality:

- **Artifact-Driven Outputs**:
  - Never dump massive reports, complete files, or raw test ledgers directly into the conversation chat.
  - Deliver plans, mission summaries, and reviews as **Artifacts** (`write_to_file` into the artifact directory) so the human can review them directly in the Canvas panel without polluting conversation context.
- **Executable Diagrams & Canvas Review**:
  - In `TRACER_BULLET` (contract locking) and `INVESTIGATION`, formulate Mermaid.js sequence or DAG diagrams directly inside Markdown Artifacts. Bind each path/node to a Scenario ID (e.g., `SCN-001-HAPPY-PATH`) or Component Identifier.
  - Review diagrams natively in Gemini Canvas without generating standalone HTML files, keeping the workflow clean and zero-overhead.
- **Execution Mode Profiles (Human-Controllable Lever)**:
  - **`ECONOMY` (Single-Agent Only)**: When the user requests token savings (`トークン節約モード`, `シングルエージェントで`), suppress subagents entirely. Execute all nodes sequentially on the primary agent to minimize cost and latency.
  - **`BALANCED` (Default Hybrid)**: Keep implementation (`TEST_FIRST`, `DEAD_CODE`, `PRE_COMMIT`) single-agent. Spawn subagents conditionally during `INVESTIGATION` or `REVIEW` if high uncertainty warrants multi-angle exploration.
  - **`DEEP_PARALLEL` (Full Multi-Agent)**: When requested (`並行探索モード`, `Spikeコンペ`), unleash parallel investigation, competitive tracer spikes, and multi-specialist review.
- **Subagent Parallelism & Safe Isolation Playbook**:
  - **Isolated Workspaces**: Always use `Workspace: "branch"` when spawning subagents for tracer spikes or code evaluation. Never permit concurrent mutations on a shared (`inherit`) workspace.
  - **Competitive Tracer Spikes**: In `TRACER_BULLET`, spawn competing technical approaches across separate branch workspaces. Use `python3 tools/orchestrator/arbiter.py` to automatically select the winning implementation based on in-process contract test pass rate and minimal drift.
  - **Reactive Aggregation**: Do not poll. Rely on reactive wakeups. Aggregate parallel findings into a unified Markdown Artifact on Canvas instead of flooding conversation context.

## Language Standards (Dual-First-Class: Go & Python)

- **Go**:
  - Structured logging with `log/slog` (no raw `fmt.Println` in production code).
  - Concurrency checks with `go test -race`.
  - In-process CLI contract testing via `app.Run(args, in, out)`.
  - Property-Based Testing with `rapid` or `testing/quick`.
- **Python**:
  - Structured logging with `structlog` or standard `logging` JSON formatter.
  - Concurrency checks with `pytest-asyncio` / unhandled task checks.
  - In-process CLI contract testing via Click `CliRunner` or `argparse` handlers.
  - Property-Based Testing with `hypothesis`.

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

## Safety Restrictions

The following destructive actions are strictly prohibited without explicit human confirmation:
- Mass file deletion
- Widespread filesystem rewrites
- External side effects (e.g., executing structural changes on live infrastructure)

## Optional Control Plane Integration (dagent)

プロジェクトルートに `.dagent/` ディレクトリが存在する場合、本ハーネスは自動的に `dagent`（Living Work Graph）と連動します：
- **タスクライフサイクル**:
  - タスク着手時: `dagent start <task_id> --actor=agent`
  - タスク完了時: `dagent done <task_id> --actor=agent`
  - 課題スタック時 (3回リトライ失敗後): `dagent block <task_id> --reason="..." --actor=agent`
- **構造変更のガバナンス**:
  - `STRUCTURAL_ADJUST` 判定時は、Markdown の ADR を直接書く代わりに `dagent` の Proposal YAML を作成して `dagent apply --actor=agent` を実行します（Exit Code 3 で自動的に Pending となり、人間の `dagent approve` を待ちます）。
※ `.dagent/` が存在しない通常環境では、これらのコマンドは一切実行されず、完全なスタンドアロンとして動作します。

## Core Architecture: Invariant Core & 4 Playbook Modes

Rather than forcing all 7 skills sequentially for every trivial change, the agent passes a lightweight **`TaskStart` Stage 1 Problem-Framing Gate**, enforces **two always-active core invariants**, and dynamically selects one of **4 Playbook Modes** based on user prompt and intent, driving small slices toward **`PR_READY`**:

1. **`TaskStart` Prerequisite (Stage 1 Problem-Framing Gate)**:
   - **Prevent "How-first" (`Who / Why / Outcome / Non-Goals` before `How`)**: Before selecting a Playbook Mode or designing a solution, frame who (`Who`) and why (`Why / Outcome / Non-Goals`) via `skills/investigation/SKILL.md`. If a request starts with a technical `How` while beneficiary or outcome is unclear, stop and clarify before proceeding.
   - **Lightweight Bypass**: Explicit `KNOWN_PATH_BUGFIX`, internal refactoring (no public contract/UX change), and pure test additions only need a 1-line check (`誰のどの体験・不変条件を守るか`) before proceeding.

2. **Always-Active Core Invariants**:
   - **Surface Contract Lock (CLI/API Contract)**: Observable boundaries (CLI/API inputs/outputs, exit codes, error classifications) must be locked before implementation and never broken. If broken, immediately fix.
   - **Drift Classification**: Every structural change must be strictly evaluated (`NO_CHANGE`, `MINOR_UPDATE`, `STRUCTURAL_ADJUST`).

3. **4 Playbook Modes**:
   - **`Mode: InvestigationOnly`** (調査・課題構造化 / Read-Only): Fact gathering, hypothesis separation, blast-radius mapping, and requirement clarification only. No code changes; skips unnecessary tests and reviews for zero-overhead completion.
   - **`Mode: TracerSpike`** (新アーキテクチャ・技術検証 / Stage 2 Ambiguity Collapse): Minimal viable end-to-end implementation and Surface Contract locking (with parallel spike arbitration when needed).
   - **`Mode: TDD_Expand`** (機能実装・バグ修正 / Small Slice): Test-first expansion (Examples → Contracts → Invariants) and property-based invariant protection, followed by Fresh-Context Review.
   - **`Mode: PreCommitCleanup`** (仕上げ・PR準備): Post-implementation **Unslop** (dead code / bloat removal), secret/leak inspection, and **`PR_READY`** packet preparation.
   - **Lightweight Formal Verification (High-Risk Only)**: For concurrent state machines, protocol transitions, or fail-closed security invariants, apply 2-tier verification (Tier 1: Quint/Z3; Tier 2: Go/Python PBT; full theorem proving is a Non-Goal) with graceful degradation to PBT/contract tests (`skills/{investigation,test-first,architecture}/SKILL.md`).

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

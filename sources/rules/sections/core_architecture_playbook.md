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

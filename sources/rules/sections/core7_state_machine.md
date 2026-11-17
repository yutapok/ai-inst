## Core 7 Skills & State Machine

{{PLATFORM_NAME}} operates on **7 Core Skills** connected as an explicit execution state graph:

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

    %% Requirements Learning Feedback Edges
    TRACER_BULLET --> INVESTIGATION: 要求曖昧・前提不足 (REQUIREMENTS_AMBIGUOUS)
    TEST_FIRST --> INVESTIGATION: 仕様ギャップ発見 (SPEC_GAP_DISCOVERED)
    REVIEW --> INVESTIGATION: 要求ドリフト発見 (REQUIREMENTS_DRIFT)
    
    %% Drift Governance, Cleanups & PR_READY
    ARCHITECTURE --> HUMAN_DECISION: 【STOP】 構造的変更 (STRUCTURAL_ADJUST)
    ARCHITECTURE --> DEAD_CODE_CLEANUP: 境界維持・ドキュメント更新 (NO_CHANGE_OR_MINOR)
    
    DEAD_CODE_CLEANUP --> PRE_COMMIT_LEAK_REVIEW: 不要コード刈り取り完了 (CLEANUP_DONE)
    PRE_COMMIT_LEAK_REVIEW --> PR_READY: PRパケット準備完了 (PR_PACKET_READY)
    PR_READY --> INVESTIGATION: PRレビュー修正要求 (PR_REVIEW_CHANGES_REQUESTED)
    PR_READY --> TRACER_BULLET: PRレビュー実装手直し (PR_REVIEW_REWORK)
    PR_READY --> [*]: コーディング完了
    HUMAN_DECISION --> [*]: 人間判断待ち
```

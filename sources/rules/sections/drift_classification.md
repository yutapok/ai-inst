## Drift Classification

Every change must be evaluated and classified into one of three categories:

| Classification | State | Action (通常環境) | Action (dagent 連携環境) |
|---|---|---|---|
| **NO_CHANGE** | 既存契約・境界・依存ルールの範囲内 | そのまま実装を続行 | そのまま実装を続行 |
| **MINOR_UPDATE** | 軽微なドキュメント修正、同一フェーズ内の作業タスク追加 | クリーンアップして続行 | 必要に応じて `dagent task add` を行い続行 |
| **STRUCTURAL_ADJUST** | 新規コンポーネント/フェーズ、依存関係の変更、公開契約破壊 | **[STOP]** 人間に ADR（設計決定記録）を提示して承認待ち | **[STOP]** `proposal.yaml` を生成し `dagent apply --actor=agent` を実行（Pending化）。人間に承認を促して停止 |

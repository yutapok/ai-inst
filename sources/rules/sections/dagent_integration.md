## Optional Control Plane Integration (dagent)

プロジェクトルートに `.dagent/` ディレクトリが存在する場合、本ハーネスは自動的に `dagent`（Living Work Graph）と連動します：
- **タスクライフサイクル**:
  - タスク着手時: `dagent start <task_id> --actor=agent`
  - タスク完了時: `dagent done <task_id> --actor=agent`
  - 課題スタック時 (3回リトライ失敗後): `dagent block <task_id> --reason="..." --actor=agent`
- **構造変更のガバナンス**:
  - `STRUCTURAL_ADJUST` 判定時は、Markdown の ADR を直接書く代わりに `dagent` の Proposal YAML を作成して `dagent apply --actor=agent` を実行します（Exit Code 3 で自動的に Pending となり、人間の `dagent approve` を待ちます）。
※ `.dagent/` が存在しない通常環境では、これらのコマンドは一切実行されず、完全なスタンドアロンとして動作します。

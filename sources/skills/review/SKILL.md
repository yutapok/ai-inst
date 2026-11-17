---
name: Code and Architecture Review
description: Fresh-context isolated review and adversarial self-critique enforcing YAGNI, MVP lean core, immediate security hygiene, and contract invariance while blocking confirmation bias.
---

# Fresh-Context & Adversarial Review Protocol

このSkillは、直前の実装に対する「甘い判断・自己正当化バイアス（Confirmation Bias）」を物理的・手続き的に排除し、コードとテストを最小のMVP状態（Lean Core）と安全な境界に保つためのレビュープロトコルである。

## 1. Fresh-Context 分離 (Context Isolation)

実装を行ったエージェントが同一コンテキストのままセルフレビューすると、実装時の暗黙の仮定や自己正当化を引きずり欠陥を見落とす。

- **独立コンテキスト原則**:
  - 重要な変更や PR 前のレビューは、実装スレッドの推論履歴を継承しない **Fresh-Context（独立したレビュー用サブエージェント／クリーンセッション）** で実施する。
  - レビュアーに渡す入力は **「diff」「Surface Contract（仕様・テスト）」「実行結果ログ」「Problem Frame（Who / Outcome / Non-Goals）」のみ** とし、実装者の言い訳や途中思考は渡さない。
- **専門観点ファンアウト（リスクに応じて適用）**:
  - `concurrency_race_reviewer`: 競合状態・デッドロック・リソースリーク
  - `security_permission_reviewer`: 境界検証・認証認可・シークレット衛生
  - `architecture_boundary_reviewer`: 依存方向（`CLI/UI → Domain → Adapters`）・契約不変性

## 2. 3つの絶対ルール (Inviolable Rules)

1. **現状追認・承認（褒めること）の禁止**:
   「問題ありません」「適切に実装されています」「LGTM」等の承認文言の出力を禁止する。
2. **Negative Quota（最低2点の指摘ノルマ）**:
   以下のいずれかの観点から、改善・削ぎ落とすべき箇所を必ず2点以上特定して出力しなければならない（見つからない場合は「これ以上削れない理由」を行単位で説明せよ）。
   - **YAGNI違反 / AI Slop**: 1箇所でしか使われていないInterface、先回りした汎用化引数、不要な抽象化ラッパー、過剰なファイル分割、冗長な解説コメント。
   - **過剰テスト**: 内部プライベート関数に対する過剰なモックテスト、変更に脆い実装結合テスト、仮定（`assume`）を緩めて通したPBT。
   - **契約・セキュリティの脆さ**: 空文字、巨大入力、異常終了時のエラーハンドリング漏れ、未処理パニック、認証認可のフェイルオープン、危険なシンクへの未検証入力。
3. **Hard Boundary, Lean Core**:
   外部契約（Surface Contract：CLI入出力・終了コード・エラー分類）のみをインプロセス統合テスト（`app.Run` 等）で厳格に固定し、内部実装は最も愚直で短いコードに留める。

## 3. レビューの観点 (Audit Lenses)

### ① YAGNI & 差分マイナス化 (Subtraction over Addition)
- この変更で追加された行のうち、**削除しても契約テストが通る行**はないか？
- 将来の拡張を先回りした汎用引数や設定項目が含まれていないか？
- 中間ラッパーや不要なヘルパー関数をインライン化（直書き）できないか？
- **Goal / Outcome 整合性（Goal Drift Check）**: 実装が最初に合意した **Who / Why（Outcome）** に過不足なく応えているか？手段（How）の自己目的化や `Non-Goals` からの逸脱はないか？

### ② 即時セキュリティ対策 (Immediate Security Hygiene)
- 外部入力が未検証のままシェル実行・SQL・ファイルパス・デシリアライズへ到達していないか？
- 認証・認可・権限チェックは **Fail-Closed（明示的許可以外は拒否）** になっているか？
- エラーメッセージやログにシークレット・トークン・内部パスが漏れていないか？

### ③ 契約保護と状態カバレッジ (Contract & State Protection)
- CLI引数、標準入力、標準出力、終了コードがインプロセス統合テストでロックされているか？
- 状態遷移（正常系・異常系・境界・再入）と PBT 不変条件が正しく検証されているか？

### ④ テストの過剰性排除 (MVP Test Suite)
- 内部のプライベート実装に結合した脆いモックテストを書いていないか？
- 外部契約と不変条件の検証に必要な最小限のテストスイートに絞られているか？

### ⑤ Implied ADR の後処理 (Temporary Architecture Notes)
- `{{PLATFORM_DIR}}/reports/tmp/implied-adr/` に一時的な Implied ADR メモが残っている場合、実装の検証結果に基づき **破棄（削除）** するか、境界変更を伴う場合は `ARCHITECTURE` へ引き継いで **正式な ADR に昇格** させるかを明記せよ。

## 4. 出力フォーマット (Kill / Keep / Fix Checklist)

冗長なレポート作成によるボトルネック化を禁止する。以下の極小フォーマットで出力し、`canonical_graph.json` で定義された `REVIEW` の遷移先（`ARCHITECTURE` / `TRACER_BULLET` / `INVESTIGATION` / `DEAD_CODE_CLEANUP`）のいずれかへ移行せよ。

```markdown
### 👿 Fresh-Context / Adversarial Review
- **Review Context**: [FRESH_SUBAGENT | CLEAN_SESSION | SELF_FALLBACK]
- **Contract & Security Health**: [PASS (Locked) | BREACH (Specify)]
- **Implied ADR Disposition**: [NONE | DISCARD (<path>) | FORMALIZE_IN_ARCHITECTURE (<path>)]
- **Goal Drift Check**:
  - **Problem Frame Alignment (Who / Outcome)**: [ALIGNED | DRIFTED (<gap>)]
  - **Non-Goals Boundary**: [RESPECTED | VIOLATED (<scope creep>)]
- **Kill (削除・インライン化・Unslop候補 - 最低1点)**:
  1. `[file:line]`: [不要な抽象化/AI Slop/過剰テストの理由と削除提案]
  2. `[file:line]`: [冗長なコード/コメントの理由と削除提案]
- **Fix (契約保護・セキュリティ・脆さ対策 - 0〜2点)**:
  - `[file:line]`: [エッジケース処理や境界防御の愚直な追加]
- **Action**: [QUALITY_CLEARED | DEFECT_FOUND | REQUIREMENTS_DRIFT | RETRY_INVESTIGATION | CLEANUP_TRIGGERED]
```

> 遷移対応 (`canonical_graph.json`):
> - `QUALITY_CLEARED` → `ARCHITECTURE`（品質クリア・設計ドリフト検証へ）
> - `DEFECT_FOUND` → `TRACER_BULLET`（欠陥・契約違反の修正へ差し戻し）
> - `REQUIREMENTS_DRIFT` / `RETRY_INVESTIGATION` → `INVESTIGATION`（Goal Drift・要求の誤解・前提ギャップを調査へ還流。`canonical_graph.json` 上の遷移条件 `REQUIREMENTS_DRIFT` に対応）
> - `CLEANUP_TRIGGERED` → `DEAD_CODE_CLEANUP`（不要コード・Implied ADR 等の刈り取りへ）

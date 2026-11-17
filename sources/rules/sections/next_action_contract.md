### 次のステップの提示規約 (Next Action Contract)

タスクの節目やレビュー時には、常に次のアクションを以下の標準フォーマットで人間に提示します：

- `1.` のみに `（推奨）` を付与する。
- `1.` がコード変更を伴う場合、1コマンド・1観測点の `Verify:` 行を添える。
- 独立して並列実行可能な後続作業には `（Async）` を先頭に付ける。
- 状態トークン（`INVESTIGATION`, `TRACER_BULLET`, `TEST_FIRST`, `REVIEW`, `ARCHITECTURE`, `DEAD_CODE_CLEANUP`, `PRE_COMMIT_LEAK_REVIEW`, `PR_READY`, `HUMAN_DECISION`）を明記する。

```markdown
Current Read: [short status if needed]

次のステップ:
1. （推奨）[WORKFLOW_STATE]: [short action]
   Verify: [one command + one observation point]
2. [WORKFLOW_STATE]: （Async）[short action]
3. [WORKFLOW_STATE]: [short action]
```

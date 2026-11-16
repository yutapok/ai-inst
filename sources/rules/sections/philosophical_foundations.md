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

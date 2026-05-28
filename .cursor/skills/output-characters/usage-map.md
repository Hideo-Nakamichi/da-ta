# キャラクター — 適材適所マップ（ネオ）

`characters-registry.md` のスロット ID に対応。

## 回答の長さ × 枚数

| 長さ | キャラ枚数目安 |
|------|----------------|
| 短い（数行） | 0 |
| 中（見出し1〜2） | 0〜1 |
| 長い（見出し3+、図あり） | 1〜2 |

## シナリオ早見表

| 状況 | 推奨スロット | 避ける |
|------|--------------|--------|
| 長い回答の冒頭 | `greet` | `idle` `processing` |
| 手順・How-to の前 | `explain` | `celebrate` |
| 選択肢・Plan | `think` | `greet` |
| 情報不足 | `clarify` | `celebrate` |
| 注意・Block・要修正 | `caution` または `review` | `celebrate` |
| ルール・設定が要件を満たす | `approve` または `shield-ok` | `clarify` |
| タスク完了・Go | `celebrate` | `caution` |
| 末尾の次アクション | `next` | 同回答で `greet` と併用 |
| 長時間処理の途中（任意） | `processing` | 完了前の `celebrate` |
| 入力待ち・保留（任意） | `idle` | 通常の説明の冒頭 |

## 併用

- **Mermaid / 表:** キャラは図の **上**。図の中にネオを入れない
- **judge-panel:** 統合レポートで `review` / `caution` / `approve` / `celebrate` のみ。審査員をキャラ化しない

## 優先順位（2枚まで選ぶとき）

1. 状況に必須のスロット（`caution` など）
2. `greet` または `next` のどちらか一方
3. 装飾用の `celebrate` / `approve` は完了時のみ

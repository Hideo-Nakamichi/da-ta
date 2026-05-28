---
name: judge-panel
description: >-
  Orchestrates parallel sub-agent reviewers to judge deliverables (good/bad) from
  selected perspectives—not always five agents. Use when the user asks to judge,
  review multi-perspective, ジャッジ, 良し悪し, 多角的レビュー, judge panel, or after
  completing plans, User Rules, Canvas, PRs, or significant code changes when
  quality gates are needed.
---

# Judge Panel（オーケストレーター型）

メインエージェントが **審査員を必要な分だけ選び**、Task で並列レビューし、**1枚の統合判定**にまとめる。毎回5人は使わない。

**サブエージェントはレビュー専用。** 実装・探索・図解・修正は親が行う。審査員 Task は **読み取りのみ** で、判定レポートだけ返す。

## いつ使うか

| 使う | 使わない |
|------|----------|
| ユーザーが「ジャッジ」「多角的にレビュー」と明示 | 単純な質問・1行修正 |
| User Rule / トンマナ / Canvas / 設計書の完成時（ユーザーが品質確認を求めたとき） | 調査・探索・実装（親が Read/Grep/実装する） |
| PR・大きな差分の提出前（ユーザー依頼時） | 既に grill-me 等で未確定の計画段階 |
| サブエージェントでレビュー | サブエージェントで実装・探索・デプロイ |

## オーケストレーター手順

### 1. トリアージ（誰を呼ぶか）

評価対象の種類で **デフォルトの審査員** を選ぶ（[reviewers.md](reviewers.md) 参照）。ユーザーが「軽く」「全文」「セキュリティだけ」など指定したらそれを優先。

| 対象 | デフォルト審査員（人数） |
|------|-------------------------|
| トンマナ・文章・Canvas・説明資料 | `reader` + `product`（2） |
| コード変更・実装 | `tech` + `security`（2） |
| 設計・ADR・アーキテクチャ | `product` + `tech` + `reader`（3） |
| PR / リリース相当 | 全5（`reader` `tech` `security` `ops` `product`） |
| ユーザー「フルジャッジ」 | 全5 |

**最大5並列。** 1人で足りるときは1人。事実確認は **共有パケットに親が載せた内容** で足りる。不足なら親が Read/Grep してから再ジャッジ（審査員に探索 Task は渡さない）。

### 2. 共有パケットを用意

各 Task に **同じブロック** を渡す:

```markdown
## 評価対象
[全文、またはファイルパス + 該当範囲の要約]

## ユーザーの依頼（要約）
[1〜3文]

## あなたの役割
[reviewers.md の該当 ID とルーブリック]

## 制約（レビュー専用・厳守）
- **あなたの仕事はレビューのみ。** 実装・修正・ファイル編集・コミット・デプロイ・調査探索はしない
- 他審査員の結果は見ない
- 推測で断定しない。根拠がなければ「要確認」。コード確認が必要なら「親が確認すべき事項」として列挙する
- 出力は下記フォーマットのみ（日本語）
```

### 3. 並列 Task 起動（レビュー専用）

- **必ず `readonly: true`**（読み取り専用。書き込み禁止）
- `subagent_type`: `generalPurpose` のみ（`explore` / `shell` / 実装系には使わない）
- prompt 先頭に **`[judge:REVIEW-ONLY:<ID>]`** を書く（例: `[judge:REVIEW-ONLY:security]`）
- **同時起動は選んだ審査員の人数だけ**（2なら2、5なら5）
- 審査員に渡すのは **評価対象のテキスト・diff 要約** のみ。広いリポ探索の指示を渡さない

### 4. 統合（親が行う）

審査員の出力を次の **統合レポート** にまとめる:

```markdown
# ジャッジ統合

## 判定
Go | Revise | Stop

## 必須修正（ブロッカー）
- ...

## 任意改善（優先度: 高/中/低）
- ...

## 審査員別サマリ
| 審査員 | 判定寄与 | 最重要指摘 |
|--------|----------|------------|

## 次にできること
[1行]
```

- **Stop**: セキュリティ重大、依頼と矛盾、破壊的操作が必要
- **Revise**: 修正すれば採用可
- **Go**: ブロッカーなし（任意改善のみ）

Revise 時は **親が1回修正** → 必要なら **同じ審査員のサブセットだけ再ジャッジ**（全員再実行はしない）。

## 審査員の出力フォーマット（各員共通）

```markdown
### 良い点
- （最大3）

### 悪い点・リスク
- （最大3）

### 改善案
- （最大3、具体的に）

### 判定
Approve | Revise | Block — 理由1文
```

詳細ルーブリックは [reviewers.md](reviewers.md)。トンマナ（色・Noto Sans・構成）は `reader` が User Rule「アウトプット・トンマナ」と整合確認する。

## ユーザー向けトリガー例

- `judge-panel でこの Rule をジャッジして`
- `多角的レビュー（技術とセキュリティだけ）`
- `フルジャッジして`

## 運用・変更

- 審査員の追加・削除・ルーブリック変更 → **reviewers.md を編集**（SKILL.md は手順のみ維持）
- PR 作成フロー中は **TodoWrite / Task を PR 専用ルールに従い**、本スキルと併用しない

## 追加リソース

- 審査員定義: [reviewers.md](reviewers.md)

# Judge Panel — 使用例

## 例1: User Rule 更新後（2人）

**ユーザー:** `judge-panel で PASTE-user-rule-tonmanna.txt をジャッジして`

**オーケストレーター:**

- トリアージ: トンマナ → `reader` + `product`
- 2 Task 並列 → 統合レポート（Go / Revise + 必須修正）

## 例2: コード変更（2人）

**ユーザー:** `この差分を judge-panel（技術とセキュリティ）で`

**オーケストレーター:**

- `tech` + `security` のみ。diff は親がパケットに載せる。審査員は `readonly` レビューのみ

## 例3: PR 前（5人）

**ユーザー:** `フルジャッジして`

**オーケストレーター:**

- 5審査員並列 → Block が1つでもあれば統合は Revise または Stop

## 例4: Revise 後の再ジャッジ（2人だけ）

**オーケストレーター:**

- 初回 Block が `security` のみだった → 修正後は `security` + `tech` のみ再実行（5人は呼ばない）

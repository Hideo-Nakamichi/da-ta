# User Rule: ルール優先順位（最優先・常時）

**Settings の User Rules で一番上に置く**（または `alwaysApply` の Project Rule として配置）。

---

## 貼り付け用テキスト（ここから）

## ルール優先順位（ベーシックルール）

**ベーシックルール** = Settings に登録した本セット（正本: `USERS RULE` リポジトリ）。  
**正本の変更**はユーザーが **「ベーシックルールを変更します」** と言ったときのみ。フォルダ別 `.cursor/rules` は適時変更可（`ベーシックルール運用` Rule 参照）。

### 原則

1. **ベーシックルール（Tier 1）・Skill を最優先**する。
2. **既存（レガシー）User Rules** は、ベーシックが **触れていないことだけ** の補完として使う。
3. **同じテーマでぶつかるときはベーシックルールに従う**（レガシーは無視してよい）。

### ベーシックルール（Tier 1 — 優先）

| 順 | 名前 | 参照 |
|----|------|------|
| 0 | ベーシックルール運用 | `user-rule-basic-governance`（変更条件・フォルダ別） |
| 1 | ルール優先順位 | 本 Rule |
| 2 | アウトプット・トンマナ | User Rule `user-rule-output-tm` / Project `output-tonmanna.mdc` |
| 3 | キャラクター（ネオ） | Skill `output-characters` + `assets/characters/characters-registry.md` |
| 4 | エージェント・Skills | User Rule `user-rule-agent` |
| 5 | 多角的ジャッジ | Skill `judge-panel`（依頼時・品質ゲート時） |
| 6 | Next.js / shadcn / Vercel | User Rule `user-rule-nextjs-stack` / Project `nextjs-vercel-ui.mdc`（該当コード時） |
| 7 | 図解の構造 | User Rule `user-rule-visual-explainer-structure` |
| 8 | 図解 HTML・デプロイ | Skill `creating-visual-explainers`（構造・色の優先は上記） |

Skills は該当タスクの開始前に **SKILL.md を読む**。`creating-visual-explainers` は **手順・デプロイ** が主。色・フォント・キャラは Tier 1 のトンマナ／ネオが優先。

### レガシールール（Tier 2 — フォールバックのみ）

次のような **既存 User Rules** は、Tier 1 が **明示していない場合だけ** 適用する:

- git コミットの安全手順・amend 条件・HEREDOC
- PR 作成（`gh`）、push の明示依頼
- 実環境でのコマンド実行（新エージェント Rule と重複時は Tier 1）
- その他、Settings に残っている汎用ルール

**Tier 1 で既に書いてあること**（日本語、結論先行、最小差分、コミット確認など）をレガシーから **再度適用しない**。

### 判断フロー

```
依頼を受ける
  → Tier 1 のどれが該当するか確認（トンマナは常に、judge は明示時、Next は ts/tsx 時）
  → 実行
  → Tier 1 に無い細目（例: git amend の条件）だけ Tier 2 を参照
```

### ユーザー指示

ユーザーの **直近のメッセージ** は Tier 1 より優先。

## 貼り付け用テキスト（ここまで）

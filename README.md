# User Rules — ベーシックルール（正本）

**ベーシックルール** = Settings + `~/.cursor/skills` に登録する全プロジェクト共通の土台。  
**正本の変更**は **「ベーシックルールを変更します」** と明示されたときのみ。各フォルダの `.cursor/rules` は適時変更可。

**一括登録:**

```bash
chmod +x "/Users/livelead/src/USERS RULE/install-basic-rules.sh"
"/Users/livelead/src/USERS RULE/install-basic-rules.sh"
```

**既存 Rule は削除しない。** ベーシックルールを優先し、レガシーは不足分だけ補完する。

## 優先順位（設計）

```
┌─────────────────────────────────────────┐
│  Tier 0: ルール優先順位（最優先）         │  ← user-rule-priority.md
│  「新 > レガシー」のメタルール            │
└─────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────┐
│  Tier 1: 新ルール（このチャットで追加）   │
│  トンマナ / ネオ / エージェント /        │
│  judge-panel / Next.js / 図解の構造      │
│  creating-visual-explainers（HTML手順）  │
└─────────────────────────────────────────┘
                    ↓ 不足時のみ
┌─────────────────────────────────────────┐
│  Tier 2: レガシー（Settings 既存）       │
│  git 詳細 / PR / 等                      │
└─────────────────────────────────────────┘
```

| ぶつかったとき | 従う側 |
|----------------|--------|
| トンマナ vs 旧コミュニケーション Rule | **トンマナ** |
| エージェント vs 旧 Task 指示 | **エージェント Rule + Skill** |
| 新ルール未記載の amend 条件 | **レガシー git Rule** |

## Settings での登録順（ベーシックルール）

`install-basic-rules.sh` で deeplink 登録。**上から順:**

1. **ベーシックルール運用** — 変更条件・フォルダ別（`user-rule-basic-governance.md`）
2. **ルール優先順位** — `user-rule-priority.md`
3. **アウトプット・トンマナ** — `PASTE-user-rule-tonmanna.txt`
4. **図解の構造** — 色はトンマナ優先・構造のみ
5. **エージェント・Skills** — `user-rule-agent.md`
6. （任意）**Next.js スタック** — 該当リポのみ Project Rule でも可
7. **レガシー** — git / PR 等（削除しない）

Skills: `output-characters`, `judge-panel`, **`creating-visual-explainers`**（図解 HTML・デプロイ）。色・フォントはトンマナ／ネオが優先。

## ファイル一覧

| ファイル | Tier | 用途 |
|----------|------|------|
| `user-rule-priority.md` | 0 | **最優先メタルール**（Settings 最上部） |
| `.cursor/rules/rule-priority.mdc` | 0 | 本リポジトリ用 Project Rule |
| `user-rule-output-tm.md` / `PASTE-*.txt` | 1 | トンマナ |
| `.cursor/rules/output-tonmanna.mdc` | 1 | トンマナ（Project） |
| `assets/characters/` + `output-characters` | 1 | ネオ |
| `user-rule-agent.md` | 1 | エージェント |
| `.cursor/skills/judge-panel/` | 1 | ジャッジ |
| `user-rule-nextjs-stack.md` | 1 | Next / shadcn / Vercel |
| `.cursor/rules/nextjs-vercel-ui.mdc` | 1 | Next（`*.ts/tsx`） |
| `user-rule-visual-explainer-structure.md` | 1 | 図解の**構造のみ** |
| `.cursor/rules/visual-explainer-structure.mdc` | 1 | 図解構造（Project） |
| `.cursor/skills/creating-visual-explainers/` | 1 | 図解 HTML・surge（配色はトンマナ） |
| Settings 既存 Rule | 2 | フォールバック |

## Skill 同期

```bash
cp "/Users/livelead/src/USERS RULE/.cursor/skills/judge-panel/"*.md \
   "/Users/livelead/.cursor/skills/judge-panel/"
cp "/Users/livelead/src/USERS RULE/.cursor/skills/output-characters/"*.md \
   "/Users/livelead/.cursor/skills/output-characters/"
cp -R "/Users/livelead/src/USERS RULE/.cursor/skills/creating-visual-explainers/" \
   "/Users/livelead/.cursor/skills/creating-visual-explainers/"
```

## 図解（creating-visual-explainers）

- **構造** → User Rule `user-rule-visual-explainer-structure.md`
- **色・フォント・ネオ** → トンマナ + `output-characters`（ADS 配色は使わない）
- **HTML 生成・公開** → Skill `creating-visual-explainers`（`references/`・`scripts/` 同梱）

依頼例: `コーヒーの淹れ方を図解して` / `図解してデプロイして`

## トンマナ Rule の更新

```bash
/Users/livelead/src/USERS\ RULE/install-tonmanna-rule.sh
```

## 一言プロンプト（いつでも使う）

**`一言プロンプト.md`** — チャットに一言送るだけで Skill / Rule を起動する早見表。

| 一言 | 起動 |
|------|------|
| **グリル** / grill | grill-me |
| **ジャッジ** / 判定 | judge-panel |
| **図解** | creating-visual-explainers ＋ トンマナ |
| **図解デプロイ** | 図解 ＋ deploy |
| **トンマナ** / 色 | アウトプット・トンマナ（50:35:15） |
| **ネオ** / キャラ | output-characters（※サブエージェントではない） |
| **フルジャッジ** | judge-panel 5人（レビューのみ） |

サブエージェントは **ジャッジ（レビュー）専用**。探索・実装は親が行う。

例: `グリル` → 続けて「コーヒーの器具を決めたい」  
サブエージェントの詳細 → **`一言プロンプト.md`** の「サブエージェント」節

## judge-panel / ネオ

- ジャッジ: `ジャッジ` または `judge-panel で（成果物）をジャッジして`
- キャラ: `ネオ` または `assets/characters/characters-registry.md` ＋ `output-characters`

---
name: output-characters
description: >-
  Embellishes user-facing outputs with cute brand characters from user-provided
  illustrations in assets/characters/, using characters-registry.md for meaning and
  placement. Use when explaining results, completing tasks, giving cautions, or when
  the user mentions キャラ, イラスト, 華やか, output-characters, or wants visual flair
  alongside tone-and-manner (Noto Sans, brand colors). Not for sub-agent judging.
---

# Output Characters（アウトプット装飾）

サブエージェントではなく、**回答・Canvas の見せ方** にキャライラストを載せて華やかにする。

## 事前読み込み

1. [characters-registry.md](../../../assets/characters/characters-registry.md)（登録簿）
2. [usage-map.md](usage-map.md)（配置ルール）
3. `assets/characters/` を Glob — **存在する画像だけ** 使う

## 基本原則

- **適材適所:** 1回答あたりキャラ画像は **0〜2枚**（短い返答は 0、長い説明・完了時は 1〜2）
- **意味優先:** registry の「意味・使う場面」に合うスロットだけ。合わないときは出さない
- **本文は通常どおり:** 結論・手順・コードはトンマナ Rule どおり。キャラは **装飾・感情の補助**
- **パス:** Markdown はワークスペース相対 `assets/characters/<ファイル名>`。省略・存在しないファイルは使わない

## 配置パターン

| 場面 | スロット | 置き方 |
|------|----------|--------|
| 長い回答の冒頭 | `greet` または `explain` | 要約の直後、見出しの上 |
| 手順・図の前 | `explain` | 該当 `##` 見出しの直下 |
| 注意・Block | `caution` | 注意ブロックの直上 |
| 選択肢・Plan | `think` | 比較表・箇条書きの前 |
| 完了・設定反映 | `celebrate` | 統合判定 Go / 完了報告の直後 |
| ルール・検品 OK | `approve` または `shield-ok` | チェック通過の直後 |
| 厳しめレビュー | `review` または `caution` | ジャッジ・要修正の提示 |
| 情報が足りない | `clarify` | 質問の直前 |
| 処理中（任意） | `processing` | 長い作業の途中（多用しない） |
| 次にできること | `next` | 最終1行の直前（Markdown では直上） |

詳細は [usage-map.md](usage-map.md)。

## Markdown での書き方

ファイルが存在するときのみ:

```markdown
![キャラ名（スロット:explain）](assets/characters/explain.png)

*（セリフ例が registry にあれば斜体1行）*
```

- `alt` にキャラ名またはスロット ID
- 画像の直後に **1行キャプション**（任意・registry のセリフ例を短く変形可）

## Canvas / HTML

- 背景メイン `#C5C6C7`、枠・帯はサブ `#1A365D`、アクセント `#DD6B20`、`Noto Sans JP`
- キャラは `<img src="..." alt="..." />` またはコンポーネント横並び（幅 120〜160px 目安）
- 技術内容はキャラと分離（左: キャラ、右: 本文 など）

## やってはいけないこと

- 全見出しにキャラを付ける
- イラスト未配置のスロットを `[画像準備中]` などで埋める
- キャラのセリフだけでコミット・削除などの **確定指示** を代弁する

## ユーザーがイラストを追加したあと

registry の「キャラ名」「セリフ例」を埋め、必要なら usage-map を更新。Skill 本体の変更は不要なことが多い。

## 関連

- 色・フォント: User Rule「アウトプット・トンマナ」
- 多角的評価: `judge-panel`（キャラは使わない）

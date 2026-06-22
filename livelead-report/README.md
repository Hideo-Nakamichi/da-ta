# LiveLead 月次報告書自動化

Googleスプレッドシート（手入力）から HTML 月次報告を生成し、surge.sh にデプロイするツールです。

## 設計 v0.3 の要点（最新）

- **Google 直読み**: CSV 手保存不要（`--hub` + `hub-config.ini`）
- **ハイブリッド所見**: 数字からルールベース → 任意 LLM（`OPENAI_API_KEY` / `--llm`）で空欄を自動生成
- **報告書で編集**: HTML の編集モード → `narrative-edits.json` → `save` で Google シートへ確定
- **履歴書き戻し**: generate / save 時に `履歴`・`所見履歴`・`所見` を Google + ローカル csv に upsert
- **surge URL 記録**: deploy 後 `published-urls.csv`・`publish-site.url`・`reports/YYYY-MM/publish.url` を自動更新

### 毎月の流れ（Desktop hub）

```powershell
.\desktop-hub\install-desktop-hub.ps1
# hub-config.ini [google] credentials= にサービスアカウント JSON パスを設定
```

1. **input-sheet.url** — `月次入力` に数字だけ
2. **2-generate.bat 2026-06** — 報告書生成（AI 所見込み）
3. **3-open.bat** — 編集モードで文言修正 → `narrative-edits.json` を `reports\2026-06\` に保存
4. **5-save.bat 2026-06** — Google シートへ確定（翌月の前月プラン引用用）
5. **4-deploy.bat 2026-06** — surge 公開 + URL 自動記録

## 設計 v1.3 の要点

- **ヘッダー**: タイトルのみ（期・入力者表示なし）
- **通期グラフ**: 予算（破線）・実績（実線）・期末目標 — 縦積み大型表示
- **指標**: おもちゃ・絵本は広告費まで。クロス指標廃止
- **draft コマンド**: 数字から `所見.csv` に下書き → 確認後 `generate`
- **前月比**: `履歴.csv` から自動

## 設計 v1.2 の要点（継続）

- **時間軸**: `対象月=2026-05` → **4月振り返り + 5月アクション**（表の数値は振り返り月）
- **3事業別** + **通期グラフ**（4〜3月・予算線 + 振り返り月まで実績）
- **PDCA**: 前月プラン（自動引用）→ 振り返り月の結果 → アクション月のプラン（必須）
- **広告**: 3事業対応・未入力非表示・CPA + ROAS
- **generate 時**: `履歴.csv` / `所見履歴.csv` を自動追記（`--no-archive` で無効化）
- **13期目標**: おもちゃ400・絵本400・レンタル1,200人

## 月次ワークフロー（v1.3）

```powershell
# 1. 月次入力.csv に数字だけ入れる（Google シート → CSV 保存）
# 2. 所見の下書き（空欄のみ埋める）
generate-report draft --month 2026-05
# 3. Google シートの「所見」で確認・手修正 → CSV 保存
# 4. 報告書生成
generate-report generate --month 2026-05
generate-report open --month 2026-05
```

LLM 下書き（任意）: `$env:OPENAI_API_KEY = "..."` のあと `--llm` を付ける。

## クイックスタート（サンプルデータ）

```powershell
cd livelead-report
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
generate-report generate --month 2026-05
```

生成物: `dist/2026-05/index.html` をブラウザで開く。

> **注意:** `dist/` は `.gitignore` 対象のため Cursor のファイルツリーには表示されません。エクスプローラーから開くか、下記コマンドを使ってください。

```powershell
generate-report open --month 2026-05
# file:// で開けない場合
generate-report open --month 2026-05 --serve
```

## Googleスプレッドシートの準備

1. `spreadsheet-templates/` の CSV を各タブにインポート（手順は同フォルダの README）
2. タブ名: `マスタ_KGI`, `マスタ_月次予算`, `月次入力`, `履歴`, `所見`, `所見履歴`
3. `月次入力`: **対象月=アクション月**、数値は**振り返り月**の実績を入力
4. `所見`: 各事業の `*_result`（振り返り）と `*_action`（①②形式）を記入
4. （任意）Google Cloud でサービスアカウントを作成し、シートを共有

```powershell
$env:GOOGLE_SHEET_ID = "スプレッドシートID"
$env:GOOGLE_APPLICATION_CREDENTIALS = "C:\path\to\service-account.json"
generate-report generate --month 2026-05 --source google
```

## ローカル CSV 運用（Google なし）

Google シートから **ファイル → ダウンロード → CSV** で各タブをエクスポートし、`data/current/` に配置:

```
data/current/
  月次入力.csv
  所見.csv
  マスタ_月次予算.csv
  マスタ_KGI.csv
  履歴.csv
  所見履歴.csv
```

```powershell
generate-report generate --month 2026-05 --source csv --data-dir data/current
```

## surge デプロイ

```powershell
generate-report generate --month 2026-05 --deploy
# または
generate-report deploy --month 2026-05
```

非掲載 URL + `noindex` を HTML に付与済み。機微データのため URL は社内のみで共有してください。

## コマンド一覧

| コマンド | 説明 |
|----------|------|
| `generate-report generate --month YYYY-MM --hub PATH` | hub-config から Google / 出力先を自動 |
| `generate-report generate --month YYYY-MM --auto-narrative` | 空欄所見をハイブリッド AI で埋める（既定 ON） |
| `generate-report generate --month YYYY-MM --no-auto-narrative` | 所見自動生成オフ |
| `generate-report generate --month YYYY-MM --llm` | LLM を明示的に使用 |
| `generate-report save --month YYYY-MM --hub PATH` | 編集 JSON をシートへ確定 |
| `generate-report deploy --month YYYY-MM --hub PATH` | surge + URL 記録 |
| `generate-report draft --month YYYY-MM` | 所見下書き（レガシー・CSV 向け） |
| `generate-report generate --month YYYY-MM --dry-run` | JSON を確認 |
| `generate-report generate --month YYYY-MM --force` | 必須未入力でも生成 |
| `generate-report generate --month YYYY-MM --no-archive` | 履歴追記をスキップ |

## プロジェクト構成

```
livelead-report/
├── desktop-hub/         # デスクトップ作業フォルダのセットアップ
├── config/              # KGI・指標レジストリ
├── spreadsheet-templates/  # シート雛形 CSV
├── data/current/        # サンプル入力データ
├── src/livelead_report/ # Python パッケージ
├── templates/           # HTML Jinja2
├── tests/
└── dist/                # 生成 HTML（gitignore）
```

## デスクトップ作業フォルダ（おすすめ）

CSV・報告書・bat をデスクトップ `LiveLead-Report` に集約（ASCII 名で文字化け防止）:

```powershell
.\desktop-hub\install-desktop-hub.ps1
```

詳細: [desktop-hub/README.md](desktop-hub/README.md)

## テスト

```powershell
pip install -e ".[dev]"
pytest
```

## 次フェーズ（未実装）

- EC CSV 自動取り込み（v1.5）
- GA4 / 広告 API 連携
- 履歴タブへの自動 upsert（Google Sheets 書き込み）
- Slack 通知

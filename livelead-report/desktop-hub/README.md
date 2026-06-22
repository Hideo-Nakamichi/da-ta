# デスクトップ作業ハブ（desktop-hub）v0.3

月次報告の **CSV・報告書・ショートカット・bat** をデスクトップに集約します。

## 初回セットアップ

```powershell
cd livelead-report
pip install -e ".[google,dev]"
.\desktop-hub\install-desktop-hub.ps1
```

`Desktop\LiveLead-Report\hub-config.ini` を編集:

```ini
[google]
sheet_id=1nXwGxFBNsAtJuTbX6y8cw6kYFwICb5uLfLar7H5bato
credentials=C:\path\to\service-account.json

[workflow]
source=google
auto_narrative=true
```

スプレッドシートをサービスアカウントのメールに **編集者** で共有。

任意: `$env:OPENAI_API_KEY = "..."` で LLM 所見（なければルールベースのみ）。

## フォルダ構成

```
LiveLead-Report\
├── csv\                    … 履歴バックアップ（自動更新）
├── reports\YYYY-MM\
│   ├── index.html
│   ├── publish.url         … その月の surge URL
│   └── narrative-edits.json … 編集確定用（手動配置）
├── published-urls.csv      … 全月 URL 一覧
├── publish-site.url        … 最新月 URL
├── input-sheet.url
├── hub-config.ini
├── 2-generate.bat
├── 3-open.bat
├── 4-deploy.bat
└── 5-save.bat
```

## 毎月の流れ

1. **input-sheet.url** — `月次入力` C2=対象月、F列=振り返り月実績
2. **2-generate.bat 2026-06**
3. **3-open.bat 2026-06** — 編集 → `narrative-edits.json` を `reports\2026-06\` へ
4. **5-save.bat 2026-06** — Google シート確定
5. **4-deploy.bat 2026-06** — 公開 + URL 記録

PDF はブラウザの「印刷 → PDF に保存」。

## 動作確認

```powershell
.\.venv\Scripts\python.exe desktop-hub\verify-hub.py --month 2026-05
```

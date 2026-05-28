#!/bin/zsh
# User Rule「アウトプット・トンマナ」を Cursor deeplink で登録する
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
LINK_FILE="$DIR/deeplink-tonmanna.txt"
if [[ ! -f "$LINK_FILE" ]]; then
  python3 - <<'PY'
from pathlib import Path
from urllib.parse import quote
src = Path("/Users/livelead/src/USERS RULE/user-rule-output-tm.md")
text = src.read_text(encoding="utf-8")
start = text.index("## アウトプット・トンマナ")
end = text.index("## 貼り付け用テキスト（ここまで）")
body = text[start:end].strip()
name = "アウトプット・トンマナ"
link = f"cursor://anysphere.cursor-deeplink/rule?name={quote(name)}&text={quote(body)}"
Path("/Users/livelead/src/USERS RULE/deeplink-tonmanna.txt").write_text(link, encoding="utf-8")
PY
fi
open "$(cat "$LINK_FILE")"
echo "Cursor でルール追加画面が開きます。内容を確認して保存してください。"

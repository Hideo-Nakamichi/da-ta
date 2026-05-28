#!/bin/zsh
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
LINK_FILE="$DIR/deeplink-visual-structure.txt"
if [[ ! -f "$LINK_FILE" ]]; then
  python3 - "$DIR" <<'PY'
from pathlib import Path
from urllib.parse import quote
import sys
base = Path(sys.argv[1])
text = (base / "user-rule-visual-explainer-structure.md").read_text(encoding="utf-8")
start = text.index("## 図解の構造（visual explainer）")
end = text.index("## 貼り付け用テキスト（ここまで）")
body = text[start:end].strip()
name = "図解の構造"
link = f"cursor://anysphere.cursor-deeplink/rule?name={quote(name)}&text={quote(body)}"
(base / "deeplink-visual-structure.txt").write_text(link, encoding="utf-8")
PY
fi
open "$(cat "$LINK_FILE")"
echo "Cursor で「図解の構造」ルールの確認画面を開きました。保存してください。"

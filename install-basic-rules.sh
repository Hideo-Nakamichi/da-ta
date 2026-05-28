#!/bin/zsh
# ベーシックルール一式を Cursor に登録（deeplink 順）＋ Skills 同期
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
SKILLS_HOME="${HOME}/.cursor/skills"
END_MARK="## 貼り付け用テキスト（ここまで）"

python3 - "$DIR" "$END_MARK" <<'PY'
from pathlib import Path
from urllib.parse import quote
import sys

base = Path(sys.argv[1])
end_mark = sys.argv[2]

def extract(md: Path, start_marker: str) -> str:
    text = md.read_text(encoding="utf-8")
    start = text.index(start_marker)
    end = text.index(end_mark)
    return text[start:end].strip()

def write_deeplink(name: str, body: str, *out_names: str):
    link = f"cursor://anysphere.cursor-deeplink/rule?name={quote(name)}&text={quote(body)}"
    for out in out_names:
        (base / out).write_text(link + "\n", encoding="utf-8")

def write_mdc(path: Path, desc: str, body: str):
    path.write_text(
        f"---\ndescription: {desc}\nalwaysApply: true\n---\n\n{body}\n",
        encoding="utf-8",
    )

rules = [
    ("user-rule-basic-governance.md", "## ベーシックルール運用", "ベーシックルール運用",
     ["deeplink-ベーシックルール運用.txt"], "PASTE-user-rule-basic-governance.txt", None),
    ("user-rule-priority.md", "## ルール優先順位", "ルール優先順位",
     ["deeplink-ルール優先順位.txt"], None, "rule-priority.mdc"),
    ("user-rule-output-tm.md", "## アウトプット・トンマナ", "アウトプット・トンマナ",
     ["deeplink-tonmanna.txt", "deeplink-アウトプット-トンマナ.txt"], "PASTE-user-rule-tonmanna.txt", "output-tonmanna.mdc"),
    ("user-rule-visual-explainer-structure.md", "## 図解の構造（visual explainer）", "図解の構造",
     ["deeplink-visual-structure.txt", "deeplink-図解の構造.txt"], "PASTE-user-rule-visual-structure.txt", "visual-explainer-structure.mdc"),
    ("user-rule-agent.md", "## エージェント・Skills の使い方", "エージェント・Skills",
     ["deeplink-エージェント-Skills.txt"], None, None),
]

for fname, marker, name, deeplinks, paste, mdc in rules:
    body = extract(base / fname, marker)
    write_deeplink(name, body, *deeplinks)
    if paste:
        (base / paste).write_text(body + "\n", encoding="utf-8")
    if mdc:
        write_mdc(base / ".cursor/rules" / mdc, name, body)

prio = extract(base / "user-rule-priority.md", "## ルール優先順位")
gov = extract(base / "user-rule-basic-governance.md", "## ベーシックルール運用")
write_mdc(base / ".cursor/rules/rule-priority.mdc", "ベーシックルール運用・優先順位", gov + "\n\n---\n\n" + prio)
print("deeplinks and PASTE files updated")
PY

mkdir -p "$SKILLS_HOME"
for skill in judge-panel output-characters creating-visual-explainers; do
  rm -rf "$SKILLS_HOME/$skill"
  cp -R "$DIR/.cursor/skills/$skill" "$SKILLS_HOME/$skill"
done
echo "Skills synced to $SKILLS_HOME"

ORDER=(
  "deeplink-ベーシックルール運用.txt"
  "deeplink-ルール優先順位.txt"
  "deeplink-tonmanna.txt"
  "deeplink-visual-structure.txt"
  "deeplink-エージェント-Skills.txt"
)

echo ""
echo "=== ベーシックルール登録 ==="
echo "Cursor で次の順に開き、内容を確認して Save してください。"
echo "（既に同名 Rule がある場合は上書き更新）"
echo ""

for f in "${ORDER[@]}"; do
  path="$DIR/$f"
  if [[ ! -f "$path" ]]; then
    echo "skip missing: $f"
    continue
  fi
  echo "→ $f"
  open "$(cat "$path")"
  sleep 2
done

echo ""
echo "完了。Settings → Rules の順序（上から）:"
echo "  1. ベーシックルール運用"
echo "  2. ルール優先順位"
echo "  3. アウトプット・トンマナ"
echo "  4. 図解の構造"
echo "  5. エージェント・Skills"
echo "  6. レガシー（git / PR 等）"
echo ""
echo "正本: $DIR"

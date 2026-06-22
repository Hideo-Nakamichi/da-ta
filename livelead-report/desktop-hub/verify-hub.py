"""デスクトップ hub の動作確認（Python 経由で Unicode パスを正しく扱う）。"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from livelead_report.cli import cmd_generate, cmd_open
from livelead_report.draft import run_draft


def _default_hub() -> Path:
    desktop = Path.home() / "Desktop"
    for candidate in desktop.iterdir():
        if candidate.is_dir() and (candidate / "hub-config.ini").is_file():
            return candidate
    raise FileNotFoundError(
        "Desktop に hub-config.ini がある作業フォルダが見つかりません。"
        " install-desktop-hub.ps1 を実行してください。"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="デスクトップ hub 検証")
    parser.add_argument("--month", default="2026-05")
    parser.add_argument("--hub", type=Path, default=None)
    parser.add_argument("--skip-draft", action="store_true")
    args = parser.parse_args()

    hub = args.hub or _default_hub()
    csv_dir = hub / "csv"
    html = hub / "reports" / args.month / "index.html"
    html.parent.mkdir(parents=True, exist_ok=True)

    if not csv_dir.is_dir():
        print(f"エラー: csv フォルダがありません: {csv_dir}", file=sys.stderr)
        return 1

    missing = [p.name for p in [
        "月次入力.csv", "所見.csv", "マスタ_KGI.csv",
        "マスタ_月次予算.csv", "履歴.csv", "所見履歴.csv",
    ] if not (csv_dir / p).exists()]
    if missing:
        print(f"エラー: CSV 不足: {', '.join(missing)}", file=sys.stderr)
        return 1

    if not args.skip_draft:
        _, written = run_draft(args.month, csv_dir, only_empty=True)
        print("draft OK:", written or "(変更なし)")

    class G:
        month = args.month
        source = "csv"
        data_dir = str(csv_dir)
        output = str(html)
        dry_run = False
        force = False
        no_archive = False
        deploy = False

    if cmd_generate(G()) != 0:
        return 1
    print("generate OK:", html)

    class O:
        month = args.month
        output = str(html)
        serve = False
        port = 8765

    if not html.exists():
        print("エラー: HTML が生成されていません", file=sys.stderr)
        return 1

    print("verify-hub: すべて成功")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

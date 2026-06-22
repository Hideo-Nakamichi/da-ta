from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .context import build_context
from .draft import apply_auto_narrative, run_draft
from .hub import (
    apply_hub_env,
    hub_paths,
    load_hub_config,
    record_publish_url,
    workflow_options,
)
from .render import write_report
from .schema import load_config
from .sheets import csv_data_dir, load_sheet_data
from .sheets_write import archive_sheet_data, save_narrative_fields


def _package_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _default_output(month: str) -> Path:
    return _package_root() / "dist" / month / "index.html"


def _narrative_labels(config) -> dict[str, str]:
    return {n.id: n.label for n in config.narrative_fields}


def _all_narrative_field_ids(config) -> list[str]:
    return [n.id for n in config.narrative_fields]


def _resolve_hub_args(args: argparse.Namespace) -> None:
    """--hub 指定時に paths / source / output / env を hub-config から補完。"""
    if not getattr(args, "hub", None):
        return
    hub_arg = str(args.hub).strip().strip('"').rstrip("\\/")
    hub = Path(hub_arg).resolve()
    cp = load_hub_config(hub)
    apply_hub_env(cp)
    paths = hub_paths(hub)
    wf = workflow_options(cp)

    if not getattr(args, "data_dir", None):
        args.data_dir = str(paths["csv"])
    if not getattr(args, "output", None) and getattr(args, "month", None):
        args.output = str(paths["reports"] / args.month / "index.html")
    if hasattr(args, "source") and not getattr(args, "_source_cli", False):
        if wf["source"] in ("csv", "google"):
            args.source = wf["source"]
    if getattr(args, "auto_narrative", None) is None:
        args.auto_narrative = wf["auto_narrative"]
    if not getattr(args, "path", None) and getattr(args, "month", None):
        args.path = str(paths["reports"] / args.month)
    args._hub_path = hub_paths(hub)["hub"]


def _archive(
    sheet,
    context: dict,
    data_dir: Path,
    *,
    google: bool,
) -> None:
    config = load_config()
    labels = _narrative_labels(config)
    review_ym = context["meta"]["review_month"]
    action_ym = context["meta"]["action_month"]
    fields = {fid: sheet.narrative.get(fid, "") for fid in _all_narrative_field_ids(config)}

    archive_sheet_data(
        data_dir,
        sheet,
        action_ym,
        review_ym,
        list(sheet.metrics.keys()),
        fields,
        labels,
        google=google,
    )


def cmd_generate(args: argparse.Namespace) -> int:
    _resolve_hub_args(args)
    if args.auto_narrative is None:
        args.auto_narrative = True
    config = load_config()

    sheet = load_sheet_data(args.month, args.source, args.data_dir)

    if args.auto_narrative:
        written = apply_auto_narrative(
            sheet,
            config,
            only_empty=not args.overwrite_narrative,
            use_llm=args.llm if args.llm else None,
            llm_model=args.llm_model,
        )
        if written:
            print("所見を自動生成:", ", ".join(written))

    context = build_context(sheet, config)
    context["meta"]["edit_enabled"] = True

    missing_metrics = context["validation"]["missing_required"]
    missing_actions = context["validation"]["missing_actions"]

    if missing_metrics and not args.force:
        print("エラー: 必須指標が未入力です:", ", ".join(missing_metrics), file=sys.stderr)
        print("  --force で未入力のまま生成できます", file=sys.stderr)
        return 1

    if missing_actions and not args.force:
        print("エラー: アクションプラン未入力です:", ", ".join(missing_actions), file=sys.stderr)
        print("  --auto-narrative または --llm を確認してください", file=sys.stderr)
        return 1

    out = Path(args.output) if args.output else _default_output(args.month)

    if args.dry_run:
        print(json.dumps(context, ensure_ascii=False, indent=2, default=str))
        return 0

    write_report(context, out)
    print(f"生成完了: {out}")

    if not args.no_archive:
        data_dir = csv_data_dir(args.data_dir)
        google_archive = args.source == "google"
        _archive(sheet, context, data_dir, google=google_archive)
        where = "Google シート + csv" if google_archive else str(data_dir)
        print(f"履歴・所見履歴を更新: {where}")

        if args.source == "google":
            from .sheets_write import save_narrative_fields

            fields = {fid: sheet.narrative.get(fid, "") for fid in _all_narrative_field_ids(config)}
            save_narrative_fields(fields, data_dir, google=True, labels=_narrative_labels(config))

    if args.deploy:
        hub = getattr(args, "_hub_path", None)
        return cmd_deploy(
            argparse.Namespace(
                month=args.month,
                path=str(out.parent),
                domain=getattr(args, "domain", None),
                hub=hub,
            )
        )

    return 0


def cmd_deploy(args: argparse.Namespace) -> int:
    if getattr(args, "hub", None):
        _resolve_hub_args(args)

    hub = getattr(args, "hub", None) or getattr(args, "_hub_path", None)
    deploy_dir = Path(args.path) if args.path else None
    if deploy_dir is None and hub:
        deploy_dir = Path(hub) / "reports" / args.month
    if deploy_dir is None:
        deploy_dir = _default_output(args.month).parent
    if not deploy_dir.exists():
        print(f"エラー: デプロイ元が見つかりません: {deploy_dir}", file=sys.stderr)
        return 1

    domain = args.domain or f"ll-report-{args.month.replace('-', '')}"
    url = f"https://{domain}.surge.sh"
    surge_domain = domain if domain.endswith(".surge.sh") else f"{domain}.surge.sh"
    npx = shutil.which("npx") or shutil.which("npx.cmd")
    if not npx:
        print("エラー: npx が見つかりません。Node.js をインストールしてください。", file=sys.stderr)
        return 1
    cmd = [npx, "surge", str(deploy_dir.resolve()), surge_domain]
    print("実行:", " ".join(cmd))
    try:
        subprocess.run(cmd, check=True)
    except FileNotFoundError:
        print("エラー: npx が見つかりません。Node.js をインストールしてください。", file=sys.stderr)
        return 1
    except subprocess.CalledProcessError as e:
        print(f"surge デプロイ失敗: {e}", file=sys.stderr)
        return 1

    print(f"デプロイ完了: {url}")

    hub = getattr(args, "hub", None) or getattr(args, "_hub_path", None)
    if hub:
        record_publish_url(Path(hub), args.month, url)
        print(f"URL を記録: {Path(hub) / 'published-urls.csv'}")
    return 0


def cmd_open(args: argparse.Namespace) -> int:
    _resolve_hub_args(args)
    out = Path(args.output) if args.output else _default_output(args.month)
    if not out.exists():
        print(f"エラー: ファイルがありません: {out}", file=sys.stderr)
        return 1

    if args.serve:
        serve_dir = out.parent
        port = args.port
        url = f"http://127.0.0.1:{port}/index.html"

        class Handler(SimpleHTTPRequestHandler):
            def __init__(self, *a, **kw):
                super().__init__(*a, directory=str(serve_dir), **kw)

        server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
        print(f"プレビュー: {url}")
        print("  停止: Ctrl+C")
        webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\n停止しました")
        finally:
            server.server_close()
        return 0

    uri = out.resolve().as_uri()
    print(f"ブラウザで開きます: {uri}")
    if not webbrowser.open(uri):
        print("ブラウザを自動起動できませんでした。上記 URL をコピーして開いてください。", file=sys.stderr)
        return 1
    return 0


def cmd_draft(args: argparse.Namespace) -> int:
    _resolve_hub_args(args)
    data_dir = csv_data_dir(args.data_dir)
    try:
        drafts, written = run_draft(
            args.month,
            data_dir,
            only_empty=not args.overwrite,
            use_llm=args.llm,
            llm_model=args.llm_model,
            dry_run=args.dry_run,
        )
    except FileNotFoundError as e:
        print(f"エラー: {e}", file=sys.stderr)
        return 1

    if args.dry_run:
        print(json.dumps(drafts, ensure_ascii=False, indent=2))
        return 0

    print(f"所見下書きを更新: {data_dir / '所見.csv'}")
    print("  書き込み:", ", ".join(written) if written else "（空欄なし — 変更なし）")
    return 0


def cmd_save(args: argparse.Namespace) -> int:
    """報告書の編集 JSON を Google シート / CSV / 履歴へ確定保存。"""
    _resolve_hub_args(args)
    config = load_config()

    narrative_file = Path(args.narrative_file) if args.narrative_file else None
    if not narrative_file:
        hub = getattr(args, "_hub_path", None)
        if hub:
            candidate = Path(hub) / "reports" / args.month / "narrative-edits.json"
            if candidate.is_file():
                narrative_file = candidate
    if not narrative_file or not narrative_file.is_file():
        print("エラー: narrative-edits.json が見つかりません。", file=sys.stderr)
        print("  報告書で「確定JSONを保存」→ 5-save.bat", file=sys.stderr)
        return 1

    payload = json.loads(narrative_file.read_text(encoding="utf-8"))
    fields = payload.get("fields") or payload
    if not isinstance(fields, dict):
        print("エラー: JSON 形式が不正です", file=sys.stderr)
        return 1

    sheet = load_sheet_data(args.month, args.source, args.data_dir)
    for fid, text in fields.items():
        if isinstance(text, str):
            sheet.narrative[fid] = text

    data_dir = csv_data_dir(args.data_dir)
    google = args.source == "google"
    save_narrative_fields(
        {fid: sheet.narrative.get(fid, "") for fid in _all_narrative_field_ids(config)},
        data_dir,
        google=google,
        labels=_narrative_labels(config),
    )

    context = build_context(sheet, config)
    if not args.no_archive:
        _archive(sheet, context, data_dir, google=google)

    if args.regenerate:
        out = Path(args.output) if args.output else _default_output(args.month)
        context["meta"]["edit_enabled"] = True
        write_report(context, out)
        print(f"報告書を再生成: {out}")

    print("所見を確定保存しました（所見 + 所見履歴" + (" + Google" if google else "") + "）")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="generate-report",
        description="LiveLead 月次報告書をスプレッドシートから生成",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    gen = sub.add_parser("generate", help="HTML を生成")
    gen.add_argument("--month", required=True, help="アクション月 YYYY-MM")
    gen.add_argument("--hub", default=None, help="Desktop hub（hub-config.ini を読む）")
    gen.add_argument("--source", choices=["csv", "google"], default="csv", help="データソース")
    gen.add_argument("--data-dir", default=None, help="CSV ディレクトリ")
    gen.add_argument("--output", default=None, help="出力 HTML パス")
    gen.add_argument("--dry-run", action="store_true")
    gen.add_argument("--force", action="store_true")
    gen.add_argument("--no-archive", action="store_true")
    gen.add_argument("--deploy", action="store_true")
    gen.add_argument("--domain", default=None, help="surge ドメイン（拡張子なし）")
    gen.add_argument(
        "--auto-narrative",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="空欄の所見をハイブリッド AI で自動生成（既定: hub-config）",
    )
    gen.add_argument("--overwrite-narrative", action="store_true", help="既存所見も AI で上書き")
    gen.add_argument("--llm", action="store_true", help="OPENAI_API_KEY があれば LLM を使用")
    gen.add_argument("--llm-model", default="gpt-4o-mini")
    gen.set_defaults(func=cmd_generate, _source_cli=False)

    dep = sub.add_parser("deploy", help="surge デプロイ + URL 記録")
    dep.add_argument("--month", required=True)
    dep.add_argument("--hub", default=None, help="URL 記録先 hub")
    dep.add_argument("--path", default=None)
    dep.add_argument("--domain", default=None)
    dep.set_defaults(func=cmd_deploy)

    opn = sub.add_parser("open", help="HTML をブラウザで開く")
    opn.add_argument("--month", required=True)
    opn.add_argument("--hub", default=None)
    opn.add_argument("--output", default=None)
    opn.add_argument("--serve", action="store_true")
    opn.add_argument("--port", type=int, default=8765)
    opn.set_defaults(func=cmd_open)

    drf = sub.add_parser("draft", help="所見.csv に下書き（レガシー）")
    drf.add_argument("--month", required=True)
    drf.add_argument("--hub", default=None)
    drf.add_argument("--data-dir", default=None)
    drf.add_argument("--overwrite", action="store_true")
    drf.add_argument("--dry-run", action="store_true")
    drf.add_argument("--llm", action="store_true")
    drf.add_argument("--llm-model", default="gpt-4o-mini")
    drf.set_defaults(func=cmd_draft)

    sav = sub.add_parser("save", help="編集済み所見をシートへ確定")
    sav.add_argument("--month", required=True)
    sav.add_argument("--hub", default=None)
    sav.add_argument("--source", choices=["csv", "google"], default="csv")
    sav.add_argument("--data-dir", default=None)
    sav.add_argument("--narrative-file", default=None, help="narrative-edits.json")
    sav.add_argument("--output", default=None)
    sav.add_argument("--no-archive", action="store_true")
    sav.add_argument("--regenerate", action="store_true", help="保存後に HTML を再生成")
    sav.set_defaults(func=cmd_save, _source_cli=False)

    args = parser.parse_args(argv)

    # --source を CLI で明示したか
    if args.command in ("generate", "save") and "--source" in (argv or sys.argv[1:]):
        args._source_cli = True

    return args.func(args)


def entrypoint() -> None:
    raise SystemExit(main())


if __name__ == "__main__":
    raise SystemExit(main())

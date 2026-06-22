"""v0.3 tests: hub, auto-narrative, edit HTML."""

import shutil
from pathlib import Path

from livelead_report.context import build_context
from livelead_report.draft import apply_auto_narrative
from livelead_report.hub import load_hub_config, record_publish_url, workflow_options
from livelead_report.render import render_html
from livelead_report.schema import load_config
from livelead_report.sheets import load_from_csv_dir

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "current"
EXAMPLE_INI = Path(__file__).resolve().parents[1] / "desktop-hub" / "hub-config.example.ini"


def test_apply_auto_narrative_fills_empty_actions(tmp_path):
    dest = tmp_path / "data"
    dest.mkdir()
    for name in (
        "月次入力.csv",
        "所見.csv",
        "マスタ_KGI.csv",
        "マスタ_月次予算.csv",
        "履歴.csv",
        "所見履歴.csv",
    ):
        shutil.copy(DATA_DIR / name, dest / name)

    (dest / "所見.csv").write_text(
        "フィールドID,見出し,本文\n"
        "toy_action,おもちゃ_アクション月のプラン,\n"
        "ehon_action,絵本_アクション月のプラン,\n"
        "rental_action,レンタル_アクション月のプラン,\n",
        encoding="utf-8-sig",
    )

    sheet = load_from_csv_dir(dest, "2026-05")
    config = load_config()
    written = apply_auto_narrative(sheet, config, only_empty=True, use_llm=False)
    assert "toy_action" in written
    assert "①" in sheet.narrative["toy_action"]
    ctx = build_context(sheet, config)
    assert ctx["validation"]["ok"] is True


def test_record_publish_url(tmp_path):
    hub = tmp_path / "hub"
    (hub / "reports" / "2026-06").mkdir(parents=True)
    (hub / "hub-config.ini").write_text(
        "[urls]\nsurge=https://old.example\n", encoding="utf-8"
    )

    record_publish_url(hub, "2026-06", "https://ll-report-202606.surge.sh")

    csv_text = (hub / "published-urls.csv").read_text(encoding="utf-8-sig")
    assert "2026-06" in csv_text
    assert "ll-report-202606" in csv_text
    assert (hub / "publish-site.url").read_text(encoding="ascii").find("202606") > 0
    assert (hub / "reports" / "2026-06" / "publish.url").is_file()
    assert "202606" in (hub / "hub-config.ini").read_text(encoding="utf-8")


def test_hub_workflow_options(tmp_path):
    ini = tmp_path / "hub-config.ini"
    shutil.copy(EXAMPLE_INI, ini)
    cp = load_hub_config(tmp_path)
    wf = workflow_options(cp)
    assert wf["source"] == "csv"  # credentials 未設定時は csv にフォールバック
    assert wf["auto_narrative"] is True


def test_load_hub_config_with_bom(tmp_path):
    ini = tmp_path / "hub-config.ini"
    ini.write_text("[defaults]\nmonth=2026-06\n", encoding="utf-8-sig")
    cp = load_hub_config(tmp_path)
    assert cp.get("defaults", "month") == "2026-06"


def test_render_edit_toolbar():
    sheet = load_from_csv_dir(DATA_DIR, "2026-05")
    config = load_config()
    ctx = build_context(sheet, config)
    ctx["meta"]["edit_enabled"] = True
    html = render_html(ctx)
    assert "edit-toolbar" in html
    assert "data-narrative-id=\"toy_action\"" in html
    assert "narrative-edits.json" in html

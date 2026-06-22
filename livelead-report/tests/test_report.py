import pytest



from livelead_report.context import build_context

from livelead_report.months import review_month, report_title

from livelead_report.narrative import parse_actions

from livelead_report.render import render_html

from livelead_report.schema import load_config

from livelead_report.sheets import load_from_csv_dir

from pathlib import Path





DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "current"





def test_time_model_may_report():

    assert review_month("2026-05") == "2026-04"

    assert report_title("2026-04", "2026-05") == "月次報告書｜4月振り返り・5月アクション"





def test_parse_actions():

    text = "① LP改修｜目安: 新規15件\n② キーワード集中｜目安: CPA 2万円"

    items = parse_actions(text)

    assert len(items) == 2

    assert items[0]["task"] == "LP改修"

    assert "15" in items[0]["goal"]





def test_load_csv_and_build_context():

    sheet = load_from_csv_dir(DATA_DIR, "2026-05")

    config = load_config()

    ctx = build_context(sheet, config)



    assert ctx["meta"]["month"] == "2026-05"

    assert ctx["meta"]["review_month"] == "2026-04"

    assert ctx["meta"]["title"] == "月次報告書｜4月振り返り・5月アクション"

    assert ctx["meta"]["pdca_full"] is True

    assert ctx["validation"]["ok"] is True

    assert ctx["toy"]["card"]["active"]["actual"] is not None
    assert ctx["toy"]["card"]["active"]["actual"] > 0

    assert len(ctx["toy"]["pdca"]["actions"]) >= 1

    assert ctx["toy"]["pdca"]["plan_prev"]  # from 所見履歴 2026-04



def test_render_html_contains_sections():

    sheet = load_from_csv_dir(DATA_DIR, "2026-05")

    config = load_config()

    ctx = build_context(sheet, config)

    html = render_html(ctx)



    assert "月次報告書｜4月振り返り・5月アクション" in html

    assert "13期" not in html or "hero-eyebrow" not in html
    assert "入力:" not in html
    assert "期末目標" in html
    assert "fiscal-chart-toy" in html
    assert 'class="fiscal-chart-svg"' in html
    assert "年間会員数目標" in html
    assert "会員数（通期）" in html
    assert "#2563EB" in html
    assert "#DC2626" in html
    assert "実績（会員数）" in html
    assert "目標（会員数）" in html

    assert "おもちゃのサブスク" in html

    assert "5月のアクション" in html
    assert "具体的にやること" in html
    assert "Instagram連携キャンペーン" in html

    assert "4月の結果" in html

    assert "noindex" in html

    assert "<svg" in html

    assert "fiscal-row" in html or "通期" in html

    assert "CPA" in html

    assert "#00704A" in html or "00704A" in html


def test_draft_writes_empty_fields(tmp_path):
    import shutil

    from livelead_report.draft import run_draft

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

    narrative = dest / "所見.csv"
    narrative.write_text(
        "フィールドID,見出し,本文\n"
        "toy_action,おもちゃ_アクション月のプラン,\n"
        "ehon_action,絵本_アクション月のプラン,\n"
        "rental_action,レンタル_アクション月のプラン,\n",
        encoding="utf-8-sig",
    )

    drafts, written = run_draft("2026-05", dest, only_empty=True)
    assert "toy_action" in written
    assert "①" in drafts["toy_action"]


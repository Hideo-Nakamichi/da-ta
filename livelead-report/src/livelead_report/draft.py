"""所見タブ向けの下書き生成（ルールベース + 任意 OpenAI）。"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from .archive import _read_csv, _write_csv
from .context import build_context
from .narrative import build_priorities_suggestions
from .schema import Config, load_config
from .sheets import SheetData, csv_data_dir, load_sheet_data

DRAFT_FIELD_IDS = (
    "summary_oneline",
    "summary_good",
    "summary_issues",
    "toy_result",
    "toy_action",
    "ehon_result",
    "ehon_action",
    "rental_result",
    "rental_action",
    "priorities_top3",
)


def _status(actual: float | None, budget: float | None) -> str:
    if actual is None or budget is None or budget == 0:
        return "要確認"
    rate = actual / budget
    if rate >= 1.0:
        return "達成"
    if rate >= 0.9:
        return "概ね達成"
    if rate >= 0.8:
        return "一部未達"
    return "未達"


def _mom_text(mom: float | None) -> str:
    if mom is None:
        return ""
    pct = mom * 100
    if pct > 0:
        return f"前月比+{pct:.1f}%"
    if pct < 0:
        return f"前月比{pct:.1f}%"
    return "前月比横ばい"


def _int(v: float | None) -> str:
    if v is None:
        return "—"
    return f"{int(v):,}"


def _draft_result(
    label: str,
    card: dict[str, Any],
    review_label: str,
) -> str:
    active = card["active"]
    new_s = card["new_signups"]
    st = _status(new_s.get("actual"), new_s.get("budget"))
    mom = _mom_text(new_s.get("mom_change"))
    parts = [
        f"{st} — {review_label}の新規{_int(new_s.get('actual'))}件",
    ]
    if new_s.get("budget") is not None:
        parts[0] += f"（予算{_int(new_s.get('budget'))}）"
    if mom:
        parts.append(mom)
    parts.append(
        f"会員{_int(active.get('actual'))}人（予算{_int(active.get('budget'))}）"
    )
    return f"{label}: " + "。".join(parts) + "。"


def _next_budget(budget: float | None, actual: float | None) -> int | None:
    if budget is not None:
        return max(int(budget), 1)
    if actual is not None:
        return max(int(actual * 1.05), 1)
    return None


def _draft_action(
    biz_label: str,
    card: dict[str, Any],
    action_label: str,
    focus: str,
) -> str:
    new_s = card["new_signups"]
    target = _next_budget(new_s.get("budget"), new_s.get("actual"))
    goal_new = f"新規{target}件/月" if target else "新規件数を前月超え"
    st = _status(new_s.get("actual"), new_s.get("budget"))

    if st in ("未達", "一部未達"):
        title = f"{focus}の改善"
        detail = f"・{focus}のボトルネックを特定し、2週間でABテスト\n・数値ダッシュボードで週次モニタリング"
    else:
        title = f"{focus}の伸長"
        detail = f"・好調な導線を横展開（LP・SNS・既存リスト）\n・{action_label}に向けた施策を1本追加"

    return (
        f"① {title}\n"
        f"{detail}\n"
        f"目標: {goal_new}"
    )


def build_rule_based_drafts(context: dict[str, Any]) -> dict[str, str]:
    meta = context["meta"]
    review_label = meta["review_label"]
    action_label = meta["action_label"]

    toy = context["toy"]["card"]
    ehon = context["ehon"]["card"]
    rental = context["rental"]["card"]

    toy_r = _draft_result("おもちゃ", toy, review_label)
    ehon_r = _draft_result("絵本", ehon, review_label)
    rental_r = _draft_result("レンタル", rental, review_label)

    toy_a = _draft_action("おもちゃ", toy, action_label, "新規獲得導線")
    ehon_a = _draft_action("絵本", ehon, action_label, "読書体験・トライアル移行")
    rental_a = _draft_action("レンタル", rental, action_label, "広告CVR・LP")

    good_bits: list[str] = []
    issue_bits: list[str] = []
    for name, card in (("おもちゃ", toy), ("絵本", ehon), ("レンタル", rental)):
        ns = card["new_signups"]
        st = _status(ns.get("actual"), ns.get("budget"))
        if st in ("達成", "概ね達成"):
            good_bits.append(f"{name}の新規は{st}")
        elif st in ("未達", "一部未達"):
            issue_bits.append(
                f"{name}新規が予算比未達（{_int(ns.get('actual'))}/{_int(ns.get('budget'))}件）"
            )

    oneline = f"{review_label}振り返り: "
    if good_bits:
        oneline += "、".join(good_bits[:2]) + "。"
    if issue_bits:
        oneline += "課題は" + issue_bits[0] + "。"
    else:
        oneline += "3事業とも大きな崩れなし。"

    drafts = {
        "summary_oneline": oneline,
        "summary_good": "。".join(good_bits) + "。" if good_bits else "",
        "summary_issues": "。".join(issue_bits) + "。" if issue_bits else "",
        "toy_result": toy_r,
        "ehon_result": ehon_r,
        "rental_result": rental_r,
        "toy_action": toy_a,
        "ehon_action": ehon_a,
        "rental_action": rental_a,
    }
    drafts["priorities_top3"] = build_priorities_suggestions(
        drafts["toy_action"], drafts["ehon_action"], drafts["rental_action"]
    )
    return drafts


def _llm_drafts(context: dict[str, Any], model: str) -> dict[str, str] | None:
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        return None

    meta = context["meta"]
    payload_metrics: dict[str, Any] = {}
    for key in ("toy", "ehon", "rental"):
        biz = context[key]
        payload_metrics[key] = {
            "active": biz["card"]["active"],
            "new_signups": biz["card"]["new_signups"],
            "ads": biz.get("ads"),
        }

    system = (
        "LiveLead月次報告の所見をJSONで書く。キーは summary_oneline, summary_good, "
        "summary_issues, toy_result, toy_action, ehon_result, ehon_action, "
        "rental_result, rental_action, priorities_top3。"
        "actionは①タイトル\\n・具体\\n目標: 形式。日本語。数値は入力データを引用。"
    )
    user = json.dumps(
        {
            "review_month": meta["review_month"],
            "action_month": meta["action_month"],
            "metrics": payload_metrics,
        },
        ensure_ascii=False,
    )

    body = json.dumps(
        {
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.4,
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        content = data["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        return {k: str(parsed[k]) for k in DRAFT_FIELD_IDS if k in parsed}
    except (urllib.error.URLError, KeyError, json.JSONDecodeError, IndexError):
        return None


def generate_drafts(
    sheet: SheetData,
    config: Config,
    *,
    use_llm: bool = False,
    llm_model: str = "gpt-4o-mini",
) -> dict[str, str]:
    context = build_context(sheet, config)
    if use_llm:
        llm = _llm_drafts(context, llm_model)
        if llm:
            base = build_rule_based_drafts(context)
            for k, v in llm.items():
                if v.strip():
                    base[k] = v
            if not base.get("priorities_top3"):
                base["priorities_top3"] = build_priorities_suggestions(
                    base.get("toy_action", ""),
                    base.get("ehon_action", ""),
                    base.get("rental_action", ""),
                )
            return base
    return build_rule_based_drafts(context)


def write_narrative_csv(
    path: Path,
    updates: dict[str, str],
    *,
    only_empty: bool = True,
) -> list[str]:
    """所見.csv を更新。戻り値は書き込んだフィールドID。"""
    rows = _read_csv(path)
    written: list[str] = []
    for row in rows[1:]:
        if not row or not row[0].strip():
            continue
        fid = row[0].strip()
        if fid not in updates:
            continue
        while len(row) < 3:
            row.append("")
        if only_empty and row[2].strip():
            continue
        row[2] = updates[fid]
        written.append(fid)
    _write_csv(path, rows)
    return written


def apply_auto_narrative(
    sheet: SheetData,
    config: Config,
    *,
    only_empty: bool = True,
    use_llm: bool | None = None,
    llm_model: str = "gpt-4o-mini",
) -> list[str]:
    """空欄の所見をハイブリッド（ルール + 任意 LLM）で sheet.narrative に反映。"""
    if use_llm is None:
        use_llm = bool(os.environ.get("OPENAI_API_KEY", "").strip())
    drafts = generate_drafts(sheet, config, use_llm=use_llm, llm_model=llm_model)
    written: list[str] = []
    for fid, text in drafts.items():
        if only_empty and sheet.narrative.get(fid, "").strip():
            continue
        if text.strip():
            sheet.narrative[fid] = text
            written.append(fid)
    return written


def run_draft(
    month: str,
    data_dir: Path | None,
    *,
    only_empty: bool = True,
    use_llm: bool = False,
    llm_model: str = "gpt-4o-mini",
    dry_run: bool = False,
) -> tuple[dict[str, str], list[str]]:
    sheet = load_sheet_data(month, "csv", str(data_dir) if data_dir else None)
    config = load_config()
    drafts = generate_drafts(sheet, config, use_llm=use_llm, llm_model=llm_model)

    if dry_run:
        return drafts, list(drafts.keys())

    dir_path = data_dir or csv_data_dir(None)
    narrative_path = dir_path / "所見.csv"
    if not narrative_path.exists():
        raise FileNotFoundError(f"所見.csv が見つかりません: {narrative_path}")

    written = write_narrative_csv(narrative_path, drafts, only_empty=only_empty)
    return drafts, written

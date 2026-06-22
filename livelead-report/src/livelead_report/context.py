from __future__ import annotations

from typing import Any

from .archive import get_narrative_field
from .months import (
    fiscal_month_list,
    is_first_fiscal_report,
    month_label,
    report_title,
    review_month,
    shift_month,
)
from .narrative import (
    build_kpi_hints,
    build_priorities_suggestions,
    compute_ad_roi,
    parse_actions,
)
from .schema import Config, required_metric_ids
from .sheets import SheetData

ACTION_FIELDS = ("toy_action", "ehon_action", "rental_action")

BUSINESS_CFG = {
    "toy": {
        "prefix": "toy",
        "active_id": "TOY_ACTIVE",
        "new_id": "TOY_NEW",
        "ad_id": "TOY_AD_SPEND",
        "rev_id": "TOY_MRR",
        "target_key": "active_members",
    },
    "ehon": {
        "prefix": "ehon",
        "active_id": "EHON_ACTIVE",
        "new_id": "EHON_NEW",
        "ad_id": "EHON_AD_SPEND",
        "rev_id": "EHON_MRR",
        "target_key": "active_members",
    },
    "rental": {
        "prefix": "rental",
        "active_id": "FBR_ACTIVE",
        "new_id": "FBR_NEW",
        "ad_id": "FBR_AD_SPEND",
        "rev_id": "FBR_REV",
        "target_key": "active_users",
    },
}

PREFIX_MAP = {"toy": "TOY_", "ehon": "EHON_", "rental": "FBR_"}


def _get_metric(sheet: SheetData, metric_id: str) -> dict[str, Any]:
    return sheet.metrics.get(metric_id, {})


def _metric_value(sheet: SheetData, metric_id: str, key: str = "actual") -> float | None:
    return _get_metric(sheet, metric_id).get(key)


def _enrich_metric(
    sheet: SheetData,
    metric_id: str,
    annual_target: float | None = None,
    review_ym: str | None = None,
) -> dict[str, Any]:
    m = _get_metric(sheet, metric_id)
    actual = m.get("actual")
    budget = m.get("budget")
    if budget is None and metric_id in sheet.budget_by_metric:
        budget = sheet.budget_by_metric[metric_id]

    achievement = None
    if budget and budget != 0 and actual is not None:
        achievement = actual / budget

    progress = None
    if annual_target and annual_target != 0 and actual is not None:
        progress = actual / annual_target

    prev = m.get("prev")
    if prev is None and review_ym:
        prev_ym = shift_month(review_ym, -1)
        prev = _history_value(sheet.history, prev_ym, metric_id)
    mom = None
    if prev and prev != 0 and actual is not None:
        mom = (actual - prev) / prev

    return {
        "id": metric_id,
        "label": m.get("label", metric_id),
        "unit": m.get("unit", ""),
        "actual": actual,
        "budget": budget,
        "prev": prev,
        "achievement_rate": achievement,
        "annual_target": annual_target or m.get("annual_target"),
        "progress_rate": progress or m.get("progress_rate"),
        "mom_change": mom,
        "memo": m.get("memo", ""),
        "missing": actual is None,
    }


def _history_value(
    history: list[dict[str, Any]], ym: str, metric_id: str
) -> float | None:
    for row in history:
        mid = row.get("指標ID") or row.get("metric_id")
        mmonth = row.get("会計月") or row.get("fiscal_month")
        if mid == metric_id and mmonth == ym:
            raw = row.get("実績値") or row.get("actual")
            if raw in (None, ""):
                return None
            try:
                return float(str(raw).replace(",", ""))
            except ValueError:
                return None
    return None


def _fiscal_series(
    sheet: SheetData,
    config: Config,
    active_id: str,
    review_ym: str,
) -> list[dict[str, Any]]:
    months = fiscal_month_list(
        config.fiscal_period["start"], config.fiscal_period["end"]
    )
    series: list[dict[str, Any]] = []
    for ym in months:
        if ym == review_ym:
            actual = _metric_value(sheet, active_id)
        else:
            actual = _history_value(sheet.history, ym, active_id)
        budget = sheet.budget_matrix.get(active_id, {}).get(ym)
        series.append({"month": ym, "actual": actual, "budget": budget})
    return series


def _build_pdca(
    sheet: SheetData,
    business: str,
    prefix: str,
    review_ym: str,
    metrics: dict[str, Any],
    pdca_full: bool,
) -> dict[str, Any]:
    action_raw = sheet.narrative.get(f"{prefix}_action", "")
    actions = parse_actions(action_raw)

    plan_prev = sheet.narrative.get(f"{prefix}_plan_prev", "")
    if not plan_prev.strip() and pdca_full:
        plan_prev = get_narrative_field(
            sheet.narrative_history, review_ym, f"{prefix}_action"
        )

    result = sheet.narrative.get(f"{prefix}_result", "")
    kpi_hints = (
        build_kpi_hints(business, metrics, plan_prev, result) if pdca_full else []
    )

    return {
        "plan_prev": plan_prev,
        "result": result,
        "actions": actions,
        "action_raw": action_raw,
        "kpi_hints": kpi_hints,
        "show_result": pdca_full,
        "show_plan_prev": pdca_full and bool(plan_prev.strip()),
    }


def _build_ads(
    metrics: dict[str, Any], ad_id: str, new_id: str, rev_id: str
) -> dict[str, Any] | None:
    ad = metrics.get(ad_id, {})
    spend = ad.get("actual")
    budget = ad.get("budget")
    if spend is None and budget is None:
        return None
    new_m = metrics.get(new_id, {})
    rev_m = metrics.get(rev_id, {})
    roi = compute_ad_roi(spend, new_m.get("actual"), rev_m.get("actual"))
    return {
        "spend": ad,
        "new_signups": new_m,
        "revenue": rev_m,
        "cpa": roi["cpa"],
        "roas": roi["roas"],
    }


def build_business_card(
    sheet: SheetData,
    config: Config,
    business: str,
    active_id: str,
    new_id: str,
    target_key: str,
    review_ym: str,
) -> dict[str, Any]:
    targets = config.annual_targets[business]
    annual = targets.get(target_key)
    active = _enrich_metric(sheet, active_id, annual, review_ym=review_ym)
    budget_gap = None
    if active["actual"] is not None and active["budget"] is not None:
        budget_gap = active["actual"] - active["budget"]

    return {
        "label": targets.get("label", business),
        "active": active,
        "new_signups": _enrich_metric(sheet, new_id, review_ym=review_ym),
        "churn_rate_target": targets.get("churn_rate_pct"),
        "budget_gap": budget_gap,
    }


def build_business(
    sheet: SheetData,
    config: Config,
    key: str,
    review_ym: str,
    pdca_full: bool,
) -> dict[str, Any]:
    cfg = BUSINESS_CFG[key]
    pfx = PREFIX_MAP[key]
    metrics = {
        mid: _enrich_metric(sheet, mid, review_ym=review_ym)
        for mid in sheet.metrics
        if mid.startswith(pfx)
    }

    card = build_business_card(
        sheet,
        config,
        key,
        cfg["active_id"],
        cfg["new_id"],
        cfg["target_key"],
        review_ym,
    )
    pdca = _build_pdca(sheet, key, cfg["prefix"], review_ym, metrics, pdca_full)
    ads = _build_ads(metrics, cfg["ad_id"], cfg["new_id"], cfg["rev_id"])
    fiscal = _fiscal_series(sheet, config, cfg["active_id"], review_ym)

    out: dict[str, Any] = {
        "card": card,
        "metrics": metrics,
        "pdca": pdca,
        "ads": ads,
        "fiscal_series": fiscal,
    }
    if key == "rental":
        out["funnel"] = {
            "sessions": _metric_value(sheet, "FBR_GA4_SESSIONS"),
            "cv": _metric_value(sheet, "FBR_GA4_CV"),
            "deals": _metric_value(sheet, "FBR_NEW"),
        }
    return out


def validate_actions(sheet: SheetData) -> list[str]:
    missing: list[str] = []
    for fid in ACTION_FIELDS:
        raw = sheet.narrative.get(fid, "").strip()
        if not raw or not parse_actions(raw, 1):
            missing.append(fid)
    return missing


def build_context(sheet: SheetData, config: Config) -> dict[str, Any]:
    action_ym = sheet.target_month
    review_ym = review_month(action_ym)
    pdca_full = not is_first_fiscal_report(action_ym, config.fiscal_period["start"])

    missing_metrics = [
        mid for mid in required_metric_ids(config) if _metric_value(sheet, mid) is None
    ]
    missing_actions = validate_actions(sheet)

    toy_action = sheet.narrative.get("toy_action", "")
    ehon_action = sheet.narrative.get("ehon_action", "")
    rental_action = sheet.narrative.get("rental_action", "")
    priorities = sheet.narrative.get("priorities_top3", "").strip()
    if not priorities:
        priorities = build_priorities_suggestions(toy_action, ehon_action, rental_action)

    return {
        "meta": {
            "month": action_ym,
            "action_month": action_ym,
            "review_month": review_ym,
            "action_label": month_label(action_ym),
            "review_label": month_label(review_ym),
            "title": report_title(review_ym, action_ym),
            "author": sheet.author,
            "completed_at": sheet.completed_at,
            "fiscal_period": config.fiscal_period["name"],
            "pdca_full": pdca_full,
            "edit_enabled": False,
        },
        "summary": {
            "oneline": sheet.narrative.get("summary_oneline", ""),
            "good": sheet.narrative.get("summary_good", ""),
            "issues": sheet.narrative.get("summary_issues", ""),
            "priorities": priorities,
            "priorities_suggested": not sheet.narrative.get("priorities_top3", "").strip(),
        },
        "toy": build_business(sheet, config, "toy", review_ym, pdca_full),
        "ehon": build_business(sheet, config, "ehon", review_ym, pdca_full),
        "rental": build_business(sheet, config, "rental", review_ym, pdca_full),
        "history": sheet.history,
        "fiscal_months": fiscal_month_list(
            config.fiscal_period["start"], config.fiscal_period["end"]
        ),
        "validation": {
            "missing_required": missing_metrics,
            "missing_actions": missing_actions,
            "ok": len(missing_metrics) == 0 and len(missing_actions) == 0,
        },
        "notes": config.notes,
    }

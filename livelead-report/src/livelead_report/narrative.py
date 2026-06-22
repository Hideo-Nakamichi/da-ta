from __future__ import annotations

import re
from typing import Any

BUSINESS_HINT_MAP: dict[str, dict[str, list[str]]] = {
    "toy": {
        "CPA": ["TOY_AD_SPEND", "TOY_NEW"],
        "広告": ["TOY_AD_SPEND", "TOY_NEW"],
        "ROAS": ["TOY_AD_SPEND", "TOY_MRR"],
        "CVR": ["TOY_NEW"],
        "CTR": ["TOY_NEW"],
        "解約": ["TOY_CHURN", "TOY_CHURN_RATE"],
        "MRR": ["TOY_MRR"],
    },
    "ehon": {
        "CPA": ["EHON_AD_SPEND", "EHON_NEW"],
        "広告": ["EHON_AD_SPEND", "EHON_NEW"],
        "ROAS": ["EHON_AD_SPEND", "EHON_MRR"],
        "CVR": ["EHON_NEW"],
        "CTR": ["EHON_NEW"],
        "解約": ["EHON_CHURN", "EHON_CHURN_RATE"],
        "MRR": ["EHON_MRR"],
    },
    "rental": {
        "CPA": ["FBR_AD_SPEND", "FBR_NEW"],
        "広告": ["FBR_AD_SPEND", "FBR_NEW"],
        "ROAS": ["FBR_AD_SPEND", "FBR_REV"],
        "CVR": ["FBR_GA4_CV", "FBR_NEW"],
        "CTR": ["FBR_GA4_SESSIONS"],
        "解約": ["FBR_END"],
        "MRR": ["FBR_REV"],
    },
}

DEFAULT_PRIMARY: dict[str, str] = {
    "toy": "TOY_NEW",
    "ehon": "EHON_NEW",
    "rental": "FBR_NEW",
}

MARKERS = ("①", "②", "③")


def _strip_marker(line: str) -> str:
    line = re.sub(r"^[①②③]\s*", "", line)
    return re.sub(r"^\d+[\.\)、]\s*", "", line).strip()


def _parse_goal(line: str) -> str | None:
    for prefix in ("目標:", "目標：", "目安:", "目安："):
        if line.startswith(prefix):
            return line[len(prefix) :].strip()
    m = re.match(r"^目標[：:]\s*(.+)$", line)
    if m:
        return m.group(1).strip()
    m = re.match(r"^目安[：:]\s*(.+)$", line)
    if m:
        return m.group(1).strip()
    return None


def _parse_legacy_line(line: str) -> dict[str, str] | None:
    line = _strip_marker(line)
    if "｜" in line:
        task, goal = line.split("｜", 1)
    elif "|" in line:
        task, goal = line.split("|", 1)
    else:
        return None
    task = task.strip()
    goal = _parse_goal(goal.strip()) or goal.strip().removeprefix("目安:").strip()
    if not task:
        return None
    return {"title": task, "task": task, "detail": "", "goal": goal}


def parse_actions(text: str, max_items: int = 2) -> list[dict[str, str]]:
    """
    ブロック形式（推奨）:
      ① タイトル
      ・具体策1
      目標: …

    1行形式（互換）:
      ① タイトル｜目安: …
    """
    if not text or not text.strip():
        return []

    raw = text.strip()
    blocks = re.split(r"(?=^[①②③])", raw, flags=re.MULTILINE)
    blocks = [b.strip() for b in blocks if b.strip()]

    if not blocks:
        blocks = [raw]

    items: list[dict[str, str]] = []
    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue

        if len(lines) == 1:
            legacy = _parse_legacy_line(lines[0])
            if legacy:
                items.append(legacy)
                continue

        title = _strip_marker(lines[0])
        if "｜" in title or "|" in title:
            legacy = _parse_legacy_line(lines[0])
            if legacy:
                items.append(legacy)
                if len(items) >= max_items:
                    break
                continue

        detail_lines: list[str] = []
        goal = ""
        for line in lines[1:]:
            g = _parse_goal(line)
            if g is not None:
                goal = g
            else:
                detail_lines.append(line.lstrip("・•-－— ").strip())

        items.append(
            {
                "title": title,
                "task": title,
                "detail": "\n".join(detail_lines),
                "goal": goal,
            }
        )
        if len(items) >= max_items:
            break

    return items


def first_action_summary(text: str) -> str:
    actions = parse_actions(text, 1)
    if not actions:
        return ""
    a = actions[0]
    return a["title"] if not a["goal"] else f"{a['title']}（{a['goal']}）"


def build_priorities_suggestions(
    toy_action: str, ehon_action: str, rental_action: str
) -> str:
    out: list[str] = []
    n = 0
    for text in (rental_action, toy_action, ehon_action):
        s = first_action_summary(text)
        if s:
            out.append(f"{MARKERS[n]}{s}")
            n += 1
    return "\n".join(out)


def _metric_ids_for_hints(business: str, *texts: str) -> list[str]:
    ids: list[str] = []
    primary = DEFAULT_PRIMARY[business]
    if primary not in ids:
        ids.append(primary)
    kw_map = BUSINESS_HINT_MAP[business]
    combined = " ".join(t for t in texts if t)
    for kw, metric_ids in kw_map.items():
        if kw in combined:
            for mid in metric_ids:
                if mid not in ids:
                    ids.append(mid)
    return ids


def build_kpi_hints(
    business: str,
    metrics: dict[str, dict[str, Any]],
    *texts: str,
) -> list[dict[str, Any]]:
    hints: list[dict[str, Any]] = []
    for mid in _metric_ids_for_hints(business, *texts):
        m = metrics.get(mid)
        if not m:
            continue
        actual = m.get("actual")
        budget = m.get("budget")
        rate = None
        if budget and budget != 0 and actual is not None:
            rate = actual / budget
        hints.append(
            {
                "id": mid,
                "label": m.get("label", mid),
                "unit": m.get("unit", ""),
                "actual": actual,
                "budget": budget,
                "achievement_rate": rate,
            }
        )
    return hints


def compute_ad_roi(
    ad_spend: float | None,
    new_count: float | None,
    revenue: float | None,
) -> dict[str, float | None]:
    cpa = None
    roas = None
    if ad_spend and ad_spend > 0:
        if new_count and new_count > 0:
            cpa = ad_spend / new_count
        if revenue and revenue > 0:
            roas = revenue / ad_spend
    return {"cpa": cpa, "roas": roas}

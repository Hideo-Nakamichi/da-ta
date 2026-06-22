from __future__ import annotations

import csv
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HISTORY_HEADER = [
    "会計月",
    "指標ID",
    "指標名",
    "実績値",
    "予算値",
    "達成率",
    "generated_at",
    "source",
]

NARRATIVE_HISTORY_HEADER = [
    "報告月",
    "振り返り月",
    "フィールドID",
    "見出し",
    "本文",
    "generated_at",
]


def _read_csv(path: Path) -> list[list[str]]:
    if not path.exists():
        return []
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f))


def _write_csv(path: Path, rows: list[list[str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows(rows)


def load_narrative_history(path: Path) -> list[dict[str, str]]:
    rows = _read_csv(path)
    if len(rows) < 2:
        return []
    header = rows[0]
    out: list[dict[str, str]] = []
    for row in rows[1:]:
        if not row or not row[0].strip():
            continue
        out.append({header[i]: row[i] if i < len(row) else "" for i in range(len(header))})
    return out


def get_narrative_field(
    history: list[dict[str, str]], report_month: str, field_id: str
) -> str:
    for row in reversed(history):
        if row.get("報告月") == report_month and row.get("フィールドID") == field_id:
            return row.get("本文", "")
    return ""


def upsert_metric_history(
    path: Path,
    review_month: str,
    metrics: dict[str, dict[str, Any]],
    metric_ids: list[str],
    source: str = "generate",
) -> None:
    rows = _read_csv(path)
    if not rows:
        rows = [HISTORY_HEADER]
    header = rows[0]
    existing = rows[1:]
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    keyed: dict[tuple[str, str], list[str]] = {}
    for row in existing:
        if len(row) >= 2 and row[0].strip():
            keyed[(row[0], row[1])] = row

    for mid in metric_ids:
        m = metrics.get(mid, {})
        actual = m.get("actual")
        if actual is None:
            continue
        budget = m.get("budget")
        rate = ""
        if budget and budget != 0 and actual is not None:
            rate = str(round(actual / budget, 4))
        keyed[(review_month, mid)] = [
            review_month,
            mid,
            m.get("label", mid),
            str(int(actual) if actual == int(actual) else actual),
            str(int(budget)) if budget is not None else "",
            rate,
            now,
            source,
        ]

    new_rows = [header] + sorted(keyed.values(), key=lambda r: (r[0], r[1]))
    _write_csv(path, new_rows)


def upsert_narrative_history(
    path: Path,
    action_month: str,
    review_month: str,
    fields: dict[str, str],
    labels: dict[str, str],
    source: str = "generate",
) -> None:
    rows = _read_csv(path)
    if not rows:
        rows = [NARRATIVE_HISTORY_HEADER]
    header = rows[0]
    existing = rows[1:]
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    keyed: dict[tuple[str, str], list[str]] = {}
    for row in existing:
        if len(row) >= 3 and row[0].strip():
            keyed[(row[0], row[2])] = row

    for fid, body in fields.items():
        if not body.strip():
            continue
        keyed[(action_month, fid)] = [
            action_month,
            review_month,
            fid,
            labels.get(fid, fid),
            body,
            now,
        ]

    new_rows = [header] + sorted(keyed.values(), key=lambda r: (r[0], r[2]))
    _write_csv(path, new_rows)
